
from pathlib import Path
from app.database.connection import get_connection

# ==========================================
# CONFIGURATION
# ==========================================

SOURCE_FOLDER = Path(
    r"D:\ispatial_techno\task2_resumeMatch\backend\uploads\bulk_imports\a479e638-f903-4196-90f4-cd65a0703323"
)

DESTINATION_FOLDER = Path(
    r"D:\ispatial_techno\task2_resumeMatch\backend\uploads\resumes"
)

JOB_ID = 1

# Keep True for the first run.
DRY_RUN = False


def main():
    if not SOURCE_FOLDER.is_dir():
        raise FileNotFoundError(f"Source folder missing: {SOURCE_FOLDER}")

    # Read existing mappings from PostgreSQL.
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    bi.id,
                    bi.relative_path,
                    r.stored_filename,
                    r.file_path
                FROM bulk_import_items bi
                JOIN resumes r ON r.id = bi.resume_id
                WHERE bi.job_id = %s
                  AND bi.resume_id IS NOT NULL
                ORDER BY bi.id
                """,
                (JOB_ID,)
            )
            records = cur.fetchall()

    print("Database mappings:", len(records))
    print("Dry-run mode:", DRY_RUN)

    matched = 0
    missing = []
    already_exists = 0

    for item_id, relative_path, stored_filename, file_path in records:
        # Database relative paths use Windows separators.
        relative_path = relative_path.replace("\\", "/")
        source_file = SOURCE_FOLDER.joinpath(*relative_path.split("/"))

        destination_file = DESTINATION_FOLDER / stored_filename

        if not source_file.is_file():
            missing.append((item_id, str(source_file)))
            continue

        if destination_file.exists():
            already_exists += 1
            continue

        matched += 1
        from shutil import copy2

        DESTINATION_FOLDER.mkdir(parents=True, exist_ok=True)

        copy2(source_file, destination_file)

        print(f"COPIED | {stored_filename}")

        print(
            f"MATCH | Item {item_id} | "
            f"{stored_filename}"
        )

    print("\n========== RECOVERY CHECK ==========")
    print("Total database mappings:", len(records))
    print("Files ready to restore:", matched)
    print("Already existing:", already_exists)
    print("Missing source files:", len(missing))

    for item_id, path in missing[:20]:
        print(f"MISSING | Item {item_id} | {path}")

    print("====================================")

    if DRY_RUN:
        print("\nDRY RUN ONLY. No files were copied.")


if __name__ == "__main__":
    main()
