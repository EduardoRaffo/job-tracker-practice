import psycopg
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer

from app.db import get_db
from app.schemas import Application, UserPublic
from app.security import decode_access_token

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


def get_or_404(db, app_id, user_id):
    check = db.execute(
        "SELECT * FROM applications WHERE id = %s AND user_id = %s",
        (
            app_id,
            user_id,
        ),
    ).fetchone()
    if check is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Candidatura no encontrada",
        )
    return Application(**dict(check))


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: psycopg.Connection = Depends(get_db),
) -> UserPublic:
    user_id = decode_access_token(token)
    user = None
    if user_id is not None:
        user = db.execute(
            "SELECT id, email FROM users WHERE id = %s", (user_id,)
        ).fetchone()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido o caducado",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return UserPublic(id=user["id"], email=user["email"])
