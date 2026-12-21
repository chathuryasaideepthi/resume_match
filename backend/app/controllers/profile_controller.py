from fastapi import HTTPException
from app.database.connection import get_connection
def save_candidate_profile(profile, current_user):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO candidate_profiles
                (
                    user_id,
                    phone,
                    location,
                    education,
                    experience_years
                )
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (user_id)
                DO UPDATE SET
                    phone = EXCLUDED.phone,
                    location = EXCLUDED.location,
                    education = EXCLUDED.education,
                    experience_years = EXCLUDED.experience_years,
                    updated_at = CURRENT_TIMESTAMP
                RETURNING
                    id,
                    user_id,
                    phone,
                    location,
                    education,
                    experience_years,
                    created_at,
                    updated_at;
                """,
                (
                    current_user["user_id"],
                    profile.phone,
                    profile.location,
                    profile.education,
                    profile.experience_years
                )
            )
            saved_profile = cur.fetchone()
        conn.commit()
        return {
            "message": "Candidate profile saved successfully",
            "profile": {
                "id": saved_profile[0],
                "user_id": saved_profile[1],
                "phone": saved_profile[2],
                "location": saved_profile[3],
                "education": saved_profile[4],
                "experience_years": float(saved_profile[5]) if saved_profile[5] is not None else None,
                "created_at": saved_profile[6],
                "updated_at": saved_profile[7]
            }
        }
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def get_candidate_profile(current_user):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    id,
                    user_id,
                    phone,
                    location,
                    education,
                    experience_years,
                    created_at,
                    updated_at
                FROM candidate_profiles
                WHERE user_id = %s;
                """,
                (current_user["user_id"],)
            )
            profile = cur.fetchone()
        if not profile:
            raise HTTPException(
                status_code=404,
                detail="Candidate profile not found"
            )
        return {
            "profile": {
                "id": profile[0],
                "user_id": profile[1],
                "phone": profile[2],
                "location": profile[3],
                "education": profile[4],
                "experience_years": float(profile[5]) if profile[5] is not None else None,
                "created_at": profile[6],
                "updated_at": profile[7]
            }
        }
    finally:
        conn.close()