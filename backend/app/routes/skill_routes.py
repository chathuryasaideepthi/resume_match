from fastapi import APIRouter, Depends
from app.schemas.skill_schema import AddSkillRequest
from app.controllers.skill_controller import add_candidate_skill,get_candidate_skills,delete_candidate_skill
from app.dependencies.auth_dependency import require_role

router = APIRouter(prefix="/skills", tags=["Candidate Skills"])

@router.post("/me")
def add_skill(
    skill: AddSkillRequest,
    current_user: dict = Depends(require_role("candidate"))
):
    return add_candidate_skill(
        skill.skill_name,
        current_user
    )

@router.get("/me")
def fetch_candidate_skills(
    current_user: dict = Depends(require_role("candidate"))
):
    return get_candidate_skills(current_user)

@router.delete("/me/{skill_id}")
def remove_candidate_skill(
    skill_id: int,
    current_user: dict = Depends(require_role("candidate"))
):
    return delete_candidate_skill(skill_id, current_user)