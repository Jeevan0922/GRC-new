from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from backend.core.database import get_db
from backend.core.security import require_org_admin, get_current_user
from backend.core.security import hash_password
from backend.models.users import User, UserRole, Organisation

router = APIRouter(prefix="/api/v1/org", tags=["User Management"])


class CreateUserRequest(BaseModel):
    email: str
    full_name: str
    password: str
    role: UserRole = UserRole.auditor


class UpdateUserRequest(BaseModel):
    role: UserRole = None
    is_active: bool = None


@router.get("/users")
def list_org_users(db: Session = Depends(get_db), current_user: User = Depends(require_org_admin)):
    users = db.query(User).filter(User.org_id == current_user.org_id).all()
    return [{
        "user_id":    u.id,
        "email":      u.email,
        "full_name":  u.full_name,
        "role":       u.role.value,
        "is_active":  u.is_active,
        "created_at": u.created_at.isoformat() if u.created_at else None,
    } for u in users]


@router.post("/users", status_code=201)
def create_org_user(request: CreateUserRequest, db: Session = Depends(get_db),
                    current_user: User = Depends(require_org_admin)):
    if db.query(User).filter(User.email == request.email).first():
        raise HTTPException(status_code=400, detail="Email already registered")

    if request.role == UserRole.super_admin:
        raise HTTPException(status_code=403, detail="Cannot create super_admin via this endpoint")

    user = User(
        email=request.email,
        full_name=request.full_name,
        hashed_password=hash_password(request.password),
        role=request.role,
        org_id=current_user.org_id,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"user_id": user.id, "email": user.email, "role": user.role.value, "org_id": user.org_id}


@router.patch("/users/{user_id}")
def update_org_user(user_id: int, request: UpdateUserRequest, db: Session = Depends(get_db),
                    current_user: User = Depends(require_org_admin)):
    user = db.query(User).filter(User.id == user_id, User.org_id == current_user.org_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if user.id == current_user.id:
        raise HTTPException(status_code=400, detail="Cannot modify your own account")

    if request.role is not None:
        if request.role == UserRole.super_admin:
            raise HTTPException(status_code=403, detail="Cannot assign super_admin role")
        user.role = request.role
    if request.is_active is not None:
        user.is_active = request.is_active

    db.commit()
    return {"user_id": user.id, "role": user.role.value, "is_active": user.is_active}
