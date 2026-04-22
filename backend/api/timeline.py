from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from backend.core.database import get_db
from backend.core.security import require_viewer
from backend.models.users import User
from backend.models.audit import AuditHistory
from backend.models.evidence import Evidence

router = APIRouter(prefix="/api/v1/timeline", tags=["Timeline"])


@router.get("")
def get_timeline(
    event_type: str = Query(default="ALL"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_viewer)
):
    events = []

    if event_type in ("ALL", "AUDIT"):
        audits = db.query(AuditHistory).filter(
            AuditHistory.org_id == current_user.org_id
        ).order_by(AuditHistory.created_at.desc()).all()

        prev_score = None
        for a in reversed(audits):
            delta = None
            if prev_score is not None:
                delta = round(a.compliance_percentage - prev_score, 1)
            prev_score = a.compliance_percentage

            events.append({
                "event_id":    f"audit-{a.id}",
                "event_type":  "AUDIT",
                "icon":        "📋",
                "title":       f"{a.audit_type} — {a.framework}",
                "description": f"{a.organisation_name} — {a.filename}",
                "score":       a.compliance_percentage,
                "score_delta": delta,
                "framework":   a.framework,
                "audit_id":    a.id,
                "created_at":  a.created_at.isoformat() if a.created_at else None,
            })

    if event_type in ("ALL", "EVIDENCE"):
        evidence_list = db.query(Evidence).filter(
            Evidence.org_id == current_user.org_id
        ).order_by(Evidence.created_at.desc()).all()

        for e in evidence_list:
            events.append({
                "event_id":    f"evidence-{e.id}",
                "event_type":  "EVIDENCE",
                "icon":        "📄",
                "title":       f"Evidence Uploaded — {e.control_id}",
                "description": f"{e.filename} — {e.sufficiency_verdict} ({e.evidence_type})",
                "score":       round(e.confidence * 100, 1),
                "score_delta": None,
                "framework":   e.framework,
                "audit_id":    None,
                "created_at":  e.created_at.isoformat() if e.created_at else None,
            })

    events.sort(key=lambda x: x["created_at"] or "", reverse=True)
    return {"events": events, "total": len(events)}
