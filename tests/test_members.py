from __future__ import annotations

from fastapi.testclient import TestClient


def test_member_registration_and_duplicate_email(
    client: TestClient, admin_headers: dict[str, str]
) -> None:
    r1 = client.post(
        "/api/v1/members",
        headers=admin_headers,
        json={"name": "Aarav", "email": "aarav@test.edu", "phone": "111"},
    )
    assert r1.status_code == 201

    r2 = client.post(
        "/api/v1/members",
        headers=admin_headers,
        json={"name": "Other", "email": "aarav@test.edu"},
    )
    assert r2.status_code == 409

    r3 = client.post(
        "/api/v1/members",
        headers=admin_headers,
        json={"name": "No Email One"},
    )
    r4 = client.post(
        "/api/v1/members",
        headers=admin_headers,
        json={"name": "No Email Two"},
    )
    assert r3.status_code == r4.status_code == 201


def test_member_deactivate_with_active_borrow(
    client: TestClient, admin_headers: dict[str, str], librarian_headers: dict[str, str]
) -> None:
    cat_id = client.post(
        "/api/v1/categories",
        headers=admin_headers,
        json={"name": "MembersCat", "description": "d"},
    ).json()["id"]
    book_id = client.post(
        "/api/v1/books",
        headers=admin_headers,
        json={
            "title": "T",
            "author": "A",
            "isbn": "9780553380163",
            "category_id": cat_id,
            "total_copies": 1,
        },
    ).json()["id"]
    member_id = client.post(
        "/api/v1/members",
        headers=admin_headers,
        json={"name": "Diya", "email": "diya@test.edu"},
    ).json()["id"]

    client.post(
        "/api/v1/borrow/issue",
        headers=librarian_headers,
        json={"book_id": book_id, "member_id": member_id},
    ).raise_for_status()

    blocked = client.patch(
        f"/api/v1/members/{member_id}/status",
        headers=admin_headers,
        json={"is_active": False},
    )
    assert blocked.status_code == 400
    assert blocked.json()["error_code"] == "MEMBER_HAS_ACTIVE_BORROWS"