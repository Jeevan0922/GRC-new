from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from datetime import date, timedelta

from backend.core.database import get_db
from backend.core.security import require_auditor, require_viewer, require_org_admin
from backend.models.users import User
from backend.models.schedule import AuditSchedule

router = APIRouter(prefix="/api/v1/schedules", tags=["Audit Schedules"])

FREQ_OPTIONS = {30: "Monthly", 90: "Quarterly", 180: "Semi-Annual", 365: "Annual"}


class ScheduleCreate(BaseModel):
    framework:      str
    label:          str
    frequency_days: int = 90
    next_run:       date
    notify_email:   Optional[str] = None


class ScheduleUpdate(BaseModel):
    label:          Optional[str] = None
    frequency_days: Optional[int] = None
    next_run:       Optional[date] = None
    is_active:      Optional[bool] = None
    notify_email:   Optional[str] = None


def _serialize(s: AuditSchedule) -> dict:
    today = date.today()
    days_until = (s.next_run - today).days if s.next_run else None
    return {
        "id":             s.id,
        "framework":      s.framework,
        "label":          s.label,
        "frequency_days": s.frequency_days,
        "frequency_label": FREQ_OPTIONS.get(s.frequency_days, f"Every {s.frequency_days}d"),
        "next_run":       s.next_run.isoformat() if s.next_run else None,
        "last_run":       s.last_run.isoformat() if s.last_run else None,
        "is_active":      s.is_active,
        "notify_email":   s.notify_email,
        "days_until":     days_until,
        "overdue":        bool(s.is_active and days_until is not None and days_until < 0),
        "due_soon":       bool(s.is_active and days_until is not None and 0 <= days_until <= 7),
        "created_at":     s.created_at.isoformat() if s.created_at else None,
    }


@router.post("", status_code=201)
def create_schedule(body: ScheduleCreate, db: Session = Depends(get_db),
                    current_user: User = Depends(require_org_admin)):
    sched = AuditSchedule(org_id=current_user.org_id, created_by=current_user.id, **body.model_dump())
    db.add(sched)
    db.commit()
    db.refresh(sched)
    return _serialize(sched)


@router.get("")
def list_schedules(db: Session = Depends(get_db), current_user: User = Depends(require_viewer)):
    scheds = db.query(AuditSchedule).filter(
        AuditSchedule.org_id == current_user.org_id
    ).order_by(AuditSchedule.next_run.asc()).all()
    return [_serialize(s) for s in scheds]


@router.get("/alerts")
def get_alerts(db: Session = Depends(get_db), current_user: User = Depends(require_viewer)):
    """Return overdue + due-within-7-days schedules for dashboard banner."""
    today = date.today()
    scheds = db.query(AuditSchedule).filter(
        AuditSchedule.org_id == current_user.org_id,
        AuditSchedule.is_active == True,
    ).all()
    overdue  = [_serialize(s) for s in scheds if s.next_run and s.next_run < today]
    due_soon = [_serialize(s) for s in scheds if s.next_run and today <= s.next_run <= today + timedelta(days=7)]
    return {"overdue": overdue, "due_soon": due_soon}


@router.patch("/{schedule_id}")
def update_schedule(schedule_id: int, body: ScheduleUpdate, db: Session = Depends(get_db),
                    current_user: User = Depends(require_org_admin)):
    sched = db.query(AuditSchedule).filter(
        AuditSchedule.id == schedule_id,
        AuditSchedule.org_id == current_user.org_id,
    ).first()
    if not sched:
        raise HTTPException(status_code=404, detail="Schedule not found")
    for field, val in body.model_dump(exclude_none=True).items():
        setattr(sched, field, val)
    db.commit()
    db.refresh(sched)
    return _serialize(sched)


@router.post("/{schedule_id}/mark-run")
def mark_run(schedule_id: int, db: Session = Depends(get_db),
             current_user: User = Depends(require_auditor)):
    """Mark a schedule as run today and advance next_run by frequency_days."""
    sched = db.query(AuditSchedule).filter(
        AuditSchedule.id == schedule_id,
        AuditSchedule.org_id == current_user.org_id,
    ).first()
    if not sched:
        raise HTTPException(status_code=404, detail="Schedule not found")
    today = date.today()
    sched.last_run = today
    sched.next_run = today + timedelta(days=sched.frequency_days)
    db.commit()
    db.refresh(sched)
    return _serialize(sched)


@router.delete("/{schedule_id}", status_code=204)
def delete_schedule(schedule_id: int, db: Session = Depends(get_db),
                    current_user: User = Depends(require_org_admin)):
    sched = db.query(AuditSchedule).filter(
        AuditSchedule.id == schedule_id,
        AuditSchedule.org_id == current_user.org_id,
    ).first()
    if not sched:
        raise HTTPException(status_code=404, detail="Schedule not found")
    db.delete(sched)
    db.commit()
