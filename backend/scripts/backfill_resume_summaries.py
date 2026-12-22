
import sys
import time
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from pgvector.psycopg import register_vector

from app.database.connection import get_connection
from app.services.skill_extractor import extract_resume_information
from app.services.embedding_service import generate_summary_embedding


def get_pending_resumes():
    conn = get_connection()

    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT id, extracted_text
                FROM resumes
                WHERE extracted_text IS NOT NULL
                  AND TRIM(extracted_text) <> ''
                  AND (
                      summary IS NULL
                      OR TRIM(summary) = ''
                      OR summary_embedding IS NULL
                  )
                ORDER BY id;
            """)
            return cur.fetchall()
    finally:
        conn.close()


def generate_information_with_retry(resume_text, resume_id):
    max_attempts = 4

    for attempt in range(1, max_attempts + 1):
        try:
            return extract_resume_information(resume_text)

        except Exception as error:
            error_message = str(error)

            is_temporary_error = (
                "503" in error_message
                or "429" in error_message
                or "UNAVAILABLE" in error_message
                or "RESOURCE_EXHAUSTED" in error_message
            )

            if not is_temporary_error or attempt == max_attempts:
                raise

            wait_time = 30 * attempt

            print(
                f"Resume {resume_id}: Temporary Gemini error. "
                f"Retry {attempt}/{max_attempts - 1} "
                f"after {wait_time} seconds."
            )

            time.sleep(wait_time)


def backfill_resume_summaries():
    resumes = get_pending_resumes()

    total = len(resumes)
    successful = 0
    failed = 0

    print(f"Found {total} resumes to process.")

    for index, (resume_id, extracted_text) in enumerate(resumes, start=1):
        print(f"\n[{index}/{total}] Processing resume ID: {resume_id}")

        conn = None

        try:
            # Keep requests below the Gemini free-tier limit.
            time.sleep(5)

            information = generate_information_with_retry(
                extracted_text,
                resume_id
            )

            summary = information["summary"]
            embedding = generate_summary_embedding(summary)

            if len(embedding) != 384:
                raise ValueError("Embedding must contain 384 dimensions")

            conn = get_connection()
            register_vector(conn)

            with conn.cursor() as cur:
                cur.execute("""
                    UPDATE resumes
                    SET summary = %s,
                        summary_embedding = %s
                    WHERE id = %s
                      AND (
                          summary IS NULL
                          OR TRIM(summary) = ''
                          OR summary_embedding IS NULL
                      );
                """, (summary, embedding, resume_id))

                updated = cur.rowcount

            conn.commit()

            if updated:
                successful += 1
                print(f"Resume {resume_id}: Successfully updated.")
            else:
                print(f"Resume {resume_id}: Already updated; skipped.")

        except Exception as error:
            failed += 1

            if conn:
                conn.rollback()

            print(f"Resume {resume_id}: Failed - {error}")

        finally:
            if conn:
                conn.close()

    print("\n========== MIGRATION SUMMARY ==========")
    print(f"Total found: {total}")
    print(f"Successfully updated: {successful}")
    print(f"Failed: {failed}")
    print("=======================================")


if __name__ == "__main__":
    backfill_resume_summaries()
