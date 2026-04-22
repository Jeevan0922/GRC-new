from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from backend.core.database import get_db
from backend.core.security import require_super_admin
from backend.models.users import User, Organisation
from backend.models.audit import AuditHistory
from backend.models.evidence import Evidence

router = APIRouter(prefix="/api/v1/admin", tags=["Super Admin"])


@router.get("/stats")
def platform_stats(db: Session = Depends(get_db), current_user: User = Depends(require_super_admin)):
    return {
        "total_organisations": db.query(Organisation).count(),
        "total_users":         db.query(User).count(),
        "total_audits":        db.query(AuditHistory).count(),
        "total_evidence":      db.query(Evidence).count(),
        "active_users":        db.query(User).filter(User.is_active == True).count(),
    }


@router.get("/orgs")
def list_all_orgs(db: Session = Depends(get_db), current_user: User = Depends(require_super_admin)):
    orgs = db.query(Organisation).all()
    result = []
    for org in orgs:
        user_count  = db.query(User).filter(User.org_id == org.id).count()
        audit_count = db.query(AuditHistory).filter(AuditHistory.org_id == org.id).count()
        result.append({
            "org_id":      org.id,
            "name":        org.name,
            "industry":    org.industry,
            "is_active":   org.is_active,
            "user_count":  user_count,
            "audit_count": audit_count,
            "created_at":  org.created_at.isoformat() if org.created_at else None,
        })
    return result


@router.get("/users")
def list_all_users(db: Session = Depends(get_db), current_user: User = Depends(require_super_admin)):
    users = db.query(User).all()
    return [{
        "user_id":   u.id,
        "email":     u.email,
        "full_name": u.full_name,
        "role":      u.role.value,
        "org_id":    u.org_id,
        "org_name":  u.organisation.name if u.organisation else None,
        "is_active": u.is_active,
        "created_at": u.created_at.isoformat() if u.created_at else None,
    } for u in users]


@router.get("/audits")
def list_all_audits(db: Session = Depends(get_db), current_user: User = Depends(require_super_admin)):
    audits = db.query(AuditHistory).order_by(AuditHistory.created_at.desc()).limit(100).all()
    return [{
        "audit_id":             a.id,
        "org_id":               a.org_id,
        "organisation_name":    a.organisation_name,
        "framework":            a.framework,
        "filename":             a.filename,
        "audit_type":           a.audit_type,
        "compliance_percentage": a.compliance_percentage,
        "status":               a.status,
        "created_at":           a.created_at.isoformat() if a.created_at else None,
    } for a in audits]
