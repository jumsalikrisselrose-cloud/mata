from fastapi import HTTPException, status
from pg8000.dbapi import IntegrityError

from app.schemas.schemas import UserCreate, UserLogin
from app.utils.security import hash_password, verify_password


def _extract_pg_code(error: IntegrityError) -> str | None:
    for arg in error.args:
        if isinstance(arg, dict) and "C" in arg:
            return str(arg["C"])
    return None


def register_user(conn, user: UserCreate):
    clean_username = user.username.strip()
    pw_hash = hash_password(user.password)

    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO users (username, password_hash)
                VALUES (%s, %s)
                RETURNING id, username, created_at
                """,
                (clean_username, pw_hash),
            )
            created = cur.fetchone()

        conn.commit()
        if not created:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to create user",
            )

        return {
            "id": created[0],
            "username": created[1],
            "created_at": created[2],
        }

    except IntegrityError as error:
        conn.rollback()
        if _extract_pg_code(error) == "23505":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Username already exists",
            ) from error
        raise


def login_user(conn, credentials: UserLogin):
    clean_username = credentials.username.strip()

    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT id, username, password_hash, created_at
            FROM users
            WHERE username = %s
            """,
            (clean_username,),
        )
        row = cur.fetchone()

    if not row or not verify_password(credentials.password, row[2]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )

    return {
        "message": "Login successful",
        "user": {
            "id": row[0],
            "username": row[1],
            "created_at": row[3],
        },
    }