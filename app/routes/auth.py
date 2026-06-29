from fastapi import APIRouter, HTTPException
from app.models import SignupRequest, LoginRequest
from app.services.auth_service import create_user, verify_login, get_user_by_email

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post("/signup")
def signup(req: SignupRequest):
    if get_user_by_email(req.email):
        raise HTTPException(status_code=400, detail="Email already exists.")
    user = create_user(req)
    user.pop("password_hash", None)
    return {"message": "Signup successful", "user": user}


@router.post("/login")
def login(req: LoginRequest):
    user, login_type = verify_login(req.email, req.password)
    if not user:
        raise HTTPException(status_code=401, detail=login_type)
    user.pop("password_hash", None)
    return {"message": "Login successful", "login_type": login_type, "user": user}
