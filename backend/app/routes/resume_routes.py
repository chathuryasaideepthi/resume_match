from fastapi import APIRouter, UploadFile, File, Depends, HTTPException
from app.dependencies.auth_dependency import require_role
from app.controllers.resume_controller import upload_resume
import mimetypes
from pathlib import Path
from fastapi.responses import FileResponse
from app.database.connection import get_connection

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

@router.get("/{resume_id}/preview")
def preview_resume(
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
        stored_path = Path(resume[1])

        # Resolve relative paths from the backend root
        backend_dir = Path(__file__).resolve().parents[2]

        if not stored_path.is_absolute():
            stored_path = backend_dir / stored_path

        file_path = stored_path.resolve()

        upload_dir = (
            backend_dir / "uploads" / "resumes"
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

        media_type, _ = mimetypes.guess_type(
            original_filename
        )

        if not media_type:
            media_type = "application/octet-stream"

        return FileResponse(
            path=str(file_path),
            media_type=media_type,
            content_disposition_type="inline"
        )

    finally:
        conn.close()
