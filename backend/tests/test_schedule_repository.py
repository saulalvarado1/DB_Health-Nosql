from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy.dialects import postgresql
from sqlalchemy.sql import Select

from app.infrastructure.repositories.schedules import MonitoringScheduleRepository


class CapturingSession:
    def __init__(self) -> None:
        self.statement: Select | None = None

    def scalar(self, statement: Select) -> None:
        self.statement = statement


def test_get_claimed_eager_loads_database_owner() -> None:
    """El worker necesita owner.is_admin para decidir el uso de tokens globales."""
    session = CapturingSession()

    MonitoringScheduleRepository(session).get_claimed(  # type: ignore[arg-type]
        uuid4(), "worker-1", datetime.now(UTC)
    )

    assert session.statement is not None
    sql = str(session.statement.compile(dialect=postgresql.dialect()))
    assert "JOIN monitored_databases" in sql
    assert "JOIN users" in sql
