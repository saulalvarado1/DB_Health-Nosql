"""Pruebas de regresión para la eliminación eficiente de instancias monitoreadas."""

from datetime import UTC, datetime

from sqlalchemy import create_engine, event, select
from sqlalchemy.orm import sessionmaker

from app.core.secrets import CredentialsCipher
from app.infrastructure.persistence.models import (
    Alert,
    Base,
    DatabaseEngine,
    DatabaseThresholdProfile,
    HealthAssessment,
    MetricDefinition,
    MetricSample,
    MetricValue,
    MonitoredDatabase,
    MonitoringSchedule,
    ThresholdProfile,
    ThresholdRule,
    User,
)
from app.services.database_registry import DatabaseRegistryService


def test_delete_database_uses_passive_cascades_with_samples_and_alerts() -> None:
    engine = create_engine("sqlite:///:memory:")

    @event.listens_for(engine, "connect")
    def _enable_sqlite_foreign_keys(dbapi_connection: object, _record: object) -> None:
        cursor = dbapi_connection.cursor()  # type: ignore[attr-defined]
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine)
    cipher = CredentialsCipher(encryption_key="MDEyMzQ1Njc4OTAxMjM0NTY3ODkwMTIzNDU2Nzg5MDE=")

    with session_factory() as session:
        user = User(email="owner@example.com", password_hash="hash", is_active=True)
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
            name="Redis Prod",
            connection_uri_encrypted=cipher.encrypt("redis://10.0.0.5:6379/0"),
        )
        session.add(database)
        session.flush()

        schedule = MonitoringSchedule(monitored_database_id=database.id, interval_seconds=30)
        profile = ThresholdProfile(
            owner_id=user.id, engine_id="redis", name="Custom", is_default=False
        )
        session.add_all([schedule, profile])
        session.flush()

        rule = ThresholdRule(
            profile_id=profile.id,
            metric_definition_id=metric.id,
            warning_value=70,
            critical_value=90,
        )
        assignment = DatabaseThresholdProfile(
            monitored_database_id=database.id,
            threshold_profile_id=profile.id,
        )
        sample = MetricSample(
            monitored_database_id=database.id,
            collected_at=datetime.now(UTC),
            collection_succeeded=True,
        )
        session.add_all([rule, assignment, sample])
        session.flush()

        value = MetricValue(
            sample_id=sample.id, metric_definition_id=metric.id, numeric_value=82
        )
        assessment = HealthAssessment(
            sample_id=sample.id,
            score=75,
            status="warning",
            evaluated_at=datetime.now(UTC),
        )
        alert = Alert(
            monitored_database_id=database.id,
            sample_id=sample.id,
            threshold_rule_id=rule.id,
            deduplication_key="memory_usage_percent",
            severity="warning",
            status="open",
            message="Uso de memoria elevado",
        )
        session.add_all([value, assessment, alert])
        session.commit()
        database_id = database.id
        owner_id = user.id

    executed_sql: list[str] = []

    @event.listens_for(engine, "before_cursor_execute")
    def _capture_sql(
        _conn: object,
        _cursor: object,
        statement: str,
        _params: object,
        _context: object,
        _executemany: bool,
    ) -> None:
        executed_sql.append(statement)

    with session_factory() as session:
        DatabaseRegistryService(session, cipher).delete(
            database_id=database_id, owner_id=owner_id
        )

    assert not any("FROM metric_samples" in stmt for stmt in executed_sql)
    assert not any("DELETE FROM metric_samples" in stmt for stmt in executed_sql)

    with session_factory() as session:
        assert session.scalar(select(MonitoredDatabase)) is None
        assert session.scalar(select(MetricSample)) is None
        assert session.scalar(select(MetricValue)) is None
        assert session.scalar(select(HealthAssessment)) is None
        assert session.scalar(select(Alert)) is None
        assert session.scalar(select(ThresholdProfile)) is None
