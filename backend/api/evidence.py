import hashlib
import numpy as np
from fastapi import APIRouter, UploadFile, File, Depends, HTTPException, Form
from sqlalchemy.orm import Session
from backend.core.database import get_db
from backend.core.security import require_auditor, require_viewer
from backend.models.users import User
from backend.models.evidence import Evidence
from backend.models.controls import Control
from backend.services.evidence_assessor import assess_evidence
from backend.services.rag_pipeline import extract_text, get_embedding
from backend.services.audit_trail import log_event, verify_chain_integrity, get_trail
from backend.services.multi_control_mapper import find_mapped_controls

router = APIRouter(prefix="/api/v1/evidence", tags=["Evidence"])

ALLOWED_TYPES      = {"application/pdf", "text/plain"}
MAX_SIZE_MB        = 10
DUPLICATE_THRESHOLD = 0.90
VERDICT_WEIGHTS    = {"SUFFICIENT": 1.0, "PARTIAL": 0.5, "INSUFFICIENT": 0.0}


def _cosine_similarity(a: list, b: list) -> float:
    va, vb = np.array(a), np.array(b)
    denom = np.linalg.norm(va) * np.linalg.norm(vb)
    return float(np.dot(va, vb) / denom) if denom > 0 else 0.0


def _compute_coverage(records: list) -> dict:
    if not records:
        return {"score": 0.0, "label": "No Evidence", "color": "red", "count": 0}
    total = sum(VERDICT_WEIGHTS.get(r.sufficiency_verdict, 0) for r in records)
    score = round((total / len(records)) * 100, 1)
    if score >= 75:
        label, color = "Well Covered", "green"
    elif score >= 40:
        label, color = "Partially Covered", "yellow"
    else:
        label, color = "Insufficient", "red"
    return {"score": score, "label": label, "color": color, "count": len(records)}


@router.post("/upload")
async def upload_evidence(
    file: UploadFile = File(...),
    control_id: str = Form(...),
    framework: str = Form(default="DPDP"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_auditor)
):
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(status_code=400, detail="Only PDF or TXT files are supported.")

    file_bytes = await file.read()
    if len(file_bytes) > MAX_SIZE_MB * 1024 * 1024:
        raise HTTPException(status_code=400, detail=f"File too large. Max {MAX_SIZE_MB}MB.")

    control = db.query(Control).filter(
        Control.control_id == control_id.upper(),
        Control.framework == framework.upper()
    ).first()
    if not control:
        raise HTTPException(status_code=404, detail=f"Control {control_id} not found")

    # ── SHA-256 exact duplicate check ─────────────────────────────────────────
    file_hash = hashlib.sha256(file_bytes).hexdigest()
    exact_dup = db.query(Evidence).filter(
        Evidence.file_hash == file_hash,
        Evidence.org_id == current_user.org_id,
    ).first()
    if exact_dup:
        raise HTTPException(status_code=409, detail={
            "message": "Exact duplicate file already uploaded.",
            "similar_to": exact_dup.filename,
            "similarity": 100.0,
            "existing_version": exact_dup.version,
        })

    evidence_text = extract_text(file_bytes, file.content_type)
    if not evidence_text or len(evidence_text) < 20:
        raise HTTPException(status_code=422, detail="Could not extract text from file.")

    # ── Semantic similarity check ─────────────────────────────────────────────
    new_embedding = get_embedding(evidence_text[:2000])
    existing = db.query(Evidence).filter(
        Evidence.control_id == control_id.upper(),
        Evidence.org_id == current_user.org_id,
        Evidence.embedding.isnot(None),
    ).all()
    for prev in existing:
        sim = _cosine_similarity(new_embedding, prev.embedding)
        if sim >= DUPLICATE_THRESHOLD:
            raise HTTPException(status_code=409, detail={
                "message": "Duplicate evidence detected.",
                "similar_to": prev.filename,
                "similarity": round(sim * 100, 1),
                "existing_version": prev.version,
            })

    # ── Multi-control mapping ─────────────────────────────────────────────────
    mapped_controls = find_mapped_controls(
        evidence_embedding=new_embedding,
        primary_control_id=control_id,
        framework=framework,
        db=db,
    )

    existing_count = db.query(Evidence).filter(
        Evidence.control_id == control_id.upper(),
        Evidence.org_id == current_user.org_id
    ).count()
    version = existing_count + 1

    assessment = assess_evidence(
        evidence_text=evidence_text,
        control_id=control.control_id,
        control_title=control.title,
        control_description=control.description,
        framework=framework
    )

    evidence = Evidence(
        org_id=current_user.org_id,
        user_id=current_user.id,
        control_id=control_id.upper(),
        framework=framework.upper(),
        filename=file.filename,
        file_hash=file_hash,
        version=version,
        evidence_type=assessment.get("evidence_type", "Other"),
        sufficiency_verdict=assessment["verdict"],
        confidence=assessment["confidence"],
        what_missing=assessment.get("what_missing", ""),
        ai_reasoning=assessment.get("reasoning", ""),
        recommendations=assessment.get("recommendations", ""),
        mapped_controls=[m["control_id"] for m in mapped_controls],
        embedding=new_embedding,
    )
    db.add(evidence)

    # ── Audit trail ───────────────────────────────────────────────────────────
    log_event(db, current_user.org_id, "EVIDENCE_UPLOADED", {
        "evidence_filename": file.filename,
        "file_hash":         file_hash,
        "control_id":        control_id.upper(),
        "framework":         framework.upper(),
        "verdict":           assessment["verdict"],
        "version":           version,
        "mapped_controls":   [m["control_id"] for m in mapped_controls],
    }, user_id=current_user.id)

    db.commit()
    db.refresh(evidence)

    return {
        "evidence_id":         evidence.id,
        "control_id":          control_id,
        "filename":            file.filename,
        "file_hash":           file_hash,
        "version":             version,
        "evidence_type":       evidence.evidence_type,
        "sufficiency_verdict": evidence.sufficiency_verdict,
        "confidence":          evidence.confidence,
        "what_missing":        evidence.what_missing,
        "ai_reasoning":        evidence.ai_reasoning,
        "recommendations":     evidence.recommendations,
        "mapped_controls":     mapped_controls,
    }


