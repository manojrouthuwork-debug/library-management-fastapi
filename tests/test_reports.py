from __future__ import annotations

from datetime import date, timedelta

from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session


def test_dashboard_empty_counts(
    client: TestClient, admin_headers: dict[str, str]
) -> None:
    # seed_staff creates users only; dashboard still meaningful before catalog setup
    dash = client.get("/api/v1/reports/dashboard", headers=admin_headers)
    assert dash.status_code == 200
    body = dash.json()
    assert body["total_recorded_fines"] == "0.00"
    assert body["overdue_records_count"] >= 0


def test_dashboard_and_most_borrowed_with_activity(
    client: TestClient, admin_headers: dict[str, str], librarian_headers: dict[str, str]
) -> None:
    cat_id = client.post(
        "/api/v1/categories",
        headers=admin_headers,
        json={"name": "ReportCat", "description": "d"},
    ).json()["id"]
    book_id = client.post(
        "/api/v1/books",
        headers=admin_headers,
        json={
            "title": "Report Book",
            "author": "Auth",
            "isbn": "9780061120084",
            "category_id": cat_id,
            "total_copies": 2,
        },
    ).json()["id"]
    member_id = client.post(
        "/api/v1/members",
        headers=admin_headers,
        json={"name": "RepMember", "email": "rep@test.edu"},
    ).json()["id"]
    issue = client.post(
        "/api/v1/borrow/issue",
        headers=librarian_headers,
        json={"book_id": book_id, "member_id": member_id},
    ).json()

    dash = client.get("/api/v1/reports/dashboard", headers=admin_headers).json()
    assert dash["borrowed_copies"] == 1
    assert dash["total_book_titles"] >= 1

    top = client.get(
        "/api/v1/reports/most-borrowed?limit=5", headers=admin_headers
    ).json()
    assert top["items"][0]["book_id"] == book_id
    assert top["items"][0]["borrow_count"] >= 1

    return_id = issue["id"]
    client.post(
        f"/api/v1/borrow/return/{return_id}", headers=librarian_headers
    ).raise_for_status()
    dash2 = client.get("/api/v1/reports/dashboard", headers=admin_headers).json()
    assert dash2["borrowed_copies"] == 0


def test_overdue_report_ordering(
    client: TestClient,
    admin_headers: dict[str, str],
    librarian_headers: dict[str, str],
    db_session: Session,
) -> None:
    cat_id = client.post(
        "/api/v1/categories",
        headers=admin_headers,
        json={"name": "OverdueCat", "description": "d"},
    ).json()["id"]
    book_id = client.post(
        "/api/v1/books",
        headers=admin_headers,
        json={
            "title": "Late Book",
            "author": "A",
            "isbn": "9783031410253",
            "category_id": cat_id,
            "total_copies": 1,
        },
    ).json()["id"]
    member_id = client.post(
        "/api/v1/members",
        headers=admin_headers,
        json={"name": "Late Member", "email": "late@test.edu"},
    ).json()["id"]
    record_id = client.post(
        "/api/v1/borrow/issue",
        headers=librarian_headers,
        json={"book_id": book_id, "member_id": member_id},
    ).json()["id"]

    issue_backdate = date.today() - timedelta(days=20)
    past_due = date.today() - timedelta(days=2)
    db_session.execute(
        text(
            "UPDATE borrow_records SET issue_date = :issue, due_date = :due "
            "WHERE id = :id"
        ),
        {"issue": issue_backdate, "due": past_due, "id": record_id},
    )
    db_session.commit()

    overdue = client.get("/api/v1/reports/overdue", headers=admin_headers).json()
    assert overdue["total"] >= 1
    item = overdue["items"][0]
    assert item["overdue_days"] >= 2
    assert item["estimated_fine"] != "0.00"