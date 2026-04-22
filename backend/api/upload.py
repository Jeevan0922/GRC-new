from fastapi import APIRouter, UploadFile, File, Depends, HTTPException, Form
from fastapi.responses import Response
from sqlalchemy.orm import Session
from backend.core.database import get_db
from backend.core.security import require_auditor
from backend.models.users import User
from backend.models.audit import AuditHistory
from backend.services.rag_pipeline import run_rag_pipeline
from backend.services.report_generator import generate_pdf
from backend.services.llm_reasoning import explain_gap, explain_summary
from datetime import datetime

router = APIRouter(prefix="/api/v1/upload", tags=["Upload"])

ALLOWED_TYPES = {"application/pdf", "text/plain"}
MAX_SIZE_MB = 10


def save_audit(db: Session, user: User, framework: str, filename: str,
               organisation_name: str, result: dict, findings: list,
               executive_summary: str = ""):
    findings_normalized = [
        {
            **m,
            "score": m.get("similarity_score", m.get("score", 0)),
            "matched_keywords": m.get("matched_keywords", []),
            "missing_keywords": m.get("missing_keywords", []),
        }
        for m in findings
    ]
    audit = AuditHistory(
        org_id=user.org_id,
        user_id=user.id,
        framework=framework,
        filename=filename,
        organisation_name=organisation_name,
        compliance_percentage=result["summary"]["compliance_percentage"],
        max_penalty_inr=result["summary"]["max_penalty_exposure_inr"],
        status="COMPLETE",
        summary_json=result["summary"],
        findings_json=findings_normalized,
    )
    db.add(audit)
    db.commit()
    db.refresh(audit)
    return audit.id


@router.post("/policy")
async def upload_policy(
    file: UploadFile = File(...),
    framework: str = Form(default="DPDP"),
    organisation_name: str = Form(default="Unknown Organisation"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_auditor)
):
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(status_code=400, detail="Only PDF or TXT files are supported.")

    file_bytes = await file.read()
    if len(file_bytes) > MAX_SIZE_MB * 1024 * 1024:
        raise HTTPException(status_code=400, detail=f"File too large. Max size is {MAX_SIZE_MB}MB.")

    result = run_rag_pipeline(file_bytes, db, framework, file.content_type)
    if "error" in result:
        raise HTTPException(status_code=422, detail=result["error"])

    audit_id = save_audit(db, current_user, framework, file.filename, organisation_name, result, result["matches"])

    return {
        "audit_id": audit_id,
        "organisation": organisation_name,
        "framework": framework,
        "filename": file.filename,
        "policy_length_chars": result["policy_length_chars"],
        "total_chunks": result["total_chunks"],
        "summary": result["summary"],
        "matches": result["matches"],
    }


@router.post("/policy/report")
async def upload_policy_and_generate_report(
    file: UploadFile = File(...),
    framework: str = Form(default="DPDP"),
    organisation_name: str = Form(default="Unknown Organisation"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_auditor)
):
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(status_code=400, detail="Only PDF or TXT files are supported.")

    file_bytes = await file.read()
    if len(file_bytes) > MAX_SIZE_MB * 1024 * 1024:
        raise HTTPException(status_code=400, detail=f"File too large. Max size is {MAX_SIZE_MB}MB.")

    result = run_rag_pipeline(file_bytes, db, framework, file.content_type)
    if "error" in result:
        raise HTTPException(status_code=422, detail=result["error"])

    findings = [{**m, "score": m["similarity_score"], "matched_keywords": [], "missing_keywords": []} for m in result["matches"]]
    save_audit(db, current_user, framework, file.filename, organisation_name, result, findings)

    pdf_bytes = generate_pdf(organisation=organisation_name, framework=framework, summary=result["summary"], findings=findings)
    filename = f"ACGA_{organisation_name.replace(' ', '_')}_{framework}_{datetime.now().strftime('%Y%m%d')}.pdf"
    return Response(content=pdf_bytes, media_type="application/pdf",
                    headers={"Content-Disposition": f"attachment; filename={filename}"})


@router.post("/policy/llm-analyse")
async def upload_policy_with_llm(
    file: UploadFile = File(...),
    framework: str = Form(default="DPDP"),
    organisation_name: str = Form(default="Unknown Organisation"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_auditor)
):
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(status_code=400, detail="Only PDF or TXT files are supported.")

    file_bytes = await file.read()
    if len(file_bytes) > MAX_SIZE_MB * 1024 * 1024:
        raise HTTPException(status_code=400, detail=f"File too large. Max size is {MAX_SIZE_MB}MB.")

    result = run_rag_pipeline(file_bytes, db, framework, file.content_type)
    if "error" in result:
        raise HTTPException(status_code=422, detail=result["error"])

    enriched = []
    for m in result["matches"]:
        if m["status"] in ("NON_COMPLIANT", "PARTIAL"):
            llm = explain_gap(control_id=m["control_id"], title=m["title"], section=m["section"],
                              status=m["status"], matched_chunk=m["matched_chunk"], remediation=m["remediation"])
            m["llm_explanation"] = llm.get("explanation", "")
            m["llm_priority_action"] = llm.get("priority_action", "")
        else:
            m["llm_explanation"] = ""
            m["llm_priority_action"] = ""
        enriched.append(m)

    executive_summary = explain_summary(organisation_name, result["summary"])
    audit_id = save_audit(db, current_user, framework, file.filename, organisation_name, result, enriched, executive_summary)

    return {
        "audit_id": audit_id,
        "organisation": organisation_name,
        "framework": framework,
        "executive_summary": executive_summary,
        "summary": result["summary"],
        "matches": enriched,
    }
