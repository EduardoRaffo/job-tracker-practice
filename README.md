🇪🇸 [Leer en español](README.es.md)

# Job Tracker API

![CI](https://github.com/EduardoRaffo/job-tracker-practice/actions/workflows/ci.yml/badge.svg)

REST API to track job applications, with JWT authentication, PostgreSQL and Alembic migrations, deployed on Render + Neon.

🔗 **Live demo:** https://job-tracker-api-ttov.onrender.com/docs
<br>(free tier: the first request after a while idle can take ~1 min while the service wakes up)

![Swagger UI of the deployed API](docs/swagger-overview.png)

## Features

- User registration and login with **JWT** (Bearer tokens, Argon2 password hashing).
- Full CRUD for job applications, with status tracking (`saved`, `applied`, `interview`, `offer`, `rejected`).
- **Per-user data isolation**: each user only sees and changes their own applications.
- **PostgreSQL** with schema versioned through **Alembic** migrations.
- **Docker** image and Docker Compose setup for local development.
- **21 tests** with pytest against a real PostgreSQL database, run on every push by **GitHub Actions**.

## Try the live demo

1. Open the [live docs](https://job-tracker-api-ttov.onrender.com/docs).
2. `POST /auth/register` → *Try it out* → register with any made-up email and a password of at least 8 characters.
3. Click **Authorize**, write that email in the `username` field and your password, then **Authorize** again.
4. Now the locked endpoints work: create an application with `POST /applications` and list it with `GET /applications`.

> The demo is public: please don't use a real password.

![Demo: register, authorize, create and list applications](docs/demo.gif)

## Tech stack

- Python 3.12, [FastAPI](https://fastapi.tiangolo.com/), Uvicorn, Pydantic v2
- PostgreSQL 17 (local) / Neon (production), psycopg 3
- Alembic (migrations)
- PyJWT + pwdlib (Argon2)
- pytest + httpx
- Docker, Docker Compose, GitHub Actions, Render

## Run locally

Requirements: Docker Desktop (or Docker Engine with Compose).

```bash
git clone https://github.com/EduardoRaffo/job-tracker-practice.git
cd job-tracker-practice
cp .env.example .env        # then edit the values in .env
```

| Variable | What it is |
|----------|------------|
| `POSTGRES_PASSWORD` | Password of the local PostgreSQL container |
| `JWT_SECRET` | Key used to sign the tokens (long and random) |
| `DATABASE_URL` | Connection string, only used when the API runs outside Docker (option C); its password must match `POSTGRES_PASSWORD` |

### A. Everything in Docker, one command

```bash
docker compose up --build
```

The `app` container runs `alembic upgrade head` and then starts Uvicorn on port 8000. Open http://localhost:8000/docs.

### B. In Docker, step by step (migrations and Uvicorn by hand)

```bash
docker compose up -d db                                   # start only PostgreSQL, in the background
docker compose run --rm app alembic upgrade head          # apply the migrations
docker compose run --rm app alembic current               # check: should show "(head)"
docker compose run --rm --service-ports app \
  uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

`--service-ports` publishes port 8000 for a `run` container, and `--host 0.0.0.0` makes Uvicorn reachable from outside the container. The project folder is mounted as a volume, so `--reload` restarts the server when you edit the code.

### C. API with your local Python, database in Docker

```bash
docker compose up -d db
python -m venv .venv
source .venv/bin/activate          # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
alembic upgrade head
uvicorn app.main:app --reload
```

The API reads `DATABASE_URL` from `.env` and connects to the database container through `127.0.0.1:5432`.

### Stop

```bash
docker compose down        # add -v to also delete the database volume
```

## Endpoints

| Method | Path | Auth | Description | Responses |
|--------|------|:----:|-------------|-----------|
| GET | `/health` | | Checks that the API is alive | 200 |
| POST | `/auth/register` | | Creates a user | 201 / 409 / 422 |
| POST | `/auth/login` | | Returns a JWT (OAuth2 form: `username` = email) | 200 / 401 |
| GET | `/auth/me` | 🔒 | Returns the current user | 200 / 401 |
| POST | `/applications` | 🔒 | Creates an application | 201 / 401 / 422 |
| GET | `/applications` | 🔒 | Lists your applications | 200 / 401 |
| GET | `/applications/{id}` | 🔒 | Returns one of your applications | 200 / 401 / 404 |
| PATCH | `/applications/{id}` | 🔒 | Updates only the fields sent | 200 / 401 / 404 / 422 |
| DELETE | `/applications/{id}` | 🔒 | Deletes one of your applications | 204 / 401 / 404 |

### Example

```bash
# 1. Log in and get a token
curl -X POST https://job-tracker-api-ttov.onrender.com/auth/login \
  -d "username=you@example.com&password=your-password"

# 2. Use the token
curl -X POST https://job-tracker-api-ttov.onrender.com/applications \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{"company": "Lumen Data Solutions S.L.", "position": "Junior Backend Developer (Python)", "status": "applied"}'
```

## Data model

**users**

| Field | Type | Notes |
|-------|------|-------|
| `id` | serial | Primary key |
| `email` | text | Unique, stored in lowercase |
| `password_hash` | text | Argon2 hash, never the plain password |
| `created_at` | timestamptz | Set by the database |

**applications**

| Field | Type | Notes |
|-------|------|-------|
| `id` | serial | Primary key |
| `company` | text | Required, 1 to 120 characters |
| `position` | text | Required, 1 to 120 characters |
| `status` | text | `saved` (default), `applied`, `interview`, `offer`, `rejected` |
| `user_id` | integer | Owner, foreign key to `users` |

## Tests

```bash
docker compose run --rm app pytest -q
```

The tests run against a separate `tracker_test` database: the fixtures rebuild its schema with the Alembic migrations and empty the tables before each test, so they never touch your development data. They cover registration and login (including wrong credentials and a token without expiry), the CRUD endpoints with their error cases, and isolation between users.

## Technical decisions

- **SQL without an ORM (psycopg 3).** Parameterized queries written by hand, to keep the SQL explicit and learn it properly.
- **Alembic for the schema.** Every schema change is a versioned migration, applied automatically when the container starts.
- **404 instead of 403 for other users' data.** Asking for someone else's application answers "not found", so the API doesn't reveal that it exists.
- **Tests on real PostgreSQL.** The same database engine as production, instead of SQLite, so the tests catch the same errors.
- **Strict JWT validation.** Tokens must include `exp` and `sub`; tokens without them are rejected.
- **Two requirements files.** The production image only installs `requirements.txt`; pytest and the test tools live in `requirements-dev.txt`.
- **Render + Neon on free tiers.** The API runs from the Dockerfile on Render, and the data lives in Neon, outside the container, so it survives redeploys.

## What I learned

- Designing a REST API with FastAPI: routes, status codes and Pydantic models to validate inputs and outputs.
- Migrating from SQLite to PostgreSQL and versioning the schema with Alembic.
- Authentication with JWT and password hashing, and protecting endpoints with dependencies (`Depends`).
- Partial updates with PATCH (`model_dump(exclude_unset=True)`).
- Writing isolated tests with pytest fixtures and `dependency_overrides`.
- Containerizing with Docker and Compose (healthchecks, separate dev and production images).
- Setting up CI with GitHub Actions and deploying to production with environment variables and no secrets in the repo.

## License

[MIT](LICENSE)
