from pathlib import Path
from app.database.connection import get_connection
from app.services.bulk_resume_service import (
    process_bulk_resume,
    insert_bulk_candidate
)
from app.services.bulk_job_service import (
    claim_next_bulk_item,
    get_bulk_item_file,
    update_bulk_item_status
)

def process_bulk_job(job_id: int, max_items: int = None):
    """
    Process pending resumes in a bulk import job.

    max_items:
        None = Process all pending resumes.
        1    = Process only one resume.
        5    = Process only five resumes.
    """

    if max_items is not None and max_items <= 0:
        raise ValueError("max_items must be greater than zero")
    
    # 1. MARK JOB AS PROCESSING
    conn = get_connection()

    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE bulk_import_jobs
                SET
                    status = 'processing',
                    started_at = COALESCE(
                        started_at,
                        CURRENT_TIMESTAMP
                    ),
                    completed_at = NULL
                WHERE id = %s;
                """,
                (job_id,)
            )
            if cur.rowcount == 0:
                raise ValueError("Bulk job not found")

        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
    print(f"Starting bulk job: {job_id}")

    processed_count = 0

    # 2. PROCESS PENDING RESUMES
    while True:

        # Stop when the test limit is reached.
        if (
            max_items is not None
            and processed_count >= max_items
        ):
            print("\nProcessing limit reached.")
            break

        # Claim next pending resume.
        item = claim_next_bulk_item(job_id)

        if item is None:
            print("\nNo pending resumes remaining.")
            break

        # Count every claimed resume, including failures
        # and duplicates.
        processed_count += 1

        item_id = item["item_id"]

        print(
            f"\nProcessing {processed_count}: "
            f"{item['filename']}"
        )

        try:

            # 3. GET RESUME FILE
            file_info = get_bulk_item_file(
                job_id,
                item_id
            )

            if not file_info:
                raise FileNotFoundError(
                    "Resume file information not found"
                )

            relative_path = file_info["relative_path"]

            resume_file = {
                "filename": file_info["filename"],
                "relative_path": relative_path,
                "file_path": file_info["file_path"],
                "folder": str(Path(relative_path).parent)
            }

            # 4. PROCESS RESUME
            processed_resume = process_bulk_resume(
                resume_file
            )

            # 5. INSERT CANDIDATE
            try:
                result = insert_bulk_candidate(
                    processed_resume
                )

            except ValueError as error:

                # Handle duplicate candidate email.
                if str(error).startswith(
                    "Duplicate candidate email:"
                ):

                    update_bulk_item_status(
                        job_id=job_id,
                        item_id=item_id,
                        status="duplicate",
                        error_message=str(error)
                    )

                    print(
                        f"Duplicate: {item['filename']}"
                    )

                    continue

                raise

            # 6. MARK SUCCESS
            update_bulk_item_status(
                job_id=job_id,
                item_id=item_id,
                status="success",
                candidate_id=result["candidate_id"],
                resume_id=result["resume_id"]
            )

            print(
                f"Success: {item['filename']} | "
                f"Candidate ID: {result['candidate_id']}"
            )

        except Exception as error:

            # 7. MARK FAILURE
            update_bulk_item_status(
                job_id=job_id,
                item_id=item_id,
                status="failed",
                error_message=str(error)[:2000]
            )

            print(
                f"Failed: {item['filename']} | {error}"
            )

    # 8. REFRESH JOB PROGRESS
    conn = get_connection()

    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    COUNT(*) FILTER (
                        WHERE status IN (
                            'success', 'failed', 'duplicate'
                        )
                    ),
                    COUNT(*) FILTER (
                        WHERE status = 'success'
                    ),
                    COUNT(*) FILTER (
                        WHERE status = 'failed'
                    ),
                    COUNT(*) FILTER (
                        WHERE status = 'duplicate'
                    ),
                    COUNT(*) FILTER (
                        WHERE status IN (
                            'pending', 'processing'
                        )
                    )
                FROM bulk_import_items
                WHERE job_id = %s;
                """,
                (job_id,)
            )
            counts = cur.fetchone()
            (
                processed,
                successful,
                failed,
                duplicates,
                remaining
            ) = counts
            job_status = (
                "completed"
                if remaining == 0
                else "processing"
            )
            cur.execute(
                """
                UPDATE bulk_import_jobs
                SET
                    processed_files = %s,
                    successful_files = %s,
                    failed_files = %s,
                    duplicate_files = %s,
                    status = %s,
                    completed_at = CASE
                        WHEN %s = 0
                        THEN CURRENT_TIMESTAMP
                        ELSE NULL
                    END
                WHERE id = %s;
                """,
                (
                    processed,
                    successful,
                    failed,
                    duplicates,
                    job_status,
                    remaining,
                    job_id
                )
            )
        conn.commit()
    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()

    # 9. RETURN FINAL RESULT
    result = {
        "job_id": job_id,
        "processed": processed,
        "successful": successful,
        "failed": failed,
        "duplicates": duplicates,
        "remaining": remaining,
        "status": job_status
    }
    print("\n========== BULK JOB PROGRESS ==========")
    print(result)
    return result
