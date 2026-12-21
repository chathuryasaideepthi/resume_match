from fastapi import APIRouter, UploadFile, File, Depends, HTTPException
from app.dependencies.auth_dependency import require_role
from app.controllers.resume_controller import upload_resume

router = APIRouter(
    prefix="/resumes",
    tags=["Resumes"]
)

@router.post("/upload")
async def upload_resume_route(
    file: UploadFile = File(...),
    current_user: dict = Depends(require_role("candidate"))
):
    return await upload_resume(file, current_user)
