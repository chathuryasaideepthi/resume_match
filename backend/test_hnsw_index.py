
from app.database.connection import get_connection
from app.services.embedding_service import generate_embedding
from pgvector.psycopg import register_vector

query = "Python React web developer"
embedding = generate_embedding(query)

conn = get_connection()

try:
    register_vector(conn)

    with conn.cursor() as cur:
        # Diagnostic only: encourage PostgreSQL to use indexes
        cur.execute("SET LOCAL enable_seqscan = OFF")

        cur.execute("""
            EXPLAIN (ANALYZE, BUFFERS)
            SELECT
                id,
                candidate_id,
                summary_embedding <=> %s AS distance
            FROM resumes
            WHERE summary_embedding IS NOT NULL
            ORDER BY summary_embedding <=> %s
            LIMIT 10;
        """, (embedding, embedding))

        for row in cur.fetchall():
            print(row[0])

finally:
    conn.close()
