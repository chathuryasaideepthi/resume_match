from pgvector.psycopg import register_vector
from app.database.connection import get_connection

def store_resume_chunks(resume_id, chunks):
    conn = get_connection()
    try:
        register_vector(conn)
        with conn.cursor() as cur:
            for chunk in chunks:
                cur.execute(
                    """
                    INSERT INTO resume_chunks
                    (
                        resume_id,
                        chunk_index,
                        section_name,
                        chunk_text,
                        embedding
                    )
                    VALUES (%s, %s, %s, %s, %s)
                    ON CONFLICT (resume_id, chunk_index)
                    DO NOTHING;
                    """,
                    (
                        resume_id,
                        chunk["chunk_index"],
                        chunk["section_name"],
                        chunk["chunk_text"],
                        chunk["embedding"]
                    )
                )

        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()