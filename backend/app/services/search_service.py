
from pgvector.psycopg import register_vector

from app.database.connection import get_connection
from app.services.embedding_service import generate_embedding


# ==========================================
# SEARCH CONFIGURATION
# ==========================================

SEMANTIC_CANDIDATE_LIMIT = 5000
SEMANTIC_LIMIT = 200
KEYWORD_LIMIT = 200
# RESULT_LIMIT = 10

HNSW_EF_SEARCH = 200

# True  = Save PostgreSQL execution plan
# False = Return normal search results
DEBUG_EXPLAIN = False


def search_resumes(
    query: str,
    skills: list = None,
    min_experience: float = None,
    location: str = None,
    limit: int = 10
):
    if limit < 1:
        raise ValueError("Limit must be at least 1")

    if not query or len(query.strip()) < 3:
        return []

    # Validate requested result limit
    if not isinstance(limit, int) or not 1 <= limit <= 100:
        raise ValueError("Limit must be between 1 and 100")

    # ==========================================
    # 1. GENERATE QUERY EMBEDDING
    # ==========================================

    query = query.strip()

    query_embedding = generate_embedding(query)

    normalized_skills = list(dict.fromkeys(
        skill.strip().casefold()
        for skill in (skills or [])
        if skill and skill.strip()
    ))

    location = location.strip() if location else None

    location_pattern = (
        f"%{location}%" if location else None
    )

    conn = get_connection()

    try:

        register_vector(conn)

        with conn.cursor() as cur:

            # ==========================================
            # 2. CONFIGURE HNSW
            # ==========================================

            cur.execute(
                f"SET LOCAL hnsw.ef_search = {HNSW_EF_SEARCH};"
            )

            cur.execute(
                "SET LOCAL hnsw.iterative_scan = strict_order;"
            )

            # ==========================================
            # 3. HYBRID SEARCH QUERY
            # ==========================================

            sql_query = """

            WITH eligible_candidates AS NOT MATERIALIZED (

                SELECT
                    u.id AS candidate_id,
                    u.name AS candidate_name,
                    u.email AS candidate_email,
                    cp.experience_years,
                    cp.location

                FROM users u

                LEFT JOIN candidate_profiles cp
                    ON cp.user_id = u.id

                WHERE

                    (
                        %s::NUMERIC IS NULL
                        OR cp.experience_years >= %s
                    )

                    AND

                    (
                        %s::TEXT IS NULL
                        OR cp.location ILIKE %s
                    )

                    AND

                    (
                        NOT EXISTS (

                            SELECT 1

                            FROM unnest(%s::TEXT[])
                                AS required(skill_name)

                            WHERE NOT EXISTS (

                                SELECT 1

                                FROM candidate_skills cs

                                WHERE
                                    cs.candidate_id = u.id

                                    AND LOWER(cs.skill_name)
                                        = required.skill_name

                            )

                        )
                    )
            ),

            -- ==========================================
            -- 4. SEMANTIC CANDIDATE RETRIEVAL
            -- ==========================================

            semantic_candidates AS MATERIALIZED (

                SELECT
                    r.id AS resume_id,
                    r.candidate_id,
                    r.summary_embedding <=> %s AS distance

                FROM resumes r

                WHERE r.summary_embedding IS NOT NULL

                ORDER BY r.summary_embedding <=> %s

                LIMIT %s
            ),

            -- ==========================================
            -- 5. FILTER SEMANTIC CANDIDATES
            -- ==========================================

            semantic_pool AS MATERIALIZED (

                SELECT
                    sc.resume_id,
                    sc.candidate_id,
                    sc.distance

                FROM semantic_candidates sc

                JOIN eligible_candidates ec
                    ON ec.candidate_id = sc.candidate_id

                ORDER BY sc.distance ASC

                LIMIT %s
            ),

            semantic_best AS (

                SELECT DISTINCT ON (candidate_id)
                    resume_id,
                    candidate_id,
                    distance

                FROM semantic_pool

                ORDER BY candidate_id, distance
            ),

            semantic_ranked AS (

                SELECT
                    resume_id,
                    candidate_id,
                    distance,

                    ROW_NUMBER() OVER (
                        ORDER BY distance ASC
                    ) AS semantic_rank

                FROM semantic_best
            ),

            -- ==========================================
            -- 6. KEYWORD SEARCH
            -- ==========================================

            keyword_pool AS MATERIALIZED (

                SELECT
                    r.id AS resume_id,
                    r.candidate_id,

                    ts_rank_cd(
                        r.summary_search_vector,
                        plainto_tsquery('english', %s)
                    ) AS keyword_score

                FROM resumes r

                JOIN eligible_candidates ec
                    ON ec.candidate_id = r.candidate_id

                WHERE r.summary_search_vector
                    @@ plainto_tsquery('english', %s)

                ORDER BY keyword_score DESC

                LIMIT %s
            ),

            keyword_best AS (

                SELECT DISTINCT ON (candidate_id)
                    resume_id,
                    candidate_id,
                    keyword_score

                FROM keyword_pool

                ORDER BY candidate_id, keyword_score DESC
            ),

            keyword_ranked AS (

                SELECT
                    resume_id,
                    candidate_id,
                    keyword_score,

                    ROW_NUMBER() OVER (
                        ORDER BY keyword_score DESC
                    ) AS keyword_rank

                FROM keyword_best
            ),

            -- ==========================================
            -- 7. RECIPROCAL RANK FUSION
            -- ==========================================

            fused_results AS (

                SELECT

                    COALESCE(
                        s.candidate_id,
                        k.candidate_id
                    ) AS candidate_id,

                    CASE

                        WHEN s.semantic_rank IS NULL
                            THEN k.resume_id

                        WHEN k.keyword_rank IS NULL
                            THEN s.resume_id

                        WHEN s.semantic_rank <= k.keyword_rank
                            THEN s.resume_id

                        ELSE k.resume_id

                    END AS resume_id,

                    s.semantic_rank,
                    k.keyword_rank,
                    s.distance,

                    (
                        COALESCE(
                            1.0 / (60 + s.semantic_rank),
                            0
                        )
                        +
                        COALESCE(
                            1.0 / (60 + k.keyword_rank),
                            0
                        )
                    ) AS rrf_score

                FROM semantic_ranked s

                FULL OUTER JOIN keyword_ranked k
                    ON s.candidate_id = k.candidate_id
            )

            -- ==========================================
            -- 8. FINAL CANDIDATE RESULTS
            -- ==========================================

            SELECT

                f.resume_id,
                f.candidate_id,

                ec.candidate_name,
                ec.candidate_email,
                ec.experience_years,
                ec.location,

                r.summary,

                CASE

                    WHEN f.resume_id = s.resume_id

                    THEN ROUND(
                        ((1 - f.distance) * 100)::NUMERIC,
                        2
                    )

                    ELSE NULL

                END AS similarity_score,

                f.rrf_score,
                f.semantic_rank,
                f.keyword_rank,

                COALESCE(
                    skill_data.skills,
                    ARRAY[]::TEXT[]
                ) AS skills

            FROM fused_results f

            JOIN eligible_candidates ec
                ON ec.candidate_id = f.candidate_id

            JOIN resumes r
                ON r.id = f.resume_id

            LEFT JOIN semantic_ranked s
                ON s.candidate_id = f.candidate_id

            LEFT JOIN LATERAL (

                SELECT ARRAY_AGG(
                    DISTINCT cs.skill_name
                ) AS skills

                FROM candidate_skills cs

                WHERE cs.candidate_id = f.candidate_id

            ) skill_data ON TRUE

            ORDER BY f.rrf_score DESC

            LIMIT %s;

            """

            # ==========================================
            # 9. QUERY PARAMETERS
            # ==========================================

            params = (

                # Eligible candidate filters
                min_experience,
                min_experience,

                location,
                location_pattern,

                # Required skills array
                normalized_skills,

                # Semantic candidate retrieval
                query_embedding,
                query_embedding,
                SEMANTIC_CANDIDATE_LIMIT,

                # Eligible semantic results
                SEMANTIC_LIMIT,

                # Keyword search
                query,
                query,
                KEYWORD_LIMIT,

                # Dynamic final result limit
                limit
            )

            # ==========================================
            # 10. VALIDATE PLACEHOLDERS
            # ==========================================

            placeholder_count = sql_query.count("%s")
            parameter_count = len(params)

            if placeholder_count != parameter_count:
                raise ValueError(
                    f"SQL placeholder mismatch: "
                    f"{placeholder_count} placeholders, "
                    f"{parameter_count} parameters"
                )

            # ==========================================
            # 11. EXECUTE QUERY OR EXPLAIN
            # ==========================================

            if DEBUG_EXPLAIN:

                explain_query = (
                    "EXPLAIN (ANALYZE, BUFFERS, VERBOSE) "
                    + sql_query
                )

                cur.execute(explain_query, params)

                plan_rows = cur.fetchall()

                with open(
                    "hybrid_query_plan.txt",
                    "w",
                    encoding="utf-8"
                ) as file:

                    for row in plan_rows:
                        file.write(row[0] + "\n")

                print(
                    "\nExecution plan saved to "
                    "hybrid_query_plan.txt"
                )

                return []

            # ==========================================
            # 12. NORMAL SEARCH RESULTS
            # ==========================================

            cur.execute(sql_query, params)

            rows = cur.fetchall()

            results = []

            for row in rows:

                results.append({

                    "resume_id": row[0],
                    "candidate_id": row[1],

                    "candidate_name": row[2],
                    "candidate_email": row[3],

                    "experience_years": (
                        float(row[4])
                        if row[4] is not None
                        else None
                    ),

                    "location": row[5],
                    "summary": row[6],

                    "similarity_score": (
                        float(row[7])
                        if row[7] is not None
                        else None
                    ),

                    "rrf_score": float(row[8]),

                    "semantic_rank": (
                        int(row[9])
                        if row[9] is not None
                        else None
                    ),

                    "keyword_rank": (
                        int(row[10])
                        if row[10] is not None
                        else None
                    ),

                    "skills": row[11]

                })

            return results

    finally:

        conn.close()
