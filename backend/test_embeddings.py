from app.database.connection import get_connection
from app.services.resume_chunker import create_chunks
from app.services.embedding_service import generate_embeddings_for_chunks

conn = get_connection()

try:
    with conn.cursor() as cur:
        cur.execute("""
            SELECT extracted_text
            FROM resumes
            ORDER BY id DESC
            LIMIT 1;
        """)

        result = cur.fetchone()

        if not result or not result[0]:
            raise ValueError("No resume text found")

        resume_text = result[0]

finally:
    conn.close()


chunks = create_chunks(resume_text)

chunks = generate_embeddings_for_chunks(chunks)

print("Total chunks:", len(chunks))

for chunk in chunks:
    print("\n------------------------")
    print("Section:", chunk["section_name"])
    print("Embedding dimensions:", len(chunk["embedding"]))
    print("First 5 values:", chunk["embedding"][:5])