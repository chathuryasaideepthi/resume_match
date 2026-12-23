import sys
import uuid
from pathlib import Path

# Add backend root to Python path
BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE_DIR))

from app.services.bulk_resume_service import extract_resumes_from_zip
from app.services.bulk_job_service import create_bulk_import_job

# Original ZIP file
ZIP_PATH = Path(r"C:\Users\nalam\Downloads\Zip Cvs 1.zip")

# Permanent extraction directory
EXTRACT_DIR = (
    BASE_DIR
    / "uploads"
    / "bulk_imports"
    / str(uuid.uuid4())
)

def main():
    print("Starting bulk job registration...")

    if not ZIP_PATH.is_file():
        raise FileNotFoundError(f"ZIP file not found: {ZIP_PATH}")

    # 1. Extract resumes
    print("\nExtracting resumes...")

    resumes = extract_resumes_from_zip(
        str(ZIP_PATH),
        str(EXTRACT_DIR)
    )

    print("Total resumes found:", len(resumes))

    # 2. Create bulk job
    print("\nCreating bulk import job...")
    result = create_bulk_import_job(
        zip_filename=ZIP_PATH.name,
        zip_path=str(ZIP_PATH.resolve()),
        extract_dir=str(EXTRACT_DIR.resolve()),
        resume_files=resumes
    )
    print("\n========== BULK JOB CREATED ==========")
    print("Job ID:", result["job_id"])
    print("Total files:", result["total_files"])
    print("Status:", result["status"])
    print("Extraction directory:", EXTRACT_DIR)


if __name__ == "__main__":
    main()
