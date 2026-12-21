from app.database.connection import get_connection
from app.services.resume_chunker import create_chunks


conn = get_connection()

try:
    with conn.cursor() as cur:

        cur.execute(
            """
            SELECT extracted_text
            FROM resumes
            ORDER BY id DESC
            LIMIT 1;
            """
        )

        result = cur.fetchone()

        if not result or not result[0]:
            raise ValueError("No extracted resume text found")

        resume_text = result[0]

finally:
    conn.close()


chunks = create_chunks(resume_text)

print("Total chunks:", len(chunks))

for chunk in chunks:

    print("\n--------------------------")
    print("Chunk ID:", chunk["chunk_index"])
    print("Section:", chunk["section_name"])
    print("Content:", chunk["chunk_text"])