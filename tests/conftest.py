import os

import psycopg
import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from psycopg.rows import dict_row

from app.db import get_db, init_db
from app.main import app

TEST_DB_NAME = "tracker_test"


@pytest.fixture(scope="session")
def test_db_url():
    admin_url = os.environ["DATABASE_URL"]
    test_url = admin_url.rsplit("/", 1)[0] + f"/{TEST_DB_NAME}"
    with psycopg.connect(admin_url, autocommit=True) as admin:
        exists = admin.execute(
            "SELECT 1 FROM pg_database WHERE datname = %s", (TEST_DB_NAME,)
        ).fetchone()
        if not exists:
            admin.execute(f"CREATE DATABASE {TEST_DB_NAME}")
    with psycopg.connect(test_url, autocommit=True) as conn:
        conn.execute("DROP SCHEMA public CASCADE")
        conn.execute("CREATE SCHEMA public")
    config = Config("alembic.ini")
    config.set_main_option(
        "sqlalchemy.url",
        test_url.replace("postgresql://", "postgresql+psycopg://", 1),
    )
    command.upgrade(config, "head")
    return test_url


@pytest.fixture
def client(test_db_url):
    with psycopg.connect(test_db_url) as conn:
        init_db(conn)
        conn.execute("TRUNCATE users, applications RESTART IDENTITY CASCADE")

    def override_get_db():
        conn = psycopg.connect(test_db_url, row_factory=dict_row)
        try:
            yield conn
        finally:
            conn.close()

    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def auth_client(client):
    credentials = {"email": "owner@test.com", "password": "OwnerPass123"}
    client.post("/auth/register", json=credentials)
    response = client.post(
        "/auth/login",
        data={"username": credentials["email"], "password": credentials["password"]},
    )
    token = response.json()["access_token"]
    client.headers["Authorization"] = f"Bearer {token}"
    return client


@pytest.fixture
def other_client(client):
    other = TestClient(app)
    credentials = {"email": "other@test.com", "password": "OtherPass123"}
    other.post("/auth/register", json=credentials)
    response = other.post(
        "/auth/login",
        data={"username": credentials["email"], "password": credentials["password"]},
    )
    token = response.json()["access_token"]
    other.headers["Authorization"] = f"Bearer {token}"
    return other
