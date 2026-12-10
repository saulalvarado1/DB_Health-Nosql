from datetime import UTC, datetime

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api import dependencies
from app.core.database import Base
from app.core.security import create_access_token
from app.infrastructure.persistence.models import (
    Alert,
    AuditLog,
    DatabaseEngine,
    MetricSample,
    MonitoredDatabase,
    User,
)
from app.main import create_application

BASE = "/api/v1/admin/legacy-activity"


def at(month: int, day: int) -> datetime:
    return datetime(2026, month, day, 12, 0, tzinfo=UTC)


def build_client(monkeypatch, *, with_audit: bool = True):
    engine = create_engine(
        "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
    )
    Base.metadata.create_all(engine)
    sessions = sessionmaker(engine)
    monkeypatch.setattr(dependencies, "SessionLocal", sessions)
    with sessions() as session:
        session.add(DatabaseEngine(id="mongodb", display_name="MongoDB"))
        admin = User(
            email="admin@example.com", password_hash="unused", is_admin=True, created_at=at(10, 1)
        )
        old = User(email="anterior@example.com", password_hash="unused", created_at=at(11, 1))
        new = User(email="nuevo@example.com", password_hash="unused", created_at=at(12, 6))
        session.add_all([admin, old, new])
        session.flush()
        legacy_db = MonitoredDatabase(
            owner_id=old.id,
            engine_id="mongodb",
            name="ventas",
            connection_uri_encrypted="cifrado-secreto",
            created_at=at(11, 2),
        )
        recent_db = MonitoredDatabase(
            owner_id=old.id,
            engine_id="mongodb",
            name="reciente",
            connection_uri_encrypted="cifrado-secreto",
            created_at=at(12, 7),
        )
        session.add_all([legacy_db, recent_db])
        session.flush()
        sample = MetricSample(
            monitored_database_id=legacy_db.id, collected_at=at(11, 3), collection_succeeded=False
        )
        late_sample = MetricSample(
            monitored_database_id=legacy_db.id, collected_at=at(12, 8), collection_succeeded=True
        )
        session.add_all([sample, late_sample])
        session.flush()
        session.add(
            Alert(
                monitored_database_id=legacy_db.id,
                sample_id=sample.id,
                deduplication_key="connection-unavailable",
                severity="critical",
                message="Sin conexión",
                created_at=at(11, 3),
            )
        )
        if with_audit:
            session.add(
                AuditLog(
                    actor_user_id=admin.id,
                    action="auth.login",
                    resource_type="auth",
                    created_at=at(12, 5),
                )
            )
        session.commit()
        headers = {
            "admin": {"Authorization": f"Bearer {create_access_token(admin.id)}"},
            "member": {"Authorization": f"Bearer {create_access_token(old.id)}"},
        }
    return TestClient(create_application()), headers


def test_reconstructs_only_activity_before_audit_log(monkeypatch):
    client, headers = build_client(monkeypatch)

    response = client.get(BASE, headers=headers["admin"])

    assert response.status_code == 200
    body = response.json()
    assert body["audit_started_at"].startswith("2026-12-05")
    events = [(e["kind"], e["actor_email"], e["resource_name"]) for e in body["events"]]
    assert events == [
        ("alert.opened", "anterior@example.com", "ventas"),
        ("database.added", "anterior@example.com", "ventas"),
        ("account.registered", "anterior@example.com", None),
        ("account.registered", "admin@example.com", None),
    ]
    assert body["events"][0]["detail"] == "critical"
    accounts = {row["email"]: row for row in body["accounts"]}
    assert set(accounts) == {"admin@example.com", "anterior@example.com"}
    legacy = accounts["anterior@example.com"]
    assert legacy["databases_added"] == 1
    assert legacy["samples_collected"] == 1
    assert legacy["alerts_opened"] == 1
    assert legacy["last_sample_at"].startswith("2026-11-03")
    assert accounts["admin@example.com"]["databases_added"] == 0
    assert "cifrado-secreto" not in response.text


def test_filters_by_email_and_paginates(monkeypatch):
    client, headers = build_client(monkeypatch)

    filtered = client.get(BASE + "?actor_email=ADMIN", headers=headers["admin"]).json()
    assert [e["actor_email"] for e in filtered["events"]] == ["admin@example.com"]

    second_page = client.get(BASE + "?limit=2&offset=2", headers=headers["admin"]).json()
    assert [e["kind"] for e in second_page["events"]] == [
        "account.registered",
        "account.registered",
    ]
    assert second_page["accounts"] == []


def test_without_audit_log_everything_is_legacy(monkeypatch):
    client, headers = build_client(monkeypatch, with_audit=False)

    body = client.get(BASE, headers=headers["admin"]).json()

    assert body["audit_started_at"] is None
    assert len(body["accounts"]) == 3
    assert {e["resource_name"] for e in body["events"]} >= {"ventas", "reciente"}


def test_requires_admin(monkeypatch):
    client, headers = build_client(monkeypatch)

    assert client.get(BASE, headers=headers["member"]).status_code == 403
    assert client.get(BASE).status_code == 401
