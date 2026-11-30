import psycopg
from fastapi import Depends, FastAPI, status

from app.db import get_db
from app.deps import get_current_user, get_or_404
from app.routers import auth
from app.schemas import (
    Application,
    ApplicationCreate,
    ApplicationUpdate,
    UserPublic,
)

app = FastAPI()
app.include_router(auth.router)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post(
    "/applications", response_model=Application, status_code=status.HTTP_201_CREATED
)
def create_application(
    payload: ApplicationCreate,
    db: psycopg.Connection = Depends(get_db),
    current_user: UserPublic = Depends(get_current_user),
):
    cur = db.execute(
        "INSERT INTO applications (company, position, status, user_id) VALUES (%s, %s, %s, %s) RETURNING id",
        (
            payload.company,
            payload.position,
            payload.status.value,
            current_user.id,
        ),
    )
    db.commit()
    return Application(id=cur.fetchone()["id"], **payload.model_dump())


@app.get("/applications", response_model=list[Application])
def list_applications(
    db: psycopg.Connection = Depends(get_db),
    current_user: UserPublic = Depends(get_current_user),
):
    rows = db.execute(
        "SELECT * FROM applications WHERE user_id = %s ORDER BY id", (current_user.id,)
    )
    return [Application(**dict(r)) for r in rows]


@app.get("/applications/{app_id}", response_model=Application)
def get_application(
    app_id: int,
    db: psycopg.Connection = Depends(get_db),
    current_user: UserPublic = Depends(get_current_user),
):
    return get_or_404(db, app_id, current_user.id)


@app.patch("/applications/{app_id}", response_model=Application)
def update_application(
    app_id: int,
    payload: ApplicationUpdate,
    db: psycopg.Connection = Depends(get_db),
    current_user: UserPublic = Depends(get_current_user),
):
    get_or_404(db, app_id, current_user.id)
    changes = payload.model_dump(exclude_unset=True, exclude_none=True, mode="json")
    if changes:
        columns = ",".join(f"{col} = %s" for col in changes)
        db.execute(
            f"UPDATE applications SET {columns} WHERE id = %s",
            (*changes.values(), app_id),
        )
        db.commit()

    return get_or_404(db, app_id, current_user.id)


@app.delete("/applications/{app_id}", status_code=status.HTTP_204_NO_CONTENT)
def del_application(
    app_id: int,
    db: psycopg.Connection = Depends(get_db),
    current_user: UserPublic = Depends(get_current_user),
):
    get_or_404(db, app_id, current_user.id)
    db.execute("DELETE FROM applications WHERE id = %s", (app_id,))
    db.commit()
