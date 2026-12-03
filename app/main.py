from fastapi import FastAPI

from app.routers import applications, auth

app = FastAPI(
    title="Job Tracker API",
    description="REST API to track job applications, with JWT authentication and PostgreSQL.",
    version="1.0.0",
)
app.include_router(auth.router)
app.include_router(applications.router)


@app.get("/health")
def health():
    return {"status": "ok"}
