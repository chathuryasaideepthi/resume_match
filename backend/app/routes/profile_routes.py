from fastapi import APIRouter, Depends
from app.schemas.profile_schema import CandidateProfileRequest,CandidateProfileResult
from app.controllers.profile_controller import save_candidate_profile, get_candidate_profile
from app.dependencies.auth_dependency import require_role

router = APIRouter(
    prefix="/profiles",
    tags=["Candidate Profiles"]
)

@router.post("/me")
def create_or_update_profile(
    profile: CandidateProfileRequest,
    current_user: dict = Depends(require_role("candidate"))
):
    return save_candidate_profile(profile, current_user)

@router.get("/me", response_model=CandidateProfileResult)
def fetch_candidate_profile(
    current_user: dict = Depends(require_role("candidate"))
):
    return get_candidate_profile(current_user)