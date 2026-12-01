import psycopg
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from pwdlib import PasswordHash

from app.db import get_db
from app.deps import get_current_user
from app.schemas import Token, UserCreate, UserPublic
from app.security import create_access_token

hasher = PasswordHash.recommended()
router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/register", response_model=UserPublic, status_code=status.HTTP_201_CREATED
)
def register(payload: UserCreate, db: psycopg.Connection = Depends(get_db)):
    email = payload.email.lower()
    hashed = hasher.hash(payload.password)
    try:
        cur = db.execute(
            "INSERT INTO users (email, password_hash) VALUES (%s, %s) RETURNING id",
            (
                email,
                hashed,
            ),
        )
        user_id = cur.fetchone()["id"]
        db.commit()
    except psycopg.errors.UniqueViolation:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="El email ya está registrado",
        )
    return UserPublic(id=user_id, email=email)


@router.post("/login", response_model=Token)
def login(
    form: OAuth2PasswordRequestForm = Depends(),
    db: psycopg.Connection = Depends(get_db),
):
    # Buscar al usuario por email
    user = db.execute(
        "SELECT id, password_hash FROM users WHERE email = %s",
        (form.username.lower(),),
    ).fetchone()

    # Comprobar usuario y contraseña
    if user is None or not hasher.verify(form.password, user["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales incorrectas",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return Token(access_token=create_access_token(user["id"]))


@router.get("/me", response_model=UserPublic)
def read_me(current_user: UserPublic = Depends(get_current_user)):
    return current_user
