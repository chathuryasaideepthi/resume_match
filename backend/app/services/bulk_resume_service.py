import os
import uuid
import shutil
import zipfile
from pathlib import Path, PurePosixPath
from fastapi import HTTPException
from pgvector.psycopg import register_vector
from app.database.connection import get_connection
from app.services.auth_service import hash_password

# ZIP CONFIGURATION
ALLOWED_EXTENSIONS = {".pdf", ".docx"}

MAX_ZIP_SIZE = 500 * 1024 * 1024       # 500 MB
MAX_EXTRACTED_SIZE = 2 * 1024 * 1024 * 1024  # 2 GB
MAX_RESUMES = 2500

# STEP 1: EXTRACT RESUMES FROM ZIP
def extract_resumes_from_zip(zip_path: str, extract_dir: str):
    """
    Safely extract PDF and DOCX resumes from a ZIP file.
    Searches through all nested folders.
    """

    zip_path = Path(zip_path)
    extract_dir = Path(extract_dir).resolve()
    extract_dir.mkdir(parents=True, exist_ok=True)
    if zip_path.stat().st_size > MAX_ZIP_SIZE:
        raise HTTPException(
            status_code=413,
            detail="ZIP file must not exceed 100 MB"
        )
    resume_files = []
    total_extracted_size = 0
    try:
        with zipfile.ZipFile(zip_path, "r") as archive:
            for item in archive.infolist():
                if item.is_dir():
                    continue
                relative_path = PurePosixPath(item.filename)
                if (
                    relative_path.is_absolute()
                    or ".." in relative_path.parts
                    or "\\" in item.filename
                    or ((item.external_attr >> 16) & 0o170000) == 0o120000
                ):
                    continue
                extension = Path(relative_path.name).suffix.lower()
                if extension not in ALLOWED_EXTENSIONS:
                    continue
                total_extracted_size += item.file_size
                if total_extracted_size > MAX_EXTRACTED_SIZE:
                    raise HTTPException(
                        status_code=413,
                        detail="Extracted ZIP content exceeds 500 MB"
                    )
                if len(resume_files) >= MAX_RESUMES:
                    raise HTTPException(
                        status_code=413,
                        detail="ZIP contains too many resume files"
                    )
                destination = (
                    extract_dir / Path(*relative_path.parts)
                ).resolve()
                if not destination.is_relative_to(extract_dir):
                    continue
                destination.parent.mkdir(
                    parents=True,
                    exist_ok=True
                )
                with archive.open(item, "r") as source:
                    with destination.open("wb") as target:
                        while chunk := source.read(1024 * 1024):
                            target.write(chunk)
                resume_files.append({
                    "filename": relative_path.name,
                    "relative_path": str(Path(*relative_path.parts)),
                    "file_path": str(destination),
                    "folder": str(Path(*relative_path.parts).parent)
                })
    except zipfile.BadZipFile as error:
        raise HTTPException(
            status_code=400,
            detail="Invalid or corrupted ZIP file"
        ) from error
    return resume_files

# STEP 2: PROCESS ONE RESUME
def process_bulk_resume(resume_file: dict):
    """
    Process one extracted resume.
    Uses OCR fallback for scanned PDFs.
    Does not insert into the database.
    """
    from app.services.resume_parser import extract_resume_text
    from app.services.bulk_ocr_service import extract_bulk_pdf_text, extract_bulk_docx_text
    from app.services.skill_extractor import extract_bulk_resume_information
    from app.services.profile_extractor import extract_email, extract_phone
    from app.services.embedding_service import generate_summary_embedding

    file_path = resume_file["file_path"]
    filename = resume_file["filename"]
    # 1. Extract resume text
    # Extract resume text based on file type
    extension = Path(file_path).suffix.lower()
    if extension == ".pdf":
        resume_text = extract_bulk_pdf_text(file_path)
    elif extension == ".docx":
        resume_text = extract_bulk_docx_text(file_path)
    else:
        raise ValueError("Unsupported resume format")

    # Remove NULL bytes because PostgreSQL TEXT cannot store them.
    resume_text = resume_text.replace("\x00", "")

    if not resume_text or not resume_text.strip():
        raise ValueError("No readable text found in resume")

    # 2. Extract candidate information using Gemini
    extracted_info = extract_bulk_resume_information(resume_text)

    # 3. Extract email and phone
    email = extract_email(resume_text)
    phone = extract_phone(resume_text)

    # 4. Get candidate name
    candidate_name = extracted_info.get("name")

    if not candidate_name:
        candidate_name = (
            Path(filename).stem
            .replace("_", " ")
            .replace("-", " ")
            .strip()
        )
    if not candidate_name:
        candidate_name = "Unknown Candidate"

    # 5. Generate summary embedding
    summary = extracted_info["summary"]
    summary_embedding = generate_summary_embedding(summary)
    embedding_dimensions = (
        len(summary_embedding)
        if summary_embedding is not None
        else None
    )
    return {
        "filename": filename,
        "source_file_path": file_path,
        "relative_path": resume_file.get("relative_path"),
        "folder": resume_file.get("folder"),
        "name": candidate_name,
        "email": email,
        "phone": phone,
        "skills": extracted_info["skills"],
        "summary": summary,
        "education": extracted_info.get("education"),
        "experience_years": extracted_info.get("experience_years"),
        "location": extracted_info.get("location"),
        "extracted_text": resume_text,
        "summary_embedding": summary_embedding,
        "embedding_dimensions": embedding_dimensions
    }