@router.get("/audit-trail")
def get_audit_trail(
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_viewer)
):
    return {"events": get_trail(db, current_user.org_id, limit)}


@router.get("/audit-trail/verify")
def verify_audit_trail(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_viewer)
):
    return verify_chain_integrity(db, current_user.org_id)


@router.get("/coverage")
def get_coverage_all(db: Session = Depends(get_db), current_user: User = Depends(require_viewer)):
    all_evidence = db.query(Evidence).filter(Evidence.org_id == current_user.org_id).all()
    coverage_map: dict = {}
    for e in all_evidence:
        if e.control_id not in coverage_map:
            coverage_map[e.control_id] = []
        coverage_map[e.control_id].append(e)

    result = {}
    for cid, records in coverage_map.items():
        control = db.query(Control).filter(Control.control_id == cid).first()
        cov = _compute_coverage(records)
        missing = []
        if control and control.evidence_types:
            uploaded_types = {r.evidence_type for r in records}
            missing = [t for t in control.evidence_types if t not in uploaded_types]
        result[cid] = {**cov, "missing_evidence_types": missing}
    return result


@router.get("/coverage/{control_id}")
def get_coverage_control(
    control_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_viewer)
):
    records = db.query(Evidence).filter(
        Evidence.control_id == control_id.upper(),
        Evidence.org_id == current_user.org_id
    ).all()
    control = db.query(Control).filter(Control.control_id == control_id.upper()).first()
    cov = _compute_coverage(records)
    missing = []
    if control and control.evidence_types:
        uploaded_types = {r.evidence_type for r in records}
        missing = [t for t in control.evidence_types if t not in uploaded_types]
    return {
        **cov,
        "control_id": control_id.upper(),
        "missing_evidence_types": missing,
        "required_evidence_types": control.evidence_types if control else [],
    }


@router.get("/{control_id}")
def get_evidence_for_control(
    control_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_viewer)
):
    records = db.query(Evidence).filter(
        Evidence.control_id == control_id.upper(),
        Evidence.org_id == current_user.org_id
    ).order_by(Evidence.version.desc()).all()

    return [{
        "evidence_id":         e.id,
        "filename":            e.filename,
        "file_hash":           e.file_hash,
        "version":             e.version,
        "evidence_type":       e.evidence_type,
        "sufficiency_verdict": e.sufficiency_verdict,
        "confidence":          e.confidence,
        "what_missing":        e.what_missing,
        "ai_reasoning":        e.ai_reasoning,
        "recommendations":     e.recommendations,
        "mapped_controls":     e.mapped_controls or [],
        "created_at":          e.created_at.isoformat() if e.created_at else None,
    } for e in records]
