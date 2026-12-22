
import uuid
from pathlib import Path

from fastapi import UploadFile, HTTPException
from pgvector.psycopg import register_vector

from app.database.connection import get_connection
from app.services.resume_parser import extract_resume_text
from app.services.skill_extractor import extract_resume_information
from app.services.profile_extractor import extract_email, extract_phone
from app.services.embedding_service import generate_summary_embedding


UPLOAD_DIR = Path(__file__).resolve().parents[2] / "uploads" / "resumes"

ALLOWED_EXTENSIONS = {".pdf", ".docx"}
MAX_FILE_SIZE = 5 * 1024 * 1024  # 5 MB


async def upload_resume(file: UploadFile, current_user: dict):

    original_filename = Path(file.filename or "").name
    extension = Path(original_filename).suffix.lower()

    # Validate file extension
    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Only PDF and DOCX files are allowed"
        )

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

    # Generate unique filename
    stored_filename = f"{uuid.uuid4()}{extension}"
    file_path = UPLOAD_DIR / stored_filename

    file_size = 0

    try:

        # Save uploaded resume
        with file_path.open("wb") as buffer:

            while chunk := await file.read(1024 * 1024):

                file_size += len(chunk)

                if file_size > MAX_FILE_SIZE:
                    raise HTTPException(
                        status_code=413,
                        detail="File size must not exceed 5 MB"
                    )

                buffer.write(chunk)

        relative_path = f"uploads/resumes/{stored_filename}"

        # Extract resume text
        extracted_text = extract_resume_text(str(file_path))

        if not extracted_text or not extracted_text.strip():
            raise HTTPException(
                status_code=422,
                detail="No readable text found in the resume"
            )

        # Extract skills and summary using one Gemini request
        resume_information = extract_resume_information(extracted_text)

        detected_skills = resume_information["skills"]
        summary = resume_information["summary"]

        # Extract profile details
        email = extract_email(extracted_text)
        phone = extract_phone(extracted_text)

        # Generate one embedding for the summary
        summary_embedding = generate_summary_embedding(summary)

        # Connect to PostgreSQL
        conn = get_connection()

        try:

            # Register pgvector adapter
            register_vector(conn)

            with conn.cursor() as cur:

                # Insert resume details, summary and embedding
                cur.execute(
                    """
                    INSERT INTO resumes
                    (
                        candidate_id,
                        original_filename,
                        stored_filename,
                        file_path,
                        file_type,
                        extracted_text,
                        summary,
                        summary_embedding,
                        parsed_at
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, CURRENT_TIMESTAMP)
                    RETURNING id, original_filename, file_type, uploaded_at;
                    """,
                    (
                        current_user["user_id"],
                        original_filename,
                        stored_filename,
                        relative_path,
                        extension[1:],
                        extracted_text,
                        summary,
                        summary_embedding
                    )
                )

                resume = cur.fetchone()
                resume_id = resume[0]

                # Update candidate profile
                if email or phone:

                    cur.execute(
                        """
                        INSERT INTO candidate_profiles
                        (user_id, phone)
                        VALUES (%s, %s)

                        ON CONFLICT (user_id)
                        DO UPDATE SET
                            phone = COALESCE(
                                EXCLUDED.phone,
                                candidate_profiles.phone
                            ),
                            updated_at = CURRENT_TIMESTAMP;
                        """,
                        (
                            current_user["user_id"],
                            phone
                        )
                    )

                # Remove previous resume-extracted skills
                # Manual skills remain untouched
                cur.execute(
                    """
                    DELETE FROM candidate_skills
                    WHERE candidate_id = %s
                    AND source = 'resume';
                    """,
                    (current_user["user_id"],)
                )

                # Insert newly detected skills
                for skill in detected_skills:

                    cur.execute(
                        """
                        INSERT INTO candidate_skills
                        (
                            candidate_id,
                            resume_id,
                            skill_name,
                            source
                        )
                        VALUES (%s, %s, %s, 'resume')
                        ON CONFLICT DO NOTHING;
                        """,
                        (
                            current_user["user_id"],
                            resume_id,
                            skill
                        )
                    )

            # Commit database changes
            conn.commit()

        except Exception:

            conn.rollback()
            raise

        finally:
            conn.close()

        # Return upload response
        return {
            "message": "Resume uploaded and processed successfully",

            "resume": {
                "id": resume[0],
                "original_filename": resume[1],
                "file_type": resume[2],
                "uploaded_at": resume[3]
            },

            "detected_skills": detected_skills,

            "profile_details": {
                "extracted_email": email,
                "extracted_phone": phone
            },

            "summary_details": {
                "summary": summary,
                "embedding_dimensions": len(summary_embedding)
            }
        }

    except Exception:

        # Delete uploaded file if processing or database operation fails
        if file_path.exists():
            file_path.unlink()

        raise

    finally:
        await file.close()
