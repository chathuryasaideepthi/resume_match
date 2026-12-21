from app.services.embedding_service import generate_embedding
from app.database.connection import get_connection
from pgvector.psycopg import register_vector

MIN_SIMILARITY_SCORE = 35.0


def search_resumes(
    query: str,
    skills: list = None,
    min_experience: float = None,
    location: str = None
):
    query_embedding = generate_embedding(query)

    skills = [
        skill.strip().lower()
        for skill in (skills or [])
        if skill.strip()
    ]

    location = location.strip() if location else None

    conn = get_connection()

    try:
        register_vector(conn)

        with conn.cursor() as cur:
            cur.execute(
                """
                WITH ranked_chunks AS (
                    SELECT
                        rc.id,
                        rc.resume_id,
                        rc.section_name,
                        rc.chunk_text,
                        r.candidate_id,
                        u.name AS candidate_name,
                        u.email AS candidate_email,
                        cp.experience_years,
                        cp.location,

                        rc.embedding <=> %s AS distance,

                        ROW_NUMBER() OVER (
                            PARTITION BY r.candidate_id
                            ORDER BY rc.embedding <=> %s
                        ) AS candidate_rank

                    FROM resume_chunks rc
                    JOIN resumes r ON rc.resume_id = r.id
                    JOIN users u ON r.candidate_id = u.id
                    LEFT JOIN candidate_profiles cp
                        ON cp.user_id = r.candidate_id
                ),

                filtered_candidates AS (
                    SELECT candidate_id
                    FROM candidate_skills
                    WHERE LOWER(skill_name) = ANY(%s)
                    GROUP BY candidate_id
                    HAVING COUNT(DISTINCT LOWER(skill_name)) = %s
                )

                SELECT
                    rc.id,
                    rc.resume_id,
                    rc.section_name,
                    rc.chunk_text,
                    rc.candidate_id,
                    rc.candidate_name,
                    rc.candidate_email,
                    rc.experience_years,
                    rc.location,
                    rc.distance

                FROM ranked_chunks rc

                WHERE rc.candidate_rank = 1

                AND rc.distance <= %s

                AND (
                    %s = FALSE
                    OR rc.candidate_id IN (
                        SELECT candidate_id
                        FROM filtered_candidates
                    )
                )

                AND (
                    COALESCE(%s::NUMERIC, 0) = 0
                    OR rc.experience_years >=
                       COALESCE(%s::NUMERIC, 0)
                )

                AND (
                    %s::TEXT IS NULL
                    OR LOWER(rc.location) LIKE LOWER(%s::TEXT)
                )

                ORDER BY rc.distance
                LIMIT 10;
                """,
                (
                    query_embedding,
                    query_embedding,
                    skills,
                    len(skills),
                    1 - (MIN_SIMILARITY_SCORE / 100),
                    bool(skills),
                    min_experience,
                    min_experience,
                    f"%{location}%" if location else None,
                    f"%{location}%" if location else None
                )
            )

            results = cur.fetchall()
            search_results = []

            for row in results:
                distance = float(row[9])

                search_results.append({
                    "chunk_id": row[0],
                    "resume_id": row[1],
                    "section_name": row[2],
                    "chunk_text": row[3],
                    "candidate_id": row[4],
                    "candidate_name": row[5],
                    "candidate_email": row[6],
                    "experience_years": (
                        float(row[7]) if row[7] is not None else None
                    ),
                    "location": row[8],
                    "cosine_distance": distance,
                    "similarity_score": round(
                        (1 - distance) * 100, 2
                    )
                })

            return search_results

    finally:
        conn.close()
