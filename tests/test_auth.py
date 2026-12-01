import jwt

from app.security import ALGORITHM, SECRET_KEY


def test_register_user(client):
    email_test = "test@testmail.com"
    password_test = "TestPassword"
    response_post = client.post(
        "/auth/register", json={"email": email_test, "password": password_test}
    )
    assert response_post.status_code == 201
    data_post = response_post.json()
    assert data_post["email"] == email_test
    assert "password" not in data_post
    assert "password_hash" not in data_post
    assert password_test not in response_post.text


def test_register_duplicate_email(client):
    email_test = "test@testmail.com"
    password_test = "TestPassword"
    response_post = client.post(
        "/auth/register", json={"email": email_test, "password": password_test}
    )
    assert response_post.status_code == 201
    response_duplicate = client.post(
        "/auth/register", json={"email": email_test, "password": password_test}
    )
    assert response_duplicate.status_code == 409
    assert response_duplicate.json()["detail"] == "El email ya está registrado"
    response_upper = client.post(
        "/auth/register", json={"email": email_test.upper(), "password": password_test}
    )
    assert response_upper.status_code == 409
    assert response_upper.json()["detail"] == "El email ya está registrado"


def test_register_short_password(client):
    email_test = "test@testmail.com"
    password_short_test = "TPd"
    response_post = client.post(
        "/auth/register", json={"email": email_test, "password": password_short_test}
    )
    assert response_post.status_code == 422
    errors = response_post.json()["detail"]
    assert errors[0]["loc"][-1] == "password"


def test_login_success(client):
    email_test = "test@testmail.com"
    password_test = "StrongPasswrd"
    response_post = client.post(
        "/auth/register", json={"email": email_test, "password": password_test}
    )
    assert response_post.status_code == 201
    response_login_post = client.post(
        "/auth/login", data={"username": email_test, "password": password_test}
    )
    assert response_login_post.status_code == 200
    data_post = response_login_post.json()
    assert data_post["token_type"] == "bearer"
    assert "access_token" in data_post


def test_login_wrong_password(client):
    email_test = "test@testmail.com"
    password_test = "StrongPassword"
    wrong_password = "FakePassword"
    response_post = client.post(
        "/auth/register", json={"email": email_test, "password": password_test}
    )
    assert response_post.status_code == 201
    response_login_post = client.post(
        "/auth/login", data={"username": email_test, "password": wrong_password}
    )
    assert response_login_post.status_code == 401
    data_post = response_login_post.json()
    assert data_post["detail"] == "Credenciales incorrectas"


def test_login_unknown_email(client):
    email_test = "test@testmail.com"
    password_test = "StrongPassword"
    response_login_post = client.post(
        "/auth/login", data={"username": email_test, "password": password_test}
    )
    assert response_login_post.status_code == 401
    data_post = response_login_post.json()
    assert data_post["detail"] == "Credenciales incorrectas"


def test_applications_require_token(client):
    response = client.get("/applications")
    assert response.status_code == 401


def test_token_without_exp_is_rejected(auth_client):
    token = jwt.encode({"sub": "1"}, SECRET_KEY, algorithm=ALGORITHM)
    response = auth_client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401
