from __future__ import annotations

from fastapi.testclient import TestClient


def _create_category(client: TestClient, headers: dict[str, str], name: str = "CS") -> int:
    r = client.post(
        "/api/v1/categories",
        headers=headers,
        json={"name": name, "description": "Computer Science"},
    )
    assert r.status_code == 201
    return r.json()["id"]


def test_category_crud_and_duplicate(client: TestClient, admin_headers: dict[str, str]) -> None:
    cat_id = _create_category(client, admin_headers)

    dup = client.post(
        "/api/v1/categories",
        headers=admin_headers,
        json={"name": "CS", "description": "dup"},
    )
    assert dup.status_code == 409

    get_one = client.get(f"/api/v1/categories/{cat_id}", headers=admin_headers)
    assert get_one.status_code == 200

    listing = client.get("/api/v1/categories", headers=admin_headers)
    assert listing.status_code == 200
    assert listing.json()["total"] >= 1

    client.put(
        f"/api/v1/categories/{cat_id}",
        headers=admin_headers,
        json={"name": "Computer Science", "description": "updated"},
    ).raise_for_status()

    client.delete(f"/api/v1/categories/{cat_id}", headers=admin_headers).raise_for_status()


def test_book_create_normalize_isbn_and_duplicate(
    client: TestClient, admin_headers: dict[str, str]
) -> None:
    cat_id = _create_category(client, admin_headers, "Books")

    created = client.post(
        "/api/v1/books",
        headers=admin_headers,
        json={
            "title": "Python Programming",
            "author": "Mark Lutz",
            "isbn": "978-1-4493-5573-9",
            "category_id": cat_id,
            "total_copies": 5,
        },
    )
    assert created.status_code == 201
    body = created.json()
    assert body["isbn"] == "9781449355739"
    assert body["available_copies"] == 5
    assert body["borrowed_copies"] == 0

    dup = client.post(
        "/api/v1/books",
        headers=admin_headers,
        json={
            "title": "Other",
            "author": "Other",
            "isbn": "9781449355739",
            "category_id": cat_id,
            "total_copies": 1,
        },
    )
    assert dup.status_code == 409

    missing_cat = client.post(
        "/api/v1/books",
        headers=admin_headers,
        json={
            "title": "X",
            "author": "Y",
            "isbn": "9780132350884",
            "category_id": 99999,
            "total_copies": 1,
        },
    )
    assert missing_cat.status_code == 404


def test_book_total_copies_update_rules(
    client: TestClient, admin_headers: dict[str, str], librarian_headers: dict[str, str]
) -> None:
    cat_id = _create_category(client, admin_headers, "Inventory")
    book = client.post(
        "/api/v1/books",
        headers=admin_headers,
        json={
            "title": "Clean Code",
            "author": "Martin",
            "isbn": "9780132350884",
            "category_id": cat_id,
            "total_copies": 3,
        },
    )
    assert book.status_code == 201
    book_id = book.json()["id"]

    member = client.post(
        "/api/v1/members",
        headers=admin_headers,
        json={"name": "Borrower", "email": "b@test.edu", "phone": "1"},
    )
    member_id = member.json()["id"]

    issue = client.post(
        "/api/v1/borrow/issue",
        headers=librarian_headers,
        json={"book_id": book_id, "member_id": member_id},
    )
    assert issue.status_code == 201

    too_low = client.put(
        f"/api/v1/books/{book_id}",
        headers=admin_headers,
        json={
            "title": "Clean Code",
            "author": "Martin",
            "isbn": "9780132350884",
            "category_id": cat_id,
            "total_copies": 0,
        },
    )
    assert too_low.status_code == 400
    assert too_low.json()["error_code"] == "TOTAL_COPIES_BELOW_BORROWED"

    ok = client.put(
        f"/api/v1/books/{book_id}",
        headers=admin_headers,
        json={
            "title": "Clean Code",
            "author": "Martin",
            "isbn": "9780132350884",
            "category_id": cat_id,
            "total_copies": 5,
        },
    )
    assert ok.status_code == 200
    assert ok.json()["borrowed_copies"] == 1
    assert ok.json()["available_copies"] == 4


def test_category_in_use_and_book_with_borrows_cannot_delete(
    client: TestClient, admin_headers: dict[str, str], librarian_headers: dict[str, str]
) -> None:
    cat_id = _create_category(client, admin_headers, "Protected")
    book = client.post(
        "/api/v1/books",
        headers=admin_headers,
        json={
            "title": "Book",
            "author": "A",
            "isbn": "9780262046305",
            "category_id": cat_id,
            "total_copies": 1,
        },
    )
    book_id = book.json()["id"]
    member_id = client.post(
        "/api/v1/members",
        headers=admin_headers,
        json={"name": "M", "email": "m@test.edu"},
    ).json()["id"]
    client.post(
        "/api/v1/borrow/issue",
        headers=librarian_headers,
        json={"book_id": book_id, "member_id": member_id},
    ).raise_for_status()

    assert (
        client.delete(f"/api/v1/categories/{cat_id}", headers=admin_headers).status_code
        == 409
    )
    assert (
        client.delete(f"/api/v1/books/{book_id}", headers=admin_headers).status_code
        == 409
    )