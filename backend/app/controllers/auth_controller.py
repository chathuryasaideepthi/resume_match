from app.database.connection import get_connection
from app.services.auth_service import hash_password,verify_password
from app.services.token_service import create_access_token

def register_user(user):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO users
                (name, email, password_hash, role)
                VALUES (%s, %s, %s, %s)
                RETURNING id, name, email, role;
                """,
                (
                    user.name,
                    user.email,
                    hash_password(user.password),
                    user.role
                )
            )
            new_user = cur.fetchone()
        conn.commit()
        return new_user
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def login_user(email: str, password: str):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, name, email, password_hash, role
                FROM users
                WHERE email = %s;
                """,
                (email,)
            )
            user = cur.fetchone()
        if not user:
            return None
        user_id, name, email, password_hash, role = user
        if not verify_password(password, password_hash):
            return None
        token = create_access_token(user_id, role)
        return {
            "id": user_id,
            "name": name,
            "email": email,
            "role": role,
            "access_token": token,
            "token_type": "bearer"
        }
    finally:
        conn.close()
