from fastapi import APIRouter, UploadFile, File, Depends, Form, HTTPException
from sqlalchemy.orm import Session
from backend.core.database import get_db
from backend.core.security import require_auditor, require_viewer
from backend.models.users import User
from backend.models.audit import AuditHistory
from backend.services.rag_pipeline import run_rag_pipeline, extract_text
from backend.services.policy_diff import compute_diff

router = APIRouter(prefix="/api/v1/policies", tags=["Policy Diff"])

ALLOWED_TYPES = {"application/pdf", "text/plain"}


@router.post("/diff")
async def diff_policies(
    old_file: UploadFile = File(...),
    new_file: UploadFile = File(...),
    framework: str = Form(default="DPDP"),
    organisation_name: str = Form(default="Unknown"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_auditor)
):
    for f in [old_file, new_file]:
        if f.content_type not in ALLOWED_TYPES:
            raise HTTPException(status_code=400, detail=f"{f.filename}: Only PDF or TXT supported.")

    old_bytes = await old_file.read()
    new_bytes = await new_file.read()

    old_text = extract_text(old_bytes, old_file.content_type)
    new_text = extract_text(new_bytes, new_file.content_type)

    old_result = run_rag_pipeline(old_bytes, db, framework, old_file.content_type)
    new_result = run_rag_pipeline(new_bytes, db, framework, new_file.content_type)

    if "error" in old_result:
        raise HTTPException(status_code=422, detail=f"Old policy: {old_result['error']}")
    if "error" in new_result:
        raise HTTPException(status_code=422, detail=f"New policy: {new_result['error']}")

    diff = compute_diff(
        old_matches=old_result["matches"],
        new_matches=new_result["matches"],
        old_policy_text=old_text,
        new_policy_text=new_text,
    )

    # Save both as audit history
    for label, result, filename in [
        ("old", old_result, old_file.filename),
        ("new", new_result, new_file.filename),
    ]:
        audit = AuditHistory(
            org_id=current_user.org_id,
            user_id=current_user.id,
            framework=framework,
            filename=filename,
            organisation_name=organisation_name,
            compliance_percentage=result["summary"]["compliance_percentage"],
            max_penalty_inr=result["summary"]["max_penalty_exposure_inr"],
            status="COMPLETE",
            audit_type="DIFF",
            summary_json=result["summary"],
            findings_json=result["matches"],
        )
        db.add(audit)
    db.commit()

    return {
        "organisation":  organisation_name,
        "framework":     framework,
        "old_filename":  old_file.filename,
        "new_filename":  new_file.filename,
        "summary":       diff["summary"],
        "results":       diff["results"],
    }
