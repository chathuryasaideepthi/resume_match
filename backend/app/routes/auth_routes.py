from fastapi import APIRouter, HTTPException,Depends
from psycopg.errors import UniqueViolation
from app.schemas.auth_schema import RegisterRequest
from app.controllers.auth_controller import register_user,login_user
from app.schemas.login_schema import LoginRequest
from app.dependencies.auth_dependency import (
    get_current_user,
    require_role
)

router = APIRouter(prefix="/auth", tags=["Authentication"])

@router.post("/register")
def register(user: RegisterRequest):

    try:
        new_user = register_user(user)
        return {
            "message": "Registration successful",
            "user": {
                "id": new_user[0],
                "name": new_user[1],
                "email": new_user[2],
                "role": new_user[3]
            }
        }

    except UniqueViolation:
        raise HTTPException(
            status_code=409,
            detail="Email already registered"
        )

@router.post("/login")
def login(user: LoginRequest):

    result = login_user(user.email, user.password)

    if result is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )
    return {
        "message": "Login successful",
        "user": {
            "id": result["id"],
            "name": result["name"],
            "email": result["email"],
            "role": result["role"]
        },
        "access_token": result["access_token"],
        "token_type": result["token_type"]
    }


@router.get("/me")
def get_my_profile(
    current_user: dict = Depends(get_current_user)
):
    return {
        "message": "Authenticated successfully",
        "user": current_user
    }


@router.get("/candidate-dashboard")
def candidate_dashboard(
    current_user: dict = Depends(require_role("candidate"))
):
    return {
        "message": "Welcome to Candidate Dashboard",
        "user": current_user
    }

@router.get("/recruiter-dashboard")
def recruiter_dashboard(
    current_user: dict = Depends(require_role("recruiter"))
):
    return {
        "message": "Welcome to Recruiter Dashboard",
        "user": current_user
    }
