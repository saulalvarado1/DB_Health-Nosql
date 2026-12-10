"""Pruebas de verificación de caída de base de datos y notificaciones a Telegram."""

from unittest.mock import MagicMock

import httpx
from pydantic import SecretStr
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.core.secrets import CredentialsCipher
from app.domain.errors import ConnectorUnavailableError
from app.domain.models import HealthStatus
from app.infrastructure.persistence.models import (
    Alert,
    Base,
    DatabaseEngine,
    DatabaseThresholdProfile,
    MetricDefinition,
    MetricSample,
    MonitoredDatabase,
    ThresholdProfile,
    ThresholdRule,
    User,
)
from app.services.monitoring import MonitoringService
from app.services.notifications import TelegramNotificationService


class ToggleableConnector:
    """Conector simulado para probar caída y recuperación de una instancia."""

    def __init__(self) -> None:
        self.fail_reason: str | None = None

    def collect_metrics(self, _connection_uri: str) -> dict[str, float]:
        if self.fail_reason is not None:
            raise ConnectorUnavailableError(self.fail_reason)
        return {"memory_usage_percent": 35.0}


def test_database_outage_and_recovery_dispatches_telegram_with_reason(
    monkeypatch: object,
) -> None:
    monkeypatch.setattr(settings, "telegram_bot_token", SecretStr("999:GLOBAL_BOT"))  # type: ignore[attr-defined]
    monkeypatch.setattr(settings, "allow_shared_telegram_bot", True)  # type: ignore[attr-defined]

    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine)
    cipher = CredentialsCipher(encryption_key="MDEyMzQ1Njc4OTAxMjM0NTY3ODkwMTIzNDU2Nzg5MDE=")

    connector = ToggleableConnector()
    registry = MagicMock()
    registry.get.return_value = connector

    mock_http = MagicMock(spec=httpx.Client)
    mock_http.post.return_value = MagicMock(status_code=200)
    notifier = TelegramNotificationService(cipher=cipher, http_client=mock_http)

    with session_factory() as session:
        user = User(email="ops@example.com", password_hash="hash", is_active=True)
        db_engine = DatabaseEngine(id="redis", display_name="Redis")
        metric = MetricDefinition(
            engine_id="redis",
            code="memory_usage_percent",
            display_name="Memoria",
            unit="%",
            alert_direction="above",
            is_enabled=True,
        )
        session.add_all([user, db_engine, metric])
        session.flush()

        database = MonitoredDatabase(
            owner_id=user.id,
            engine_id="redis",
            name="Redis Produccion",
            connection_uri_encrypted=cipher.encrypt("redis://10.0.0.10:6379/0"),
            telegram_notifications_enabled=True,
            telegram_chat_id="1883088968",
            notify_on_critical=True,
            notify_on_recovery=True,
        )
        session.add(database)
        session.flush()

        profile = ThresholdProfile(
            owner_id=user.id, engine_id="redis", name="Default", is_default=True
        )
        session.add(profile)
        session.flush()

        rule = ThresholdRule(
            profile_id=profile.id,
            metric_definition_id=metric.id,
            warning_value=75,
            critical_value=90,
        )
        assignment = DatabaseThresholdProfile(
            monitored_database_id=database.id,
            threshold_profile_id=profile.id,
        )
        session.add_all([rule, assignment])
        session.commit()
        database_id = database.id

    # 1. Simular caída de la base de datos
    connector.fail_reason = "Connection refused al conectar con Redis en 10.0.0.10:6379"
    with session_factory() as session:
        db = session.get(MonitoredDatabase, database_id)
        assert db is not None
        outage_result = MonitoringService(
            session, cipher, registry, notifier=notifier
        ).collect_once(db)

        assert outage_result.collection_succeeded is False
        assert outage_result.health_score == 0
        assert outage_result.health_status == HealthStatus.CRITICAL

        open_alert = session.scalar(select(Alert).where(Alert.monitored_database_id == database_id))
        assert open_alert is not None
        assert open_alert.deduplication_key == "connection-unavailable"
        assert open_alert.severity == "critical"
        assert "Connection refused" in open_alert.message

    assert mock_http.post.call_count == 1
    outage_payload = mock_http.post.call_args[1]["json"]
    assert outage_payload["chat_id"] == "1883088968"
    assert "ALERTA CRÍTICA" in outage_payload["text"]
    assert "Redis Produccion" in outage_payload["text"]
    assert "0/100" in outage_payload["text"]
    assert "Connection refused al conectar con Redis en 10.0.0.10:6379" in outage_payload["text"]

    # 2. Una segunda recolección fallida continua no debe duplicar la notificación
    with session_factory() as session:
        db = session.get(MonitoredDatabase, database_id)
        assert db is not None
        MonitoringService(session, cipher, registry, notifier=notifier).collect_once(db)

    assert mock_http.post.call_count == 1

    # 3. Simular recuperación de la base de datos
    connector.fail_reason = None
    with session_factory() as session:
        db = session.get(MonitoredDatabase, database_id)
        assert db is not None
        recovery_result = MonitoringService(
            session, cipher, registry, notifier=notifier
        ).collect_once(db)

        assert recovery_result.collection_succeeded is True
        assert recovery_result.health_score == 100
        assert recovery_result.health_status == HealthStatus.HEALTHY

        resolved_alert = session.scalar(
            select(Alert).where(Alert.monitored_database_id == database_id)
        )
        assert resolved_alert is not None
        assert resolved_alert.status == "resolved"
        assert len(session.scalars(select(MetricSample)).all()) == 3

    assert mock_http.post.call_count == 2
    recovery_payload = mock_http.post.call_args[1]["json"]
    assert "RECUPERACIÓN" in recovery_payload["text"]
    assert "100/100" in recovery_payload["text"]
