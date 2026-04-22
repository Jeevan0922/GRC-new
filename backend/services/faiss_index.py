"""
Persistent FAISS index over control embeddings.
Built once per framework on first access, reused for all subsequent requests.
"""
import numpy as np
import faiss
from typing import Dict, List, Tuple
from sentence_transformers import SentenceTransformer
from sqlalchemy.orm import Session
from backend.models.controls import Control

_embedder: SentenceTransformer = None

# Per-framework index store
# { "DPDP": (faiss_index, [Control, ...], np.ndarray) }
_indexes: Dict[str, Tuple[faiss.Index, List[Control], np.ndarray]] = {}


def _get_embedder() -> SentenceTransformer:
    global _embedder
    if _embedder is None:
        _embedder = SentenceTransformer("all-MiniLM-L6-v2")
    return _embedder


def _control_to_dict(c: Control) -> dict:
    return {
        "control_id":       c.control_id,
        "framework":        c.framework,
        "title":            c.title,
        "description":      c.description or "",
        "section":          c.section or "",
        "category":         c.category or "",
        "severity_band":    c.severity_band or "",
        "risk_weight":      c.risk_weight or 0.5,
        "nlp_keywords":     c.nlp_keywords or [],
        "remediation":      c.remediation or [],
        "evidence_types":   c.evidence_types or [],
        "legal_consequence": c.legal_consequence or "",
        "penalty_max_inr":  c.penalty_max_inr or 0,
        "sdf_only":         c.sdf_only or False,
    }


def build_control_index(db: Session, framework: str):
    """Embed all controls for a framework and build a FAISS IndexFlatIP."""
    embedder = _get_embedder()
    controls = db.query(Control).filter(Control.framework == framework.upper()).all()

    if not controls:
        raise ValueError(f"No controls found for framework: {framework}")

    # Convert to dicts immediately so they are session-independent
    control_dicts = [_control_to_dict(c) for c in controls]

    queries = [
        f"{c['title']}. {c['description']}. Keywords: {', '.join(c['nlp_keywords'])}"
        for c in control_dicts
    ]
    embeddings = embedder.encode(queries, convert_to_numpy=True, normalize_embeddings=True)

    dim   = embeddings.shape[1]
    index = faiss.IndexFlatIP(dim)
    index.add(embeddings.astype(np.float32))

    print(f"✅ FAISS index built — {framework}: {len(control_dicts)} controls, dim={dim}")
    return index, control_dicts, embeddings


def get_control_index(db: Session, framework: str) -> Tuple[faiss.Index, List[Control], np.ndarray]:
    """Return cached index, building it on first call per framework."""
    fw = framework.upper()
    if fw not in _indexes:
        _indexes[fw] = build_control_index(db, fw)
    return _indexes[fw]


def invalidate_index(framework: str = None):
    """Force rebuild on next request. Pass None to invalidate all frameworks."""
    if framework:
        _indexes.pop(framework.upper(), None)
    else:
        _indexes.clear()


def get_index_stats() -> dict:
    return {
        fw: {"controls": idx[1].__len__() if hasattr(idx[1], "__len__") else len(idx[1]),
             "vectors": idx[0].ntotal, "dim": idx[0].d}
        for fw, idx in _indexes.items()
    }


def search_policy_against_controls(
    policy_chunks: List[str],
    framework: str,
    db: Session,
    top_k: int = 3,
) -> List[dict]:
    """
    For each control in the framework, find the top_k most similar policy chunks.
    Returns list of dicts: {control, top_score, top_chunk}
    """
    embedder  = _get_embedder()
    index, control_dicts, _ = get_control_index(db, framework)

    # Embed all policy chunks once
    chunk_embeddings = embedder.encode(
        policy_chunks, convert_to_numpy=True, normalize_embeddings=True
    ).astype(np.float32)

    # Build a temporary per-document FAISS index (chunks as vectors)
    doc_index = faiss.IndexFlatIP(chunk_embeddings.shape[1])
    doc_index.add(chunk_embeddings)

    # Re-fetch control embeddings from the persistent index
    control_vecs = np.zeros((len(control_dicts), chunk_embeddings.shape[1]), dtype=np.float32)
    index.reconstruct_n(0, len(control_dicts), control_vecs)

    results = []
    k = min(top_k, len(policy_chunks))
    scores_matrix, indices_matrix = doc_index.search(control_vecs, k=k)

    for i, control in enumerate(control_dicts):
        top_score = float(scores_matrix[i][0])
        top_chunk = policy_chunks[indices_matrix[i][0]]
        results.append({
            "control":   control,
            "top_score": top_score,
            "top_chunk": top_chunk,
        })

    return results
