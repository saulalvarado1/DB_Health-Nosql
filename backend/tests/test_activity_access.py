from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api import dependencies
from app.core.security import create_access_token, hash_password
from app.infrastructure.persistence.models import AuditLog, User
from app.main import create_application
from app.services.audit import AuditLogService


def test_access_history_through_api(monkeypatch):
    engine = create_engine(
        "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
    )
    User.__table__.create(engine)
    AuditLog.__table__.create(engine)
    sessions = sessionmaker(engine)
    monkeypatch.setattr(dependencies, "SessionLocal", sessions)
    with sessions() as session:
        admin = User(email="admin@example.com", password_hash="unused", is_admin=True)
        member = User(email="usuario@example.com", password_hash=hash_password("test-password"))
        session.add_all([admin, member])
        session.commit()
        admin_headers = {"Authorization": f"Bearer {create_access_token(admin.id)}"}
    client = TestClient(create_application(), client=("192.0.2.1", 1234))
    base = "/api/v1"
    accounts = client.get(base + "/admin/accounts", headers=admin_headers).json()
    assert len(accounts) == 2
    assert all(row["last_login"] is None and row["login_count"] == 0 for row in accounts)

    headers = {
        "X-Monitor-Client": "web",
        "User-Agent": "Mozilla (iPhone) Mobile Safari/605",
        "X-Forwarded-For": "192.0.2.99",
    }
    credentials = {"email": "usuario@example.com", "password": "test-password"}
    assert (
        client.post(
            base + "/auth/login",
            json={**credentials, "password": "wrong-password"},
            headers=headers,
        ).status_code
        == 401
    )
    login = client.post(base + "/auth/login", json=credentials, headers=headers)
    headers["Authorization"] = "Bearer " + login.json()["access_token"]
    assert (
        client.post(
            base + "/auth/page-visits", headers=headers, json={"page": "dashboard"}
        ).status_code
        == 204
    )
    assert client.get(base + "/admin/accounts", headers=headers).status_code == 403
    assert client.get(base + "/admin/audit-logs", headers=headers).status_code == 403
    rows = client.get(
        base + "/admin/audit-logs?channel=web&action=auth.login", headers=admin_headers
    ).json()
    assert len(rows) == 2
    assert all(
        row["client_ip"] == "192.0.2.1" and row["device"] == "Móvil" and row["browser"] == "Safari"
        for row in rows
    )
    assert {row["result"]: row["actor_email"] for row in rows} == {
        "failure": None,
        "success": "usuario@example.com",
    }
    assert "test-password" not in str(rows)
    pages = client.get(base + "/admin/audit-logs?action=page.view", headers=admin_headers).json()
    assert [row["resource_id"] for row in pages] == ["dashboard"]
    accounts = client.get(
        base + "/admin/accounts?actor_email=usuario", headers=admin_headers
    ).json()
    assert len(accounts) == 1 and accounts[0]["login_count"] == 1 and accounts[0]["last_login"]
    member_id = accounts[0]["id"]
    timeline = client.get(
        base + "/admin/audit-logs", params={"actor_id": member_id}, headers=admin_headers
    ).json()
    assert timeline and all(row["actor_user_id"] == member_id for row in timeline)
    assert not any(row["actor_email"] is None for row in timeline)
    summary_url = base + "/admin/usage-summary"
    assert client.get(summary_url, headers=headers).status_code == 403
    assert client.get(summary_url + "?period=all", headers=admin_headers).status_code == 422
    summary = client.get(summary_url + "?period=7d", headers=admin_headers).json()
    assert (summary["users_logged_in"], summary["failed_logins"]) == (1, 1)
    assert summary["pages"] == [{"page": "dashboard", "visits": 1}]
    engine.dispose()


def test_summary_counts_calendar_days_in_peru_and_excludes_background_reads():
    engine = create_engine("sqlite://")
    User.__table__.create(engine)
    AuditLog.__table__.create(engine)
    sessions = sessionmaker(engine)
    midnight = datetime(2026, 12, 7, 5, tzinfo=UTC)
    now = midnight + timedelta(hours=1)
    with sessions() as session:
        member = User(email="member@example.com", password_hash="unused")
        session.add(member)
        session.flush()
        records = [
            (midnight, "auth.login", "success", None),
            (now, "auth.google_login", "success", None),
            (midnight, "page.view", "success", "alerts"),
            (midnight, "database.history", "success", None),
            (midnight - timedelta(seconds=1), "page.view", "success", "dashboard"),
            (midnight - timedelta(days=6), "page.view", "success", "dashboard"),
            (midnight - timedelta(days=7), "page.view", "success", "docs"),
            (midnight - timedelta(days=30), "page.view", "success", "docs"),
            (now + timedelta(seconds=1), "page.view", "success", "docs"),
        ]
        for at, action, result, page in records:
            session.add(
                AuditLog(
                    created_at=at,
                    action=action,
                    resource_type="test",
                    result=result,
                    actor_user_id=member.id,
                    resource_id=page,
                )
            )
        session.commit()
        service = AuditLogService(session)
        today = service.usage_summary(1, now=now)
        assert today["users_logged_in"] == 1 and today["failed_logins"] == 0
        assert today["pages"] == [{"page": "alerts", "visits": 1}]
        week = service.usage_summary(7, now=now)["pages"]
        assert week == [{"page": "dashboard", "visits": 2}, {"page": "alerts", "visits": 1}]
        assert service.usage_summary(30, now=now)["pages"] == [*week, {"page": "docs", "visits": 1}]
    engine.dispose()
