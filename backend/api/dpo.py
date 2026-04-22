from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import date

from backend.core.database import get_db
from backend.core.security import require_org_admin, require_viewer
from backend.models.users import User
from backend.models.dpo import DPOAppointment

router = APIRouter(prefix="/api/v1/dpo", tags=["DPO Tracker"])


class DPOCreate(BaseModel):
    full_name:             str
    email:                 str
    phone:                 Optional[str] = None
    is_external:           bool = False
    organisation_name:     Optional[str] = None
    appointed_on:          date
    term_end_date:         Optional[date] = None
    renewal_reminder_days: int = 30
    framework:             str = "DPDP"
    legal_basis:           Optional[str] = None
    notes:                 Optional[str] = None


class DPOUpdate(BaseModel):
    full_name:             Optional[str] = None
    email:                 Optional[str] = None
    phone:                 Optional[str] = None
    is_external:           Optional[bool] = None
    organisation_name:     Optional[str] = None
    appointed_on:          Optional[date] = None
    term_end_date:         Optional[date] = None
    renewal_reminder_days: Optional[int] = None
    framework:             Optional[str] = None
    legal_basis:           Optional[str] = None
    notes:                 Optional[str] = None
    is_active:             Optional[bool] = None


def _serialize(d: DPOAppointment) -> dict:
    today = date.today()

    days_until_expiry = None
    renewal_due       = False
    expired           = False

    if d.term_end_date:
        days_until_expiry = (d.term_end_date - today).days
        expired           = days_until_expiry < 0
        renewal_due       = not expired and days_until_expiry <= d.renewal_reminder_days

    return {
        "id":                    d.id,
        "org_id":                d.org_id,
        "full_name":             d.full_name,
        "email":                 d.email,
        "phone":                 d.phone,
        "is_external":           d.is_external,
        "organisation_name":     d.organisation_name,
        "appointed_on":          d.appointed_on.isoformat() if d.appointed_on else None,
        "term_end_date":         d.term_end_date.isoformat() if d.term_end_date else None,
        "renewal_reminder_days": d.renewal_reminder_days,
        "days_until_expiry":     days_until_expiry,
        "renewal_due":           renewal_due,
        "expired":               expired,
        "framework":             d.framework,
        "legal_basis":           d.legal_basis,
        "notes":                 d.notes,
        "is_active":             d.is_active,
        "created_at":            d.created_at.isoformat() if d.created_at else None,
        "updated_at":            d.updated_at.isoformat() if d.updated_at else None,
    }


@router.post("", status_code=201)
def appoint_dpo(
    body: DPOCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_org_admin),
):
    existing = db.query(DPOAppointment).filter(
        DPOAppointment.org_id == current_user.org_id,
        DPOAppointment.is_active == True,
    ).first()
    if existing:
        raise HTTPException(
            status_code=409,
            detail="An active DPO appointment already exists. Update or deactivate it first."
        )
    dpo = DPOAppointment(
        org_id=current_user.org_id,
        created_by=current_user.id,
        **body.model_dump(),
    )
    db.add(dpo)
    db.commit()
    db.refresh(dpo)
    return _serialize(dpo)


@router.get("")
def get_dpo(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_viewer),
):
    """Return the current active DPO appointment for the organisation."""
    dpo = db.query(DPOAppointment).filter(
        DPOAppointment.org_id == current_user.org_id,
        DPOAppointment.is_active == True,
    ).first()
    if not dpo:
        raise HTTPException(status_code=404, detail="No active DPO appointment found.")
    return _serialize(dpo)


@router.get("/status")
def dpo_status(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_viewer),
):
    """
    Compliance status summary for the DPO appointment.
    Returns appointment health, renewal alerts, and regulatory gap flags.
    """
    dpo = db.query(DPOAppointment).filter(
        DPOAppointment.org_id == current_user.org_id,
        DPOAppointment.is_active == True,
    ).first()

    if not dpo:
        return {
            "appointed":      False,
            "compliance_gap": True,
            "message":        "No DPO appointed. Required under DPDP Act 2023 / GDPR Article 37.",
        }

    serialized = _serialize(dpo)
    gaps = []

    if serialized["expired"]:
        gaps.append("DPO term has expired — renew appointment immediately.")
    elif serialized["renewal_due"]:
        gaps.append(f"DPO term expires in {serialized['days_until_expiry']} days — initiate renewal.")

    if not dpo.legal_basis:
        gaps.append("Legal basis for appointment not documented.")

    return {
        "appointed":      True,
        "compliance_gap": len(gaps) > 0,
        "gaps":           gaps,
        "dpo":            serialized,
    }


@router.get("/history")
def dpo_history(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_viewer),
):
    """Return all DPO appointments (including past) for audit trail."""
    records = db.query(DPOAppointment).filter(
        DPOAppointment.org_id == current_user.org_id,
    ).order_by(DPOAppointment.appointed_on.desc()).all()
    return [_serialize(r) for r in records]


@router.patch("/{dpo_id}")
def update_dpo(
    dpo_id: int,
    body: DPOUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_org_admin),
):
    dpo = db.query(DPOAppointment).filter(
        DPOAppointment.id == dpo_id,
        DPOAppointment.org_id == current_user.org_id,
    ).first()
    if not dpo:
        raise HTTPException(status_code=404, detail="DPO appointment not found.")
    for field, val in body.model_dump(exclude_none=True).items():
        setattr(dpo, field, val)
    db.commit()
    db.refresh(dpo)
    return _serialize(dpo)


@router.delete("/{dpo_id}", status_code=204)
def deactivate_dpo(
    dpo_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_org_admin),
):
    dpo = db.query(DPOAppointment).filter(
        DPOAppointment.id == dpo_id,
        DPOAppointment.org_id == current_user.org_id,
    ).first()
    if not dpo:
        raise HTTPException(status_code=404, detail="DPO appointment not found.")
    dpo.is_active = False
    db.commit()
