from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from backend.core.database import get_db
from backend.core.security import require_viewer, require_auditor
from backend.models.audit import AuditHistory
from backend.models.users import User

router = APIRouter(prefix="/api/v1/audits", tags=["Audit History"])


@router.get("/trend")
def get_compliance_trend(db: Session = Depends(get_db), current_user: User = Depends(require_viewer)):
    audits = db.query(AuditHistory)\
        .filter(AuditHistory.org_id == current_user.org_id)\
        .order_by(AuditHistory.created_at.asc())\
        .all()

    points = [{
        "date": a.created_at.isoformat() if a.created_at else None,
        "compliance_percentage": round(a.compliance_percentage, 1),
        "framework": a.framework,
        "filename": a.filename,
    } for a in audits]

    if len(points) >= 2:
        latest = points[-1]["compliance_percentage"]
        previous = points[-2]["compliance_percentage"]
        trend = "up" if latest > previous else "down" if latest < previous else "flat"
    elif len(points) == 1:
        trend = "flat"
    else:
        trend = "flat"

    return {"trend": trend, "points": points}


@router.get("/history")
def get_audit_history(db: Session = Depends(get_db), current_user: User = Depends(require_viewer)):
    audits = db.query(AuditHistory)\
        .filter(AuditHistory.org_id == current_user.org_id)\
        .order_by(AuditHistory.created_at.desc())\
        .all()
    return [{
        "audit_id":             a.id,
        "framework":            a.framework,
        "filename":             a.filename,
        "organisation_name":    a.organisation_name,
        "compliance_percentage": a.compliance_percentage,
        "max_penalty_inr":      a.max_penalty_inr,
        "status":               a.status,
        "created_at":           a.created_at.isoformat() if a.created_at else None,
    } for a in audits]


@router.get("/heatmap")
def get_risk_heatmap(db: Session = Depends(get_db), current_user: User = Depends(require_viewer)):
    """Aggregate latest status per control across all org audits for the heatmap."""
    audits = db.query(AuditHistory).filter(
        AuditHistory.org_id == current_user.org_id
    ).order_by(AuditHistory.created_at.desc()).all()

    # Latest status per control_id (first audit in desc order wins)
    seen: dict = {}
    for audit in audits:
        for f in (audit.findings_json or []):
            cid = f.get("control_id")
            if cid and cid not in seen:
                seen[cid] = {
                    "control_id":   cid,
                    "title":        f.get("title", cid),
                    "framework":    f.get("framework", audit.framework),
                    "severity":     f.get("severity_band", "MEDIUM"),
                    "status":       f.get("status", "NON_COMPLIANT"),
                    "score":        round(f.get("similarity_score", f.get("score", 0)) * 100, 1),
                    "penalty":      f.get("penalty_max_inr", 0),
                    "audit_id":     audit.id,
                    "audit_date":   audit.created_at.isoformat() if audit.created_at else None,
                }
    return list(seen.values())


@router.get("/history/{audit_id}")
def get_audit_detail(audit_id: int, db: Session = Depends(get_db), current_user: User = Depends(require_viewer)):
    audit = db.query(AuditHistory).filter(
        AuditHistory.id == audit_id,
        AuditHistory.org_id == current_user.org_id
    ).first()
    if not audit:
        raise HTTPException(status_code=404, detail="Audit not found")
    return {
        "audit_id":             audit.id,
        "framework":            audit.framework,
        "filename":             audit.filename,
        "organisation_name":    audit.organisation_name,
        "compliance_percentage": audit.compliance_percentage,
        "max_penalty_inr":      audit.max_penalty_inr,
        "status":               audit.status,
        "created_at":           audit.created_at.isoformat() if audit.created_at else None,
        "summary":              audit.summary_json,
        "findings":             audit.findings_json,
    }
