from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from app.database.connection import get_connection
from app.dependencies.auth_dependency import require_role

router = APIRouter(
    prefix="/resumes",
    tags=["Resume Download"]
)

@router.get("/{resume_id}/download")
def download_resume(
    resume_id: int,
    current_user: dict = Depends(require_role("recruiter"))
):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT original_filename, file_path
                FROM resumes
                WHERE id = %s;
                """,
                (resume_id,)
            )
            resume = cur.fetchone()
        if not resume:
            raise HTTPException(
                status_code=404,
                detail="Resume not found"
            )
        original_filename = resume[0]
        file_path = Path(resume[1]).resolve()
        # Ensure the file belongs to the resume uploads directory
        upload_dir = (
            Path(__file__).resolve().parents[2]
            / "uploads"
            / "resumes"
        ).resolve()
        if not file_path.is_relative_to(upload_dir):
            raise HTTPException(
                status_code=403,
                detail="Invalid resume file path"
            )
        if not file_path.is_file():
            raise HTTPException(
                status_code=404,
                detail="Resume file not found on server"
            )
        return FileResponse(
            path=str(file_path),
            filename=original_filename,
            media_type="application/octet-stream"
        )
    finally:
        conn.close()
