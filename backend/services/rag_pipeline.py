import re
import numpy as np
from io import BytesIO
from dataclasses import dataclass
from typing import List

from pdfminer.high_level import extract_text_to_fp
from pdfminer.layout import LAParams
from langchain_text_splitters import RecursiveCharacterTextSplitter
from sentence_transformers import SentenceTransformer
import faiss

from sqlalchemy.orm import Session
from backend.models.controls import Control
from backend.ml.severity_classifier import get_classifier
from backend.services.hybrid_scorer import compute_rule_score, compute_hybrid_score
from backend.services.faiss_index import get_control_index, search_policy_against_controls
from backend.services.hybrid_retrieval import hybrid_search


def _get_embedder() -> SentenceTransformer:
    from backend.services.faiss_index import _get_embedder as _emb
    return _emb()


def get_embedding(text: str) -> list:
    embedder = _get_embedder()
    vec = embedder.encode([text], convert_to_numpy=True, normalize_embeddings=True)
    return vec[0].tolist()


def extract_text_from_pdf(pdf_bytes: bytes) -> str:
    output = BytesIO()
    extract_text_to_fp(BytesIO(pdf_bytes), output, laparams=LAParams(), output_type="text", codec="utf-8")
    text = output.getvalue().decode("utf-8", errors="ignore")
    text = re.sub(r'\s+', ' ', text).strip()
    return text


def extract_text(file_bytes: bytes, content_type: str) -> str:
    if content_type == "text/plain":
        text = file_bytes.decode("utf-8", errors="ignore")
    else:
        output = BytesIO()
        extract_text_to_fp(BytesIO(file_bytes), output, laparams=LAParams(), output_type="text", codec="utf-8")
        text = output.getvalue().decode("utf-8", errors="ignore")
    return re.sub(r'\s+', ' ', text).strip()


def chunk_text(text: str, chunk_size: int = 500, overlap: int = 50) -> List[str]:
    splitter = RecursiveCharacterTextSplitter(chunk_size=chunk_size, chunk_overlap=overlap)
    return splitter.split_text(text)


@dataclass
class RAGMatch:
    control_id: str
    framework: str
    title: str
    section: str
    category: str
    severity_band: str
    risk_weight: float
    similarity_score: float
    matched_chunk: str
    status: str
    remediation: List[str]
    evidence_types: List[str]
    legal_consequence: str
    penalty_max_inr: int
    ml_severity: str
    ml_confidence: float
    ml_shap_factors: List[dict]
    rule_score: float
    nlp_score: float
    hybrid_score: float
    hybrid_severity: str
    disagreement: bool


def run_rag_pipeline(file_bytes: bytes, db: Session, framework: str = "DPDP", content_type: str = "application/pdf") -> dict:
    # Step 1 — Extract text
    policy_text = extract_text(file_bytes, content_type)
    if not policy_text or len(policy_text) < 50:
        return {"error": "Could not extract text from PDF. Please check the file."}

    # Step 2 — Chunk
    chunks = chunk_text(policy_text)
    if not chunks:
        return {"error": "Document too short to analyse."}

    # Step 3 — Hybrid retrieval (BM25 + FAISS via RRF, falls back to FAISS-only)
    control_matches = hybrid_search(chunks, framework, db)

    matches = []
    status  = "NON_COMPLIANT"  # default before hybrid scoring

    # ML severity prediction — train once, reuse for all controls
    try:
        classifier = get_classifier()
    except Exception:
        classifier = None

    for item in control_matches:
        control   = item["control"]
        top_score = item["top_score"]
        top_chunk = item["top_chunk"]

        # ML severity prediction
        try:
            if classifier:
                ml_result = classifier.predict({
                    "framework":            control["framework"],
                    "risk_weight":          control["risk_weight"],
                    "answer_score":         top_score,
                    "nlp_confidence":       top_score,
                    "negation_detected":    0,
                    "evidence_count":       0,
                    "days_since_last_audit": 90,
                    "previous_severity":    0,
                    "org_flag_sdf":         0,
                    "org_flag_cross_border": 0,
                    "section_encoded":      0,
                    "industry_type":        "IT_SERVICES",
                    "company_size":         "SME",
                })
                ml_severity     = ml_result.predicted_class
                ml_confidence   = ml_result.confidence
                ml_shap_factors = ml_result.shap_factors
            else:
                raise Exception("classifier unavailable")
        except Exception:
            ml_severity     = "NON_COMPLIANT"
            ml_confidence   = 0.0
            ml_shap_factors = []

        # Hybrid scoring
        rule_score = compute_rule_score(policy_text, control["nlp_keywords"] or [])
        hybrid     = compute_hybrid_score(rule_score, top_score, ml_severity)

        # Final status from hybrid score
        if hybrid.combined_score <= 0.35:
            status = "COMPLIANT"
        elif hybrid.combined_score <= 0.65:
            status = "PARTIAL"
        else:
            status = "NON_COMPLIANT"

        matches.append(RAGMatch(
            control_id=control["control_id"],
            framework=control["framework"],
            title=control["title"],
            section=control["section"],
            category=control["category"],
            severity_band=control["severity_band"],
            risk_weight=control["risk_weight"],
            similarity_score=round(top_score, 4),
            matched_chunk=top_chunk[:300],
            status=status,
            remediation=control["remediation"],
            evidence_types=control["evidence_types"],
            legal_consequence=control["legal_consequence"],
            penalty_max_inr=control["penalty_max_inr"],
            ml_severity=ml_severity,
            ml_confidence=ml_confidence,
            ml_shap_factors=ml_shap_factors,
            rule_score=hybrid.rule_score,
            nlp_score=hybrid.nlp_score,
            hybrid_score=hybrid.combined_score,
            hybrid_severity=hybrid.severity,
            disagreement=hybrid.disagreement,
        ))

    matches.sort(key=lambda m: (m.status == "NON_COMPLIANT", m.risk_weight), reverse=True)

    # Step 6 — Summary
    total = len(matches)
    compliant = sum(1 for m in matches if m.status == "COMPLIANT")
    partial   = sum(1 for m in matches if m.status == "PARTIAL")
    non_compliant = sum(1 for m in matches if m.status == "NON_COMPLIANT")
    avg_score = round(sum(m.similarity_score * m.risk_weight for m in matches) / sum(m.risk_weight for m in matches), 4)
    critical_gaps = [m.control_id for m in matches if m.status == "NON_COMPLIANT" and m.severity_band == "CRITICAL"]
    max_penalty = sum(m.penalty_max_inr for m in matches if m.status == "NON_COMPLIANT")

    return {
        "policy_length_chars": len(policy_text),
        "total_chunks": len(chunks),
        "summary": {
            "total_controls": total,
            "compliant": compliant,
            "partial": partial,
            "non_compliant": non_compliant,
            "overall_score": avg_score,
            "compliance_percentage": round((compliant / total) * 100, 1) if total else 0.0,
            "critical_gaps": critical_gaps,
            "max_penalty_exposure_inr": max_penalty,
        },
        "matches": [m.__dict__ for m in matches],
    }
