from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from app.api.deps import get_current_admin
from app.core.security import create_access_token, verify_password
from app.db.session import get_db
from app.models import AdminUser
from app.schemas.auth import AdminLoginResponse, AdminProfile

router = APIRouter(prefix="/auth", tags=["Admin Authentication"])

@router.post("/login", response_model=AdminLoginResponse)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)) -> AdminLoginResponse:
    admin = db.query(AdminUser).filter(AdminUser.email == form_data.username.lower()).first()
    if not admin or not admin.is_active or not verify_password(form_data.password, admin.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Incorrect email or password", headers={"WWW-Authenticate": "Bearer"})
    return AdminLoginResponse(access_token=create_access_token(admin.email))

@router.get("/me", response_model=AdminProfile)
def get_profile(current_admin: AdminUser = Depends(get_current_admin)) -> AdminUser:
    return current_admin
