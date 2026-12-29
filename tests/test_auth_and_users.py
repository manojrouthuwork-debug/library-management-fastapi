from __future__ import annotations

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session


def test_books_requires_auth(client: TestClient) -> None:
    assert client.get("/api/v1/books").status_code == 401


def test_login_json_and_oauth2_token(client: TestClient) -> None:
    r_json = client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": "AdminPass123!"},
    )
    assert r_json.status_code == 200
    assert "password_hash" not in r_json.text
    assert r_json.json()["access_token"]

    r_form = client.post(
        "/api/v1/auth/token",
        data={"username": "librarian", "password": "LibPass123!"},
    )
    assert r_form.status_code == 200
    assert r_form.json()["token_type"] == "bearer"


def test_invalid_credentials_same_message(client: TestClient) -> None:
    r1 = client.post(
        "/api/v1/auth/login",
        json={"username": "nouser", "password": "bad"},
    )
    r2 = client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": "bad"},
    )
    assert r1.status_code == r2.status_code == 401
    assert r1.json()["message"] == r2.json()["message"]
    assert r1.json()["error_code"] == "INVALID_CREDENTIALS"


def test_librarian_forbidden_on_users(
    client: TestClient, librarian_headers: dict[str, str]
) -> None:
    assert (
        client.get("/api/v1/users", headers=librarian_headers).status_code == 403
    )
    assert (
        client.post(
            "/api/v1/users",
            headers=librarian_headers,
            json={
                "username": "x",
                "email": "x@test.edu",
                "password": "LongPass123!",
                "role": "LIBRARIAN",
            },
        ).status_code
        == 403
    )


def test_admin_user_management(
    client: TestClient, admin_headers: dict[str, str]
) -> None:
    create = client.post(
        "/api/v1/users",
        headers=admin_headers,
        json={
            "username": "new_lib",
            "email": "new_lib@test.edu",
            "password": "LongPass123!",
            "role": "LIBRARIAN",
        },
    )
    assert create.status_code == 201

    dup = client.post(
        "/api/v1/users",
        headers=admin_headers,
        json={
            "username": "new_lib",
            "email": "dup@test.edu",
            "password": "LongPass123!",
            "role": "LIBRARIAN",
        },
    )
    assert dup.status_code == 409

    me = client.get("/api/v1/auth/me", headers=admin_headers)
    admin_id = me.json()["id"]
    self_deactivate = client.patch(
        f"/api/v1/users/{admin_id}/status",
        headers=admin_headers,
        json={"is_active": False},
    )
    assert self_deactivate.status_code == 400
    assert self_deactivate.json()["error_code"] == "CANNOT_DEACTIVATE_SELF"


def test_inactive_user_token_rejected(
    client: TestClient, db_session: Session, admin_headers: dict[str, str]
) -> None:
    create = client.post(
        "/api/v1/users",
        headers=admin_headers,
        json={
            "username": "temp_lib",
            "email": "temp_lib@test.edu",
            "password": "LongPass123!",
            "role": "LIBRARIAN",
        },
    )
    user_id = create.json()["id"]
    login = client.post(
        "/api/v1/auth/login",
        json={"username": "temp_lib", "password": "LongPass123!"},
    )
    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    deactivate = client.patch(
        f"/api/v1/users/{user_id}/status",
        headers=admin_headers,
        json={"is_active": False},
    )
    assert deactivate.status_code == 200

    assert client.get("/api/v1/books", headers=headers).status_code == 401

    login_inactive = client.post(
        "/api/v1/auth/login",
        json={"username": "temp_lib", "password": "LongPass123!"},
    )
    assert login_inactive.status_code == 401
    assert login_inactive.json()["error_code"] == "USER_INACTIVE"