from fastapi import FastAPI

from app.routers import applications, auth

app = FastAPI()
app.include_router(auth.router)
app.include_router(applications.router)


@app.get("/health")
def health():
    return {"status": "ok"}
