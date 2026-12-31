
from pgvector.psycopg import register_vector

from app.database.connection import get_connection
from app.services.embedding_service import generate_embedding


# ==========================================
# SEARCH CONFIGURATION
# ==========================================

SEMANTIC_CANDIDATE_LIMIT = 5000
SEMANTIC_LIMIT = 200
KEYWORD_LIMIT = 200

HNSW_EF_SEARCH = 200

RRF_K = 60

SKILL_WEIGHT = 0.60
RELEVANCE_WEIGHT = 0.40

DEBUG_EXPLAIN = False


# ==========================================
# MAIN SEARCH FUNCTION
# ==========================================

def search_resumes(
    query: str,
    skills: list = None,
    min_experience: float = None,
    location: str = None,
    limit: int = 10,
    offset: int = 0
):

    # ======================================
    # 1. VALIDATION
    # ======================================

    if not isinstance(limit, int) or not 1 <= limit <= 500:
        raise ValueError("Limit must be between 1 and 500")

    if not isinstance(offset, int) or offset < 0:
        raise ValueError("Offset must be a non-negative integer")

    if not query or len(query.strip()) < 3:
        return {
            "results": [],
            "total_candidates": 0
        }

    query = query.strip()

    normalized_skills = list(dict.fromkeys(
        skill.strip().casefold()
        for skill in (skills or [])
        if skill and skill.strip()
    ))

    location = location.strip() if location else None

    location_pattern = (
        f"%{location}%" if location else None
    )

    # ======================================
    # 2. GENERATE QUERY EMBEDDING
    # ======================================

    query_embedding = generate_embedding(query)

    conn = get_connection()

    try:

        register_vector(conn)

        with conn.cursor() as cur:

            # ======================================
            # 3. QUERY CONFIGURATION
            # ======================================

            cur.execute(
                f"SET LOCAL hnsw.ef_search = {HNSW_EF_SEARCH};"
            )

            cur.execute(
                "SET LOCAL hnsw.iterative_scan = strict_order;"
            )

            cur.execute(
                "SET LOCAL enable_nestloop = off"
            )

            cur.execute(
                "SET LOCAL work_mem = '64MB'"
            )

            # ======================================
            # 4. FLEXIBLE SKILL SEARCH
            # ======================================

            if normalized_skills:

                # ----------------------------------
                # QUERY 1: RANKING ONLY
                # ----------------------------------

                ranking_query = """

                WITH eligible_candidates AS NOT MATERIALIZED (

                    SELECT
                        u.id AS candidate_id

                    FROM users u

                    LEFT JOIN candidate_profiles cp
                        ON cp.user_id = u.id

                    WHERE (
                        %s::NUMERIC IS NULL
                        OR cp.experience_years >= %s
                    )
                    AND (
                        %s::TEXT IS NULL
                        OR cp.location ILIKE %s
                    )
                ),

                requested_skills AS (

                    SELECT
                        input.skill AS requested_skill,
                        input.ordinality::INTEGER AS requested_skill_index

                    FROM UNNEST(%s::TEXT[])
                    WITH ORDINALITY AS input(skill, ordinality)
                ),

                resolved_requested_skills AS (

                    SELECT
                        rs.requested_skill,
                        rs.requested_skill_index,

                        COALESCE(
                            sr.parent_skill_id,
                            sm.id
                        ) AS canonical_skill_id

                    FROM requested_skills rs

                    LEFT JOIN skill_master sm
                        ON LOWER(TRIM(sm.skill_name)) =
                           LOWER(TRIM(rs.requested_skill))

                    LEFT JOIN skill_relationships sr
                        ON sr.child_skill_id = sm.id
                        AND sr.relationship_type = 'synonym'
                ),

                skill_variants AS (

                    -- Unknown skills: preserve exact matching

                    SELECT
                        requested_skill_index,
                        LOWER(TRIM(requested_skill)) AS skill_name

                    FROM resolved_requested_skills

                    WHERE canonical_skill_id IS NULL

                    UNION

                    -- Canonical skill names

                    SELECT
                        rr.requested_skill_index,
                        LOWER(TRIM(canonical.skill_name)) AS skill_name

                    FROM resolved_requested_skills rr

                    JOIN skill_master canonical
                        ON canonical.id = rr.canonical_skill_id

                    UNION

                    -- Approved synonym names

                    SELECT
                        rr.requested_skill_index,
                        LOWER(TRIM(alias_skill.skill_name)) AS skill_name

                    FROM resolved_requested_skills rr

                    JOIN skill_relationships sr
                        ON sr.parent_skill_id = rr.canonical_skill_id
                        AND sr.relationship_type = 'synonym'

                    JOIN skill_master alias_skill
                        ON alias_skill.id = sr.child_skill_id
                ),

                resume_skill_matches AS (

                    SELECT
                        cs.resume_id,
                        cs.candidate_id,

                        COUNT(
                            DISTINCT sv.requested_skill_index
                        ) AS matched_skill_count,

                        ARRAY_AGG(
                            DISTINCT cs.skill_name
                        ) AS matched_skills,

                        ROUND(
                            (
                                COUNT(
                                    DISTINCT sv.requested_skill_index
                                )::NUMERIC
                                / CARDINALITY(%s::TEXT[])
                            ) * 100,
                            2
                        ) AS skill_match_percentage

                    FROM candidate_skills cs

                    JOIN eligible_candidates ec
                        ON ec.candidate_id = cs.candidate_id

                    JOIN skill_variants sv
                        ON LOWER(cs.skill_name) = sv.skill_name

                    WHERE cs.resume_id IS NOT NULL

                    GROUP BY
                        cs.resume_id,
                        cs.candidate_id
                ),

                semantic_candidates AS MATERIALIZED (

                    SELECT
                        r.id AS resume_id,
                        r.candidate_id,

                        r.summary_embedding <=> %s AS distance

                    FROM resumes r

                    WHERE r.summary_embedding IS NOT NULL

                    ORDER BY
                        r.summary_embedding <=> %s

                    LIMIT %s
                ),

                semantic_pool AS MATERIALIZED (

                    SELECT
                        sc.resume_id,
                        sc.candidate_id,
                        sc.distance

                    FROM semantic_candidates sc

                    JOIN resume_skill_matches sm
                        ON sm.resume_id = sc.resume_id

                    ORDER BY sc.distance ASC

                    LIMIT %s
                ),

                semantic_ranked AS (

                    SELECT
                        resume_id,
                        candidate_id,
                        distance,

                        ROW_NUMBER() OVER (
                            ORDER BY distance ASC, resume_id ASC
                        ) AS semantic_rank

                    FROM semantic_pool
                ),

                keyword_pool AS MATERIALIZED (

                    SELECT
                        r.id AS resume_id,
                        r.candidate_id,

                        ts_rank_cd(
                            r.summary_search_vector,
                            plainto_tsquery('english', %s)
                        ) AS keyword_score

                    FROM resumes r

                    JOIN resume_skill_matches sm
                        ON sm.resume_id = r.id

                    WHERE
                        r.summary_search_vector
                        @@ plainto_tsquery('english', %s)

                    ORDER BY
                        keyword_score DESC,
                        r.id ASC

                    LIMIT %s
                ),

                keyword_ranked AS (

                    SELECT
                        resume_id,
                        candidate_id,
                        keyword_score,

                        ROW_NUMBER() OVER (
                            ORDER BY keyword_score DESC, resume_id ASC
                        ) AS keyword_rank

                    FROM keyword_pool
                ),

                fused_results AS (

                    SELECT
                        COALESCE(
                            s.resume_id,
                            k.resume_id
                        ) AS resume_id,

                        COALESCE(
                            s.candidate_id,
                            k.candidate_id
                        ) AS candidate_id,

                        s.semantic_rank,
                        k.keyword_rank,
                        s.distance,

                        (
                            COALESCE(
                                1.0 / (%s + s.semantic_rank),
                                0
                            )
                            +
                            COALESCE(
                                1.0 / (%s + k.keyword_rank),
                                0
                            )
                        ) AS rrf_score

                    FROM semantic_ranked s

                    FULL OUTER JOIN keyword_ranked k
                        ON s.resume_id = k.resume_id
                ),

                scored_results AS (

                    SELECT

                        sm.resume_id,
                        sm.candidate_id,

                        CASE
                            WHEN f.semantic_rank IS NOT NULL
                            THEN ROUND(
                                ((1 - f.distance) * 100)::NUMERIC,
                                2
                            )
                            ELSE NULL
                        END AS similarity_score,

                        f.rrf_score,

                        f.semantic_rank,
                        f.keyword_rank,

                        sm.matched_skill_count,

                        CARDINALITY(%s::TEXT[])
                            AS total_selected_skills,

                        sm.skill_match_percentage,
                        sm.matched_skills,

                        LEAST(
                            100.0,
                            (
                                f.rrf_score / (2.0 / 61.0)
                            ) * 100.0
                        ) AS relevance_score

                    FROM resume_skill_matches sm

                    JOIN fused_results f
                        ON f.resume_id = sm.resume_id
                ),

                final_results AS (

                    SELECT
                        *,

                        ROUND(
                            (
                                skill_match_percentage * %s
                                +
                                relevance_score * %s
                            )::NUMERIC,
                            2
                        ) AS final_match_score

                    FROM scored_results
                ),

                ranked_results AS MATERIALIZED (

                    SELECT
                        *,

                        COUNT(*) OVER() AS total_count

                    FROM final_results
                ),

                paged_results AS MATERIALIZED (

                    SELECT *

                    FROM ranked_results

                    ORDER BY
                        final_match_score DESC,
                        rrf_score DESC,
                        resume_id ASC

                    LIMIT %s OFFSET %s
                )

                SELECT

                    resume_id,
                    candidate_id,

                    similarity_score,
                    rrf_score,

                    semantic_rank,
                    keyword_rank,

                    matched_skill_count,
                    total_selected_skills,
                    skill_match_percentage,
                    matched_skills,

                    relevance_score,
                    final_match_score,

                    total_count

                FROM paged_results

                ORDER BY
                    final_match_score DESC,
                    rrf_score DESC,
                    resume_id ASC;

                """

                ranking_params = (

                    min_experience,
                    min_experience,
                    location,
                    location_pattern,

                    normalized_skills,
                    normalized_skills,

                    query_embedding,
                    query_embedding,
                    SEMANTIC_CANDIDATE_LIMIT,
                    SEMANTIC_LIMIT,

                    query,
                    query,
                    KEYWORD_LIMIT,

                    RRF_K,
                    RRF_K,

                    normalized_skills,

                    SKILL_WEIGHT,
                    RELEVANCE_WEIGHT,

                    limit,
                    offset
                )

                if ranking_query.count("%s") != len(ranking_params):
                    raise ValueError(
                        "Ranking SQL placeholder and parameter count mismatch"
                    )

                # ----------------------------------
                # EXPLAIN MODE
                # ----------------------------------

                if DEBUG_EXPLAIN:

                    cur.execute(
                        "EXPLAIN (ANALYZE, BUFFERS, VERBOSE) "
                        + ranking_query,
                        ranking_params
                    )

                    plan_rows = cur.fetchall()

                    with open(
                        "hybrid_query_plan.txt",
                        "w",
                        encoding="utf-8"
                    ) as file:

                        for row in plan_rows:
                            file.write(row[0] + "\n")

                    print(
                        "Ranking query plan saved to hybrid_query_plan.txt"
                    )

                    return {
                        "results": [],
                        "total_candidates": 0
                    }

                # ----------------------------------
                # EXECUTE RANKING QUERY
                # ----------------------------------

                cur.execute(
                    ranking_query,
                    ranking_params
                )

                ranking_rows = cur.fetchall()

                if not ranking_rows:

                    return {
                        "results": [],
                        "total_candidates": 0
                    }

                total_candidates = int(ranking_rows[0][12])

                resume_ids = [
                    int(row[0])
                    for row in ranking_rows
                ]

                # ----------------------------------
                # QUERY 2: FETCH SELECTED DETAILS
                # ----------------------------------

                details_query = """

                SELECT

                    r.id AS resume_id,
                    r.candidate_id,

                    u.name AS candidate_name,
                    u.email AS candidate_email,

                    cp.experience_years,
                    cp.location,

                    r.summary,

                    COALESCE(
                        skill_data.skills,
                        ARRAY[]::TEXT[]
                    ) AS skills

                FROM UNNEST(%s::INTEGER[])
                    WITH ORDINALITY AS selected(resume_id, result_order)

                JOIN resumes r
                    ON r.id = selected.resume_id

                JOIN users u
                    ON u.id = r.candidate_id

                LEFT JOIN candidate_profiles cp
                    ON cp.user_id = u.id

                LEFT JOIN LATERAL (

                    SELECT
                        ARRAY_AGG(DISTINCT cs.skill_name) AS skills

                    FROM candidate_skills cs

                    WHERE cs.resume_id = r.id

                ) skill_data ON TRUE

                ORDER BY selected.result_order;

                """

                # Allow index-based lookups for selected details only.

                cur.execute(
                    "SET LOCAL enable_nestloop = on"
                )

                cur.execute(
                    details_query,
                    (resume_ids,)
                )

                detail_rows = cur.fetchall()

                details_by_resume = {
                    int(row[0]): row
                    for row in detail_rows
                }

                # ----------------------------------
                # BUILD FINAL RESPONSE
                # ----------------------------------

                results = []

                for row in ranking_rows:

                    resume_id = int(row[0])

                    details = details_by_resume.get(resume_id)

                    if details is None:
                        continue

                    results.append({

                        "resume_id": resume_id,
                        "candidate_id": row[1],

                        "candidate_name": details[2],
                        "candidate_email": details[3],

                        "experience_years": (
                            float(details[4])
                            if details[4] is not None
                            else None
                        ),

                        "location": details[5],
                        "summary": details[6],

                        "similarity_score": (
                            float(row[2])
                            if row[2] is not None
                            else None
                        ),

                        "rrf_score": float(row[3]),

                        "semantic_rank": (
                            int(row[4])
                            if row[4] is not None
                            else None
                        ),

                        "keyword_rank": (
                            int(row[5])
                            if row[5] is not None
                            else None
                        ),

                        "skills": details[7],

                        "matched_skill_count": int(row[6]),
                        "total_selected_skills": int(row[7]),

                        "skill_match_percentage": float(row[8]),
                        "matched_skills": row[9],

                        "relevance_score": float(row[10]),
                        "final_match_score": float(row[11])

                    })

                return {
                    "results": results,
                    "total_candidates": total_candidates
                }

            # ======================================
            # 5. ORIGINAL HYBRID SEARCH
            #    WHEN NO SKILLS ARE SELECTED
            # ======================================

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

                WHERE (
                    %s::NUMERIC IS NULL
                    OR cp.experience_years >= %s
                )
                AND (
                    %s::TEXT IS NULL
                    OR cp.location ILIKE %s
                )
            ),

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
                ) AS skills,

                COUNT(*) OVER() AS total_count

            FROM fused_results f

            JOIN eligible_candidates ec
                ON ec.candidate_id = f.candidate_id

            JOIN resumes r
                ON r.id = f.resume_id

            LEFT JOIN semantic_ranked s
                ON s.candidate_id = f.candidate_id

            LEFT JOIN LATERAL (

                SELECT
                    ARRAY_AGG(DISTINCT cs.skill_name) AS skills

                FROM candidate_skills cs

                WHERE cs.candidate_id = f.candidate_id

            ) skill_data ON TRUE

            ORDER BY
                f.rrf_score DESC,
                f.candidate_id ASC

            LIMIT %s OFFSET %s;

            """

            params = (

                min_experience,
                min_experience,
                location,
                location_pattern,

                query_embedding,
                query_embedding,
                SEMANTIC_CANDIDATE_LIMIT,
                SEMANTIC_LIMIT,

                query,
                query,
                KEYWORD_LIMIT,

                limit,
                offset
            )

            if sql_query.count("%s") != len(params):
                raise ValueError(
                    "SQL placeholder and parameter count mismatch"
                )

            if DEBUG_EXPLAIN:

                cur.execute(
                    "EXPLAIN (ANALYZE, BUFFERS, VERBOSE) "
                    + sql_query,
                    params
                )

                plan_rows = cur.fetchall()

                with open(
                    "hybrid_query_plan.txt",
                    "w",
                    encoding="utf-8"
                ) as file:

                    for row in plan_rows:
                        file.write(row[0] + "\n")

                print(
                    "Execution plan saved to hybrid_query_plan.txt"
                )

                return {
                    "results": [],
                    "total_candidates": 0
                }

            cur.execute(
                sql_query,
                params
            )

            rows = cur.fetchall()

            results = []

            total_candidates = (
                int(rows[0][12]) if rows else 0
            )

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

                    "skills": row[11],

                    "matched_skill_count": None,
                    "total_selected_skills": 0,
                    "skill_match_percentage": None,
                    "matched_skills": []

                })

            return {
                "results": results,
                "total_candidates": total_candidates
            }

    finally:
        conn.close()