# STEP 3: INSERT CANDIDATE INTO DATABASE
def insert_bulk_candidate(processed_resume: dict):
    """
    Insert one imported candidate into:
    1. users
    2. candidate_profiles
    3. resumes
    4. candidate_skills

    Each candidate uses an individual transaction.
    """
    conn = get_connection()
    copied_file = None
    try:
        register_vector(conn)
        with conn.cursor() as cur:

            # 1. Generate email if missing
            email = processed_resume.get("email")
            if not email:
                filename_stem = Path(
                    processed_resume["filename"]
                ).stem
                safe_name = "".join(
                    char.lower() if char.isalnum() else "_"
                    for char in filename_stem
                ).strip("_")
                safe_name = safe_name or "candidate"
                email = f"{safe_name}@gmail.com"
            email = email.lower().strip()
            if not email:
                raise ValueError("Candidate email is invalid")

            # 2. Check duplicate email
            cur.execute(
                """
                SELECT id
                FROM users
                WHERE LOWER(email) = LOWER(%s);
                """,
                (email,)
            )
            if cur.fetchone():
                raise ValueError(
                    f"Duplicate candidate email: {email}"
                )

            # 3. Get temporary password
            temp_password = "123456"

            # 4. Create candidate account
            cur.execute(
                """
                INSERT INTO users
                (
                    name,
                    email,
                    password_hash,
                    role,
                    is_test_data,
                    must_change_password
                )
                VALUES (%s, %s, %s, 'candidate', FALSE, TRUE)
                RETURNING id;
                """,
                (
                    processed_resume["name"],
                    email,
                    hash_password(temp_password)
                )
            )
            candidate_id = cur.fetchone()[0]

            # 5. Insert candidate profile
            cur.execute(
                """
                INSERT INTO candidate_profiles
                (
                    user_id,
                    phone,
                    location,
                    education,
                    experience_years
                )
                VALUES (%s, %s, %s, %s, %s);
                """,
                (
                    candidate_id,
                    processed_resume.get("phone"),
                    processed_resume.get("location"),
                    processed_resume.get("education"),
                    processed_resume.get("experience_years")
                )
            )

            # 6. Copy resume file
            extension = Path(
                processed_resume["filename"]
            ).suffix.lower()

            if extension not in ALLOWED_EXTENSIONS:
                raise ValueError("Unsupported resume format")

            source_file = Path(
                processed_resume["source_file_path"]
            )
            if not source_file.is_file():
                raise FileNotFoundError(
                    "Original extracted resume file not found"
                )

            stored_filename = f"{uuid.uuid4()}{extension}"
            upload_dir = Path("uploads/resumes")
            upload_dir.mkdir(
                parents=True,
                exist_ok=True
            )
            destination = upload_dir / stored_filename
            shutil.copy2(
                source_file,
                destination
            )
            copied_file = destination
            relative_file_path = destination.as_posix()

            # 7. Insert resume
            cur.execute(
                """
                INSERT INTO resumes
                (
                    candidate_id,
                    original_filename,
                    stored_filename,
                    file_path,
                    file_type,
                    status,
                    extracted_text,
                    parsed_at,
                    summary,
                    summary_embedding
                )
                VALUES (
                    %s, %s, %s, %s, %s,
                    'processed',
                    %s,
                    CURRENT_TIMESTAMP,
                    %s,
                    %s
                )
                RETURNING id;
                """,
                (
                    candidate_id,
                    processed_resume["filename"],
                    stored_filename,
                    relative_file_path,
                    extension.lstrip("."),
                    processed_resume["extracted_text"],
                    processed_resume["summary"],
                    processed_resume["summary_embedding"]
                )
            )
            resume_id = cur.fetchone()[0]

            # 8. Insert candidate skills
            for skill in processed_resume["skills"]:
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
                        candidate_id,
                        resume_id,
                        skill
                    )
                )
        # 9. Commit transaction
        conn.commit()
        return {
            "candidate_id": candidate_id,
            "resume_id": resume_id,
            "email": email,
            "status": "success"
        }
    except Exception:
        conn.rollback()
        # Remove copied file if database insertion fails.
        if copied_file and copied_file.exists():
            copied_file.unlink()
        raise
    finally:
        conn.close()
