from app.database.connection import get_connection
from app.services.resume_chunker import create_chunks
from app.services.embedding_service import generate_embeddings_for_chunks
from app.services.chunk_storage import store_resume_chunks

conn = get_connection()

try:
    with conn.cursor() as cur:
        cur.execute("""
            SELECT id, extracted_text
            FROM resumes
            ORDER BY id DESC
            LIMIT 1;
        """)

        result = cur.fetchone()

        if not result:
            raise ValueError("No resume found")

        resume_id = result[0]
        resume_text = result[1]

finally:
    conn.close()


chunks = create_chunks(resume_text)

chunks = generate_embeddings_for_chunks(chunks)

store_resume_chunks(resume_id, chunks)

print("Chunks and embeddings stored successfully!")