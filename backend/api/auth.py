from fastapi import APIRouter, Depends, HTTPException, status, Request, Response, Cookie
from fastapi.security import OAuth2PasswordRequestForm
from slowapi import Limiter
from slowapi.util import get_remote_address
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from backend.core.database import get_db
from backend.core.security import (
    hash_password, verify_password,
    create_access_token, create_refresh_token,
    refresh_access_token, revoke_token, get_current_user
)
from backend.models.users import User, Organisation, UserRole

router  = APIRouter(prefix="/auth", tags=["Authentication"])
limiter = Limiter(key_func=get_remote_address)

COOKIE_OPTS = dict(httponly=True, secure=False, samesite="lax", max_age=60 * 30)  # 30 min
REFRESH_COOKIE_OPTS = dict(httponly=True, secure=False, samesite="lax", max_age=60 * 60 * 24 * 7)  # 7 days


class RegisterRequest(BaseModel):
    email: str
    password: str
    full_name: str
    organisation_name: str
    industry: str = "IT_SERVICES"
    role: UserRole = UserRole.org_admin


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    org_id: int
    user_id: int


def _set_auth_cookies(response: Response, access_token: str, refresh_token: str):
    response.set_cookie(key="access_token_cookie", value=access_token, **COOKIE_OPTS)
    response.set_cookie(key="refresh_token_cookie", value=refresh_token, **REFRESH_COOKIE_OPTS)


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit("5/minute")
def register(request: Request, response: Response, body: RegisterRequest, db: Session = Depends(get_db)):
    if len(body.password) < 8:
        raise HTTPException(status_code=400, detail="Password must be at least 8 characters")
    if db.query(User).filter(User.email == body.email).first():
        raise HTTPException(status_code=400, detail="Email already registered")

    org = db.query(Organisation).filter(Organisation.name == body.organisation_name).first()
    if not org:
        org = Organisation(name=body.organisation_name, industry=body.industry)
        db.add(org)
        db.flush()

    user = User(
        email=body.email,
        hashed_password=hash_password(body.password),
        full_name=body.full_name,
        role=body.role,
        org_id=org.id,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    payload       = {"sub": str(user.id), "role": user.role.value, "org_id": user.org_id}
    access_token  = create_access_token(payload)
    refresh_token = create_refresh_token(payload)
    _set_auth_cookies(response, access_token, refresh_token)

    return TokenResponse(access_token=access_token, role=user.role.value, org_id=user.org_id, user_id=user.id)


@router.post("/login", response_model=TokenResponse)
@limiter.limit("10/minute")
def login(request: Request, response: Response, form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == form.username, User.is_active == True).first()
    if not user or not verify_password(form.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    payload       = {"sub": str(user.id), "role": user.role.value, "org_id": user.org_id}
    access_token  = create_access_token(payload)
    refresh_token = create_refresh_token(payload)
    _set_auth_cookies(response, access_token, refresh_token)

    return TokenResponse(access_token=access_token, role=user.role.value, org_id=user.org_id, user_id=user.id)


@router.post("/refresh")
@limiter.limit("20/minute")
def refresh(request: Request, response: Response,
            refresh_token_cookie: Optional[str] = Cookie(default=None),
            db: Session = Depends(get_db)):
    token = refresh_token_cookie
    if not token:
        raise HTTPException(status_code=401, detail="No refresh token")
    new_access = refresh_access_token(token, db)
    response.set_cookie(key="access_token_cookie", value=new_access, **COOKIE_OPTS)
    return {"access_token": new_access, "token_type": "bearer"}


@router.post("/logout")
def logout(response: Response, current_user: User = Depends(get_current_user)):
    response.delete_cookie("access_token_cookie")
    response.delete_cookie("refresh_token_cookie")
    return {"message": "Logged out successfully"}


@router.get("/me")
def get_me(current_user: User = Depends(get_current_user)):
    return {
        "user_id":   current_user.id,
        "email":     current_user.email,
        "full_name": current_user.full_name,
        "role":      current_user.role.value,
        "org_id":    current_user.org_id,
        "org_name":  current_user.organisation.name if current_user.organisation else None,
    }
