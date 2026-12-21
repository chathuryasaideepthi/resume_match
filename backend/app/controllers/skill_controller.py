from fastapi import HTTPException
from app.database.connection import get_connection

def add_candidate_skill(skill_name: str, current_user: dict):
    skill_name = skill_name.strip()
    if not skill_name:
        raise HTTPException(
            status_code=400,
            detail="Skill name cannot be empty"
        )
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO candidate_skills
                (candidate_id, skill_name, source)
                VALUES (%s, %s, 'manual')
                ON CONFLICT DO NOTHING
                RETURNING id, skill_name, source;
                """,
                (
                    current_user["user_id"],
                    skill_name
                )
            )
            skill = cur.fetchone()
            if skill is None:
                raise HTTPException(
                    status_code=409,
                    detail="This skill already exists in your profile"
                )
        conn.commit()
        return {
            "message": "Skill added successfully",
            "skill": {
                "id": skill[0],
                "skill_name": skill[1],
                "source": skill[2]
            }
        }
    except HTTPException:
        conn.rollback()
        raise
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def get_candidate_skills(current_user: dict):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, skill_name, source
                FROM candidate_skills
                WHERE candidate_id = %s
                ORDER BY skill_name ASC;
                """,
                (current_user["user_id"],)
            )
            skills = cur.fetchall()
        return {
            "count": len(skills),
            "skills": [
                {
                    "id": skill[0],
                    "skill_name": skill[1],
                    "source": skill[2]
                }
                for skill in skills
            ]
        }

    finally:
        conn.close()

def delete_candidate_skill(skill_id: int, current_user: dict):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                DELETE FROM candidate_skills
                WHERE id = %s AND candidate_id = %s
                RETURNING id, skill_name;
                """,
                (
                    skill_id,
                    current_user["user_id"]
                )
            )
            skill = cur.fetchone()
            if skill is None:
                raise HTTPException(
                    status_code=404,
                    detail="Skill not found"
                )
        conn.commit()
        return {
            "message": "Skill deleted successfully",
            "deleted_skill": {
                "id": skill[0],
                "skill_name": skill[1]
            }
        }
    except HTTPException:
        conn.rollback()
        raise
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()