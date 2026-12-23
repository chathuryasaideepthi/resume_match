
from app.database.connection import get_connection
from pathlib import Path


def create_bulk_import_job(
    zip_filename: str,
    zip_path: str,
    extract_dir: str,
    resume_files: list
):
    """
    Create a bulk import job and register extracted resumes.
    """

    conn = get_connection()

    try:
        with conn.cursor() as cur:

            cur.execute(
                """
                INSERT INTO bulk_import_jobs (
                    zip_filename,
                    zip_path,
                    extract_dir,
                    total_files,
                    status
                )
                VALUES (%s, %s, %s, %s, 'pending')
                RETURNING id;
                """,
                (
                    zip_filename,
                    zip_path,
                    extract_dir,
                    len(resume_files)
                )
            )

            job_id = cur.fetchone()[0]

            for resume in resume_files:
                cur.execute(
                    """
                    INSERT INTO bulk_import_items (
                        job_id,
                        filename,
                        relative_path,
                        status
                    )
                    VALUES (%s, %s, %s, 'pending');
                    """,
                    (
                        job_id,
                        resume["filename"],
                        resume["relative_path"]
                    )
                )

        conn.commit()

        return {
            "job_id": job_id,
            "total_files": len(resume_files),
            "status": "pending"
        }

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


def claim_next_bulk_item(job_id: int):
    """
    Atomically claim one pending resume for processing.
    """

    conn = get_connection()

    try:
        with conn.cursor() as cur:

            cur.execute(
                """
                UPDATE bulk_import_items
                SET
                    status = 'processing',
                    retry_count = retry_count + 1
                WHERE id = (
                    SELECT id
                    FROM bulk_import_items
                    WHERE job_id = %s
                      AND status = 'pending'
                    ORDER BY id
                    FOR UPDATE SKIP LOCKED
                    LIMIT 1
                )
                RETURNING id, filename, relative_path;
                """,
                (job_id,)
            )

            item = cur.fetchone()

            conn.commit()

            if not item:
                return None

            return {
                "item_id": item[0],
                "filename": item[1],
                "relative_path": item[2]
            }

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


def get_bulk_item_file(job_id: int, item_id: int):
    """
    Retrieve the permanent file path for a tracked resume.
    """

    conn = get_connection()

    try:
        with conn.cursor() as cur:

            cur.execute(
                """
                SELECT
                    item.filename,
                    item.relative_path,
                    job.extract_dir
                FROM bulk_import_items item
                JOIN bulk_import_jobs job
                    ON job.id = item.job_id
                WHERE item.job_id = %s
                  AND item.id = %s;
                """,
                (job_id, item_id)
            )

            row = cur.fetchone()

            if not row:
                return None

            filename, relative_path, extract_dir = row

            file_path = (
                Path(extract_dir) / relative_path
            ).resolve()

            base_dir = Path(extract_dir).resolve()

            if not file_path.is_relative_to(base_dir):
                raise ValueError("Invalid resume file path")

            if not file_path.is_file():
                raise FileNotFoundError(
                    f"Resume file not found: {filename}"
                )

            return {
                "filename": filename,
                "relative_path": relative_path,
                "file_path": str(file_path)
            }

    finally:
        conn.close()


def update_bulk_item_status(
    job_id: int,
    item_id: int,
    status: str,
    candidate_id=None,
    resume_id=None,
    error_message=None
):
    """
    Update an individual resume's processing result
    and refresh the overall job counters.
    """

    allowed_statuses = {
        "success",
        "duplicate",
        "failed"
    }

    if status not in allowed_statuses:
        raise ValueError("Invalid bulk item status")

    conn = get_connection()

    try:
        with conn.cursor() as cur:

            cur.execute(
                """
                UPDATE bulk_import_items
                SET
                    status = %s,
                    candidate_id = %s,
                    resume_id = %s,
                    error_message = %s,
                    processed_at = CURRENT_TIMESTAMP
                WHERE id = %s
                  AND job_id = %s;
                """,
                (
                    status,
                    candidate_id,
                    resume_id,
                    error_message,
                    item_id,
                    job_id
                )
            )

            if cur.rowcount == 0:
                raise ValueError("Bulk import item not found")

            cur.execute(
                """
                SELECT
                    COUNT(*) FILTER (
                        WHERE status IN ('success', 'failed', 'duplicate')
                    ),
                    COUNT(*) FILTER (WHERE status = 'success'),
                    COUNT(*) FILTER (WHERE status = 'failed'),
                    COUNT(*) FILTER (WHERE status = 'duplicate'),
                    COUNT(*) FILTER (
                        WHERE status IN ('pending', 'processing')
                    )
                FROM bulk_import_items
                WHERE job_id = %s;
                """,
                (job_id,)
            )

            counts = cur.fetchone()

            processed, successful, failed, duplicates, remaining = counts

            job_status = (
                "completed" if remaining == 0 else "processing"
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
                        WHEN %s = 0 THEN CURRENT_TIMESTAMP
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


def recover_stuck_bulk_items(job_id: int):
    """
    Reset items left in processing after a worker crash.
    Call only after confirming that no worker is running for this job.
    """

    conn = get_connection()

    try:
        with conn.cursor() as cur:

            # 1. Reset interrupted items.
            cur.execute(
                """
                UPDATE bulk_import_items
                SET
                    status = 'pending',
                    error_message = 'Recovered after worker interruption'
                WHERE job_id = %s
                  AND status = 'processing'
                RETURNING id;
                """,
                (job_id,)
            )

            recovered_items = cur.fetchall()
            recovered_count = len(recovered_items)

            # 2. Update counters and job status only if items were recovered.
            if recovered_count > 0:

                cur.execute(
                    """
                    SELECT
                        COUNT(*) FILTER (
                            WHERE status IN ('success', 'failed', 'duplicate')
                        ),
                        COUNT(*) FILTER (WHERE status = 'success'),
                        COUNT(*) FILTER (WHERE status = 'failed'),
                        COUNT(*) FILTER (WHERE status = 'duplicate')
                    FROM bulk_import_items
                    WHERE job_id = %s;
                    """,
                    (job_id,)
                )

                counts = cur.fetchone()

                cur.execute(
                    """
                    UPDATE bulk_import_jobs
                    SET
                        processed_files = %s,
                        successful_files = %s,
                        failed_files = %s,
                        duplicate_files = %s,
                        status = 'pending',
                        completed_at = NULL
                    WHERE id = %s;
                    """,
                    (*counts, job_id)
                )

        conn.commit()

        return {
            "job_id": job_id,
            "recovered_items": recovered_count,
            "status": "recovery_completed"
        }

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()
