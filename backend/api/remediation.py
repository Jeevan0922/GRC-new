from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from datetime import date, datetime, timezone

from backend.core.database import get_db
from backend.core.security import require_auditor, require_viewer, require_org_admin
from backend.models.users import User
from backend.models.remediation import RemediationTask

router = APIRouter(prefix="/api/v1/remediation", tags=["Remediation"])


class TaskCreate(BaseModel):
    control_id:  str
    framework:   str
    title:       str
    severity:    str
    priority:    str = "MEDIUM"
    notes:       Optional[str] = None
    due_date:    Optional[date] = None
    assigned_to: Optional[int] = None


class TaskUpdate(BaseModel):
    status:      Optional[str] = None
    priority:    Optional[str] = None
    notes:       Optional[str] = None
    due_date:    Optional[date] = None
    assigned_to: Optional[int] = None


def _serialize(t: RemediationTask, db: Session) -> dict:
    assignee = None
    if t.assigned_to:
        u = db.query(User).filter(User.id == t.assigned_to).first()
        assignee = {"user_id": u.id, "full_name": u.full_name, "email": u.email} if u else None
    return {
        "id":          t.id,
        "control_id":  t.control_id,
        "framework":   t.framework,
        "title":       t.title,
        "severity":    t.severity,
        "status":      t.status,
        "priority":    t.priority,
        "notes":       t.notes,
        "due_date":    t.due_date.isoformat() if t.due_date else None,
        "resolved_at": t.resolved_at.isoformat() if t.resolved_at else None,
        "created_at":  t.created_at.isoformat() if t.created_at else None,
        "assigned_to": assignee,
        "overdue":     bool(t.due_date and t.due_date < date.today() and t.status not in ("RESOLVED", "WONT_FIX")),
    }


@router.post("", status_code=201)
def create_task(body: TaskCreate, db: Session = Depends(get_db),
                current_user: User = Depends(require_auditor)):
    task = RemediationTask(
        org_id=current_user.org_id,
        created_by=current_user.id,
        **body.model_dump(),
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return _serialize(task, db)


@router.get("")
def list_tasks(
    status: Optional[str] = None,
    framework: Optional[str] = None,
    severity: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_viewer),
):
    q = db.query(RemediationTask).filter(RemediationTask.org_id == current_user.org_id)
    if status:    q = q.filter(RemediationTask.status == status)
    if framework: q = q.filter(RemediationTask.framework == framework)
    if severity:  q = q.filter(RemediationTask.severity == severity)
    tasks = q.order_by(RemediationTask.due_date.asc().nullslast(), RemediationTask.created_at.desc()).all()
    return [_serialize(t, db) for t in tasks]


@router.get("/stats")
def task_stats(db: Session = Depends(get_db), current_user: User = Depends(require_viewer)):
    tasks = db.query(RemediationTask).filter(RemediationTask.org_id == current_user.org_id).all()
    today = date.today()
    return {
        "total":       len(tasks),
        "open":        sum(1 for t in tasks if t.status == "OPEN"),
        "in_progress": sum(1 for t in tasks if t.status == "IN_PROGRESS"),
        "resolved":    sum(1 for t in tasks if t.status == "RESOLVED"),
        "wont_fix":    sum(1 for t in tasks if t.status == "WONT_FIX"),
        "overdue":     sum(1 for t in tasks if t.due_date and t.due_date < today and t.status not in ("RESOLVED", "WONT_FIX")),
        "critical_open": sum(1 for t in tasks if t.severity == "CRITICAL" and t.status not in ("RESOLVED", "WONT_FIX")),
    }


@router.patch("/{task_id}")
def update_task(task_id: int, body: TaskUpdate, db: Session = Depends(get_db),
                current_user: User = Depends(require_auditor)):
    task = db.query(RemediationTask).filter(
        RemediationTask.id == task_id,
        RemediationTask.org_id == current_user.org_id,
    ).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    for field, val in body.model_dump(exclude_none=True).items():
        setattr(task, field, val)

    if body.status == "RESOLVED" and not task.resolved_at:
        task.resolved_at = datetime.now(timezone.utc)
    elif body.status and body.status != "RESOLVED":
        task.resolved_at = None

    db.commit()
    db.refresh(task)
    return _serialize(task, db)


@router.delete("/{task_id}", status_code=204)
def delete_task(task_id: int, db: Session = Depends(get_db),
                current_user: User = Depends(require_org_admin)):
    task = db.query(RemediationTask).filter(
        RemediationTask.id == task_id,
        RemediationTask.org_id == current_user.org_id,
    ).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    db.delete(task)
    db.commit()


@router.post("/bulk-create")
def bulk_create_from_audit(
    audit_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_auditor),
):
    """Create remediation tasks for all NON_COMPLIANT/PARTIAL findings from an audit."""
    from backend.models.audit import AuditHistory
    audit = db.query(AuditHistory).filter(
        AuditHistory.id == audit_id,
        AuditHistory.org_id == current_user.org_id,
    ).first()
    if not audit:
        raise HTTPException(status_code=404, detail="Audit not found")

    created = 0
    for f in audit.findings_json:
        if f.get("status") not in ("NON_COMPLIANT", "PARTIAL"):
            continue
        # Skip if task already exists for this control in this org
        exists = db.query(RemediationTask).filter(
            RemediationTask.org_id == current_user.org_id,
            RemediationTask.control_id == f["control_id"],
            RemediationTask.status.notin_(["RESOLVED", "WONT_FIX"]),
        ).first()
        if exists:
            continue
        task = RemediationTask(
            org_id=current_user.org_id,
            created_by=current_user.id,
            control_id=f["control_id"],
            framework=f.get("framework", audit.framework),
            title=f.get("title", f["control_id"]),
            severity=f.get("severity_band", "MEDIUM"),
            priority="HIGH" if f.get("severity_band") in ("CRITICAL", "HIGH") else "MEDIUM",
            status="OPEN",
        )
        db.add(task)
        created += 1

    db.commit()
    return {"created": created, "audit_id": audit_id}
