from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from backend.core.database import get_db
from backend.core.security import require_viewer
from backend.models.users import User
from backend.models.audit import AuditHistory
from backend.services.crossmap import get_control_mappings, get_full_matrix

router = APIRouter(prefix="/api/v1/crossmap", tags=["Cross-Framework Mapper"])


@router.get("/matrix")
def crossmap_matrix(
    org_scoped: bool = Query(default=True),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_viewer)
):
    result = get_full_matrix(db)

    if org_scoped:
        # Get frameworks this org has actually audited
        org_frameworks = set(
            row[0] for row in
            db.query(AuditHistory.framework)
            .filter(AuditHistory.org_id == current_user.org_id)
            .distinct().all()
        )
        if org_frameworks:
            result["matrix"] = [
                row for row in result["matrix"]
                if row["framework"] in org_frameworks
            ]
            result["org_frameworks"] = list(org_frameworks)
        else:
            result["org_frameworks"] = []
    else:
        result["org_frameworks"] = None

    return result


@router.get("/{control_id}")
def crossmap_control(control_id: str, db: Session = Depends(get_db), current_user: User = Depends(require_viewer)):
    return get_control_mappings(control_id.upper(), db)
