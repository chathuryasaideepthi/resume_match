
from fastapi import APIRouter, Depends

from app.schemas.search_schema import ResumeSearchRequest
from app.services.search_service import search_resumes
from app.dependencies.auth_dependency import require_role


router = APIRouter(prefix="/search", tags=["Resume Search"])



@router.post("/resumes")
def search_resume_endpoint(
    request: ResumeSearchRequest,
    current_user=Depends(require_role("recruiter"))
):
    search_response = search_resumes(
        query=request.query,
        skills=request.skills,
        min_experience=request.min_experience,
        location=request.location,
        limit=request.limit,
        offset=request.offset
    )

    results = search_response["results"]

    for candidate in results:
        candidate["download_url"] = (
            f"/resumes/{candidate['resume_id']}/download"
        )

    return {
        "message": "Resume search completed successfully",
        "total_candidates": search_response["total_candidates"],
        "returned_count": len(results),
        "ai_explanations_generated": False,
        "results": results
    }

