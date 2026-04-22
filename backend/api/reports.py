from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel
from sqlalchemy.orm import Session
from backend.core.database import get_db
from backend.core.security import require_auditor, require_viewer
from backend.models.users import User
from backend.models.audit import AuditHistory
from backend.services.rule_engine import run_rule_engine, compute_summary
from backend.services.report_generator import generate_pdf, generate_docx, generate_soa
from backend.models.controls import Control
from dataclasses import asdict
from datetime import datetime

router = APIRouter(prefix="/api/v1/reports", tags=["Reports"])


def _attach_counterfactuals(findings: list, framework: str) -> list:
    """Run ML classifier on each non-compliant finding and attach counterfactuals."""
    try:
        from backend.ml.severity_classifier import get_classifier
        classifier = get_classifier()
        for f in findings:
            if f.get("status") == "COMPLIANT":
                f["counterfactuals"] = []
                continue
            result = classifier.predict({
                "framework":             framework,
                "risk_weight":           f.get("risk_weight", 0.5),
                "answer_score":          f.get("score", 0.5),
                "nlp_confidence":        f.get("score", 0.5),
                "negation_detected":     False,
                "evidence_count":        0,
                "days_since_last_audit": 90,
                "previous_severity":     0,
                "section_encoded":       0,
                "industry_type":         "IT_SERVICES",
                "company_size":          "SME",
                "org_flag_sdf":          False,
                "org_flag_cross_border": False,
            })
            f["counterfactuals"] = [
                {
                    "evidence_count":        cf.evidence_count,
                    "answer_score":          cf.answer_score,
                    "days_since_last_audit": cf.days_since_last_audit,
                    "nlp_confidence":        cf.nlp_confidence,
                    "resulting_class":       cf.resulting_class,
                }
                for cf in (result.counterfactuals or [])
            ]
    except Exception:
        for f in findings:
            f.setdefault("counterfactuals", [])
    return findings


class ReportRequest(BaseModel):
    policy_text: str
    framework: str = "DPDP"
    organisation_name: str = "Unknown Organisation"


@router.post("/generate")
def generate_report(request: ReportRequest, db: Session = Depends(get_db), current_user: User = Depends(require_auditor)):
    findings = run_rule_engine(request.policy_text, db, request.framework)
    summary  = compute_summary(findings)
    findings_list = _attach_counterfactuals([asdict(f) for f in findings], request.framework)
    pdf_bytes = generate_pdf(
        organisation=request.organisation_name,
        framework=request.framework,
        summary=summary,
        findings=findings_list,
    )
    filename = f"ACGA_{request.organisation_name.replace(' ', '_')}_{request.framework}_{datetime.now().strftime('%Y%m%d')}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


@router.get("/audit/{audit_id}")
def generate_audit_report(audit_id: int, db: Session = Depends(get_db), current_user: User = Depends(require_viewer)):
    audit = db.query(AuditHistory).filter(
        AuditHistory.id == audit_id,
        AuditHistory.org_id == current_user.org_id
    ).first()
    if not audit:
        raise HTTPException(status_code=404, detail="Audit not found")

    findings_raw = [{
        **f,
        "score": f.get("similarity_score", f.get("score", 0)),
        "matched_keywords": f.get("matched_keywords", []),
        "missing_keywords": f.get("missing_keywords", []),
    } for f in audit.findings_json]
    findings_list = _attach_counterfactuals(findings_raw, audit.framework)
    pdf_bytes = generate_pdf(
        organisation=audit.organisation_name,
        framework=audit.framework,
        summary=audit.summary_json,
        findings=findings_list,
    )
    filename = f"ACGA_{audit.organisation_name.replace(' ', '_')}_{audit.framework}_{audit.id}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


@router.post("/generate/docx")
def generate_report_docx(request: ReportRequest, db: Session = Depends(get_db), current_user: User = Depends(require_auditor)):
    findings = run_rule_engine(request.policy_text, db, request.framework)
    summary  = compute_summary(findings)
    docx_bytes = generate_docx(
        organisation=request.organisation_name,
        framework=request.framework,
        summary=summary,
        findings=[asdict(f) for f in findings],
    )
    filename = f"ACGA_{request.organisation_name.replace(' ', '_')}_{request.framework}_{datetime.now().strftime('%Y%m%d')}.docx"
    return Response(
        content=docx_bytes,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


@router.post("/generate/soa")
def generate_report_soa(request: ReportRequest, db: Session = Depends(get_db), current_user: User = Depends(require_auditor)):
    findings = run_rule_engine(request.policy_text, db, request.framework)
    controls = db.query(Control).filter(Control.framework == request.framework).all()
    controls_list = [{"control_id": c.control_id, "title": c.title, "category": c.category} for c in controls]
    soa_bytes = generate_soa(
        organisation=request.organisation_name,
        framework=request.framework,
        controls=controls_list,
        findings=[asdict(f) for f in findings],
    )
    filename = f"ACGA_SOA_{request.organisation_name.replace(' ', '_')}_{request.framework}_{datetime.now().strftime('%Y%m%d')}.docx"
    return Response(
        content=soa_bytes,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )
