from fastapi import APIRouter, UploadFile, File, Depends, Form, HTTPException
from sqlalchemy.orm import Session
from backend.core.database import get_db
from backend.core.security import require_auditor
from backend.models.users import User
from backend.models.policy_version import PolicyVersion
from backend.services.rag_pipeline import run_rag_pipeline, extract_text
from backend.services.policy_diff import compute_diff

router = APIRouter(prefix="/api/v1/policies", tags=["Policy Versions"])

ALLOWED_TYPES = {"application/pdf", "text/plain"}


# ── Upload a new version ──────────────────────────────────────────────────────

@router.post("/versions")
async def upload_policy_version(
    file: UploadFile = File(...),
    policy_name: str = Form(...),
    framework: str = Form(default="DPDP"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_auditor),
):
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(status_code=400, detail="Only PDF or TXT supported.")

    file_bytes = await file.read()
    policy_text = extract_text(file_bytes, file.content_type)

    result = run_rag_pipeline(file_bytes, db, framework, file.content_type)
    if "error" in result:
        raise HTTPException(status_code=422, detail=result["error"])

    # Auto-increment version number for this org + policy_name + framework
    last = (
        db.query(PolicyVersion)
        .filter(
            PolicyVersion.org_id == current_user.org_id,
            PolicyVersion.policy_name == policy_name,
            PolicyVersion.framework == framework,
        )
        .order_by(PolicyVersion.version_number.desc())
        .first()
    )
    next_version = (last.version_number + 1) if last else 1

    pv = PolicyVersion(
        org_id=current_user.org_id,
        user_id=current_user.id,
        policy_name=policy_name,
        version_number=next_version,
        filename=file.filename,
        framework=framework,
        policy_text=policy_text,
        rag_matches=result["matches"],
        compliance_percentage=result["summary"]["compliance_percentage"],
    )
    db.add(pv)
    db.commit()
    db.refresh(pv)

    return {
        "id": pv.id,
        "policy_name": pv.policy_name,
        "version_number": pv.version_number,
        "filename": pv.filename,
        "framework": pv.framework,
        "compliance_percentage": pv.compliance_percentage,
        "created_at": pv.created_at,
    }


# ── List versions for this org ────────────────────────────────────────────────

@router.get("/versions")
def list_policy_versions(
    framework: str = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_auditor),
):
    q = db.query(PolicyVersion).filter(PolicyVersion.org_id == current_user.org_id)
    if framework:
        q = q.filter(PolicyVersion.framework == framework)
    versions = q.order_by(PolicyVersion.policy_name, PolicyVersion.version_number.desc()).all()

    return [
        {
            "id": v.id,
            "policy_name": v.policy_name,
            "version_number": v.version_number,
            "filename": v.filename,
            "framework": v.framework,
            "compliance_percentage": v.compliance_percentage,
            "created_at": v.created_at,
        }
        for v in versions
    ]


# ── Delete a version ──────────────────────────────────────────────────────────

@router.delete("/versions/{version_id}")
def delete_policy_version(
    version_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_auditor),
):
    pv = db.query(PolicyVersion).filter(
        PolicyVersion.id == version_id,
        PolicyVersion.org_id == current_user.org_id,
    ).first()
    if not pv:
        raise HTTPException(status_code=404, detail="Version not found.")
    db.delete(pv)
    db.commit()
    return {"message": "Deleted"}


# ── Diff by version IDs (no re-upload needed) ─────────────────────────────────

@router.post("/diff/versions")
def diff_by_versions(
    old_version_id: int = Form(...),
    new_version_id: int = Form(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_auditor),
):
    old_pv = db.query(PolicyVersion).filter(
        PolicyVersion.id == old_version_id,
        PolicyVersion.org_id == current_user.org_id,
    ).first()
    new_pv = db.query(PolicyVersion).filter(
        PolicyVersion.id == new_version_id,
        PolicyVersion.org_id == current_user.org_id,
    ).first()

    if not old_pv or not new_pv:
        raise HTTPException(status_code=404, detail="One or both versions not found.")
    if old_pv.framework != new_pv.framework:
        raise HTTPException(status_code=400, detail="Both versions must use the same framework.")

    diff = compute_diff(
        old_matches=old_pv.rag_matches,
        new_matches=new_pv.rag_matches,
        old_policy_text=old_pv.policy_text,
        new_policy_text=new_pv.policy_text,
    )

    return {
        "old_version": {
            "id": old_pv.id,
            "policy_name": old_pv.policy_name,
            "version_number": old_pv.version_number,
            "filename": old_pv.filename,
            "compliance_percentage": old_pv.compliance_percentage,
        },
        "new_version": {
            "id": new_pv.id,
            "policy_name": new_pv.policy_name,
            "version_number": new_pv.version_number,
            "filename": new_pv.filename,
            "compliance_percentage": new_pv.compliance_percentage,
        },
        "framework": old_pv.framework,
        "summary": diff["summary"],
        "results": diff["results"],
    }
