from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from backend.core.database import get_db
from backend.core.security import require_viewer
from backend.models.controls import Control
from backend.models.users import User

router = APIRouter(prefix="/api/v1/controls", tags=["Controls"])

@router.get("/")
def get_all_controls(framework: str = None, severity: str = None, db: Session = Depends(get_db), current_user: User = Depends(require_viewer)):
    query = db.query(Control)
    if framework:
        query = query.filter(Control.framework == framework.upper())
    if severity:
        query = query.filter(Control.severity_band == severity.upper())
    controls = query.all()
    return {"total": len(controls), "controls": [c.__dict__ for c in controls]}

@router.get("/{control_id}")
def get_control(control_id: str, db: Session = Depends(get_db), current_user: User = Depends(require_viewer)):
    control = db.query(Control).filter(Control.control_id == control_id.upper()).first()
    if not control:
        raise HTTPException(status_code=404, detail=f"Control {control_id} not found")
    return control.__dict__
