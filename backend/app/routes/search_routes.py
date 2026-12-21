from fastapi import APIRouter, Depends
from app.schemas.search_schema import ResumeSearchRequest
from app.services.search_service import search_resumes
from app.dependencies.auth_dependency import require_role
from app.services.candidate_explanation_service import (
    generate_candidate_explanation
)

router = APIRouter(
    prefix="/search",
    tags=["Resume Search"]
)

@router.post("/resumes")
def search_resume_endpoint(
    request: ResumeSearchRequest,
    current_user: dict = Depends(require_role("recruiter"))
):
   
    results = search_resumes(
        query=request.query,
        skills=request.skills,
        min_experience=request.min_experience,
        location=request.location
    )
   
    for candidate in results:
        candidate["ai_explanation"] = generate_candidate_explanation(
            search_query=request.query,
            candidate=candidate,
            required_skills=request.skills
        )
        candidate["download_url"] = (
            f"/resumes/{candidate['resume_id']}/download"
        )

    return {
        "message": "Resume search completed successfully",
        "total_candidates": len(results),
        "results": results
    }
