from __future__ import annotations

from datetime import date, timedelta

from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import get_settings


def _seed_book_and_member(
    client: TestClient,
    headers: dict[str, str],
    *,
    copies: int = 2,
    tag: str = "default",
    member_email: str = "aarav-borrow@test.edu",
    isbn: str = "9781449355739",
) -> tuple[int, int]:
    cat_id = client.post(
        "/api/v1/categories",
        headers=headers,
        json={"name": f"BorrowCat-{tag}", "description": "d"},
    ).json()["id"]
    book_id = client.post(
        "/api/v1/books",
        headers=headers,
        json={
            "title": f"Book-{tag}",
            "author": "Mark",
            "isbn": isbn,
            "category_id": cat_id,
            "total_copies": copies,
        },
    ).json()["id"]
    member_id = client.post(
        "/api/v1/members",
        headers=headers,
        json={"name": f"Member-{tag}", "email": member_email},
    ).json()["id"]
    return book_id, member_id


def test_issue_return_and_duplicate_rules(
    client: TestClient, admin_headers: dict[str, str], librarian_headers: dict[str, str]
) -> None:
    book_id, member_id = _seed_book_and_member(client, admin_headers)

    issue = client.post(
        "/api/v1/borrow/issue",
        headers=librarian_headers,
        json={"book_id": book_id, "member_id": member_id},
    )
    assert issue.status_code == 201
    body = issue.json()
    record_id = body["id"]
    assert body["status"] == "BORROWED"
    assert body["issued_by_username"] == "librarian"
    issue_date = date.fromisoformat(body["issue_date"])
    due_date = date.fromisoformat(body["due_date"])
    assert due_date == issue_date + timedelta(days=get_settings().borrow_duration_days)

    book_after = client.get(f"/api/v1/books/{book_id}", headers=admin_headers).json()
    assert book_after["available_copies"] == 1

    dup_book = client.post(
        "/api/v1/borrow/issue",
        headers=librarian_headers,
        json={"book_id": book_id, "member_id": member_id},
    )
    assert dup_book.status_code == 400
    assert dup_book.json()["error_code"] == "DUPLICATE_ACTIVE_BORROW"

    ret = client.post(f"/api/v1/borrow/return/{record_id}", headers=librarian_headers)
    assert ret.status_code == 200
    assert ret.json()["fine_amount"] == "0.00"
    assert ret.json()["status"] == "RETURNED"

    book_after_return = client.get(
        f"/api/v1/books/{book_id}", headers=admin_headers
    ).json()
    assert book_after_return["available_copies"] == 2

    again = client.post(
        f"/api/v1/borrow/return/{record_id}", headers=librarian_headers
    )
    assert again.status_code == 400
    assert again.json()["error_code"] == "ALREADY_RETURNED"
    assert (
        client.get(f"/api/v1/books/{book_id}", headers=admin_headers).json()[
            "available_copies"
        ]
        == 2
    )


def test_issue_unavailable_and_inactive_member(
    client: TestClient, admin_headers: dict[str, str], librarian_headers: dict[str, str]
) -> None:
    book_id, _ = _seed_book_and_member(client, admin_headers, copies=1)
    inactive_id = client.post(
        "/api/v1/members",
        headers=admin_headers,
        json={"name": "Inactive", "email": "inactive@test.edu"},
    ).json()["id"]
    client.patch(
        f"/api/v1/members/{inactive_id}/status",
        headers=admin_headers,
        json={"is_active": False},
    ).raise_for_status()

    inactive_issue = client.post(
        "/api/v1/borrow/issue",
        headers=librarian_headers,
        json={"book_id": book_id, "member_id": inactive_id},
    )
    assert inactive_issue.status_code == 400
    assert inactive_issue.json()["error_code"] == "MEMBER_INACTIVE"

    active_id = client.post(
        "/api/v1/members",
        headers=admin_headers,
        json={"name": "Active", "email": "active@test.edu"},
    ).json()["id"]
    client.post(
        "/api/v1/borrow/issue",
        headers=librarian_headers,
        json={"book_id": book_id, "member_id": active_id},
    ).raise_for_status()
    other_id = client.post(
        "/api/v1/members",
        headers=admin_headers,
        json={"name": "Waiting", "email": "waiting@test.edu"},
    ).json()["id"]
    no_stock = client.post(
        "/api/v1/borrow/issue",
        headers=librarian_headers,
        json={"book_id": book_id, "member_id": other_id},
    )
    assert no_stock.status_code == 400
    assert no_stock.json()["error_code"] == "BOOK_UNAVAILABLE"


def test_max_borrows_and_member_history(
    client: TestClient, admin_headers: dict[str, str], librarian_headers: dict[str, str]
) -> None:
    member_id = client.post(
        "/api/v1/members",
        headers=admin_headers,
        json={"name": "Heavy", "email": "heavy@test.edu"},
    ).json()["id"]
    settings = get_settings()
    isbns = [
        "9781449355739",
        "9781449373320",
        "9780132350884",
        "9780262046305",
        "9780451524935",
        "9780061120084",
    ]
    for i in range(settings.max_borrows_per_member):
        book_id, _ = _seed_book_and_member(
            client,
            admin_headers,
            copies=1,
            tag=f"max-{i}",
            isbn=isbns[i % len(isbns)],
            member_email=f"discard-{i}@test.edu",
        )
        client.post(
            "/api/v1/borrow/issue",
            headers=librarian_headers,
            json={"book_id": book_id, "member_id": member_id},
        ).raise_for_status()

    extra_book, _ = _seed_book_and_member(
        client,
        admin_headers,
        copies=1,
        tag="extra",
        isbn="9780553380163",
        member_email="discard-extra@test.edu",
    )
    over = client.post(
        "/api/v1/borrow/issue",
        headers=librarian_headers,
        json={"book_id": extra_book, "member_id": member_id},
    )
    assert over.status_code == 400
    assert over.json()["error_code"] == "MAX_BORROWS_EXCEEDED"

    history = client.get(
        f"/api/v1/members/{member_id}/borrows", headers=admin_headers
    )
    assert history.status_code == 200
    assert history.json()["total"] == settings.max_borrows_per_member


def test_overdue_fine_on_return(
    client: TestClient,
    admin_headers: dict[str, str],
    librarian_headers: dict[str, str],
    db_session: Session,
) -> None:
    book_id, member_id = _seed_book_and_member(client, admin_headers, copies=1)
    issue = client.post(
        "/api/v1/borrow/issue",
        headers=librarian_headers,
        json={"book_id": book_id, "member_id": member_id},
    ).json()
    record_id = issue["id"]
    issue_backdate = date.today() - timedelta(days=20)
    past_due = date.today() - timedelta(days=3)
    db_session.execute(
        text(
            "UPDATE borrow_records SET issue_date = :issue, due_date = :due "
            "WHERE id = :id"
        ),
        {"issue": issue_backdate, "due": past_due, "id": record_id},
    )
    db_session.commit()

    ret = client.post(f"/api/v1/borrow/return/{record_id}", headers=librarian_headers)
    assert ret.status_code == 200
    assert ret.json()["fine_amount"] == "15.00"