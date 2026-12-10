"""Reconstruye la actividad anterior a la bitácora a partir de fechas ya guardadas.

La tabla audit_logs empezó vacía; lo ocurrido antes solo puede inferirse de las fechas
de creación de cuentas, instancias, muestras y alertas. No hay inicios de sesión, IP,
navegador ni pantallas visitadas para ese período, y las instancias eliminadas no dejan
rastro. Nunca se exponen URI ni credenciales: solo nombre y motor de la instancia.
"""

from datetime import datetime
from typing import Any

from sqlalchemy import ColumnElement, String, cast, func, literal, select, union_all
from sqlalchemy.orm import Session

from app.infrastructure.persistence.models import (
    Alert,
    AuditLog,
    MetricSample,
    MonitoredDatabase,
    User,
)

ACCOUNT_LIMIT = 500


def _before(column: Any, cutoff: datetime | None) -> ColumnElement[bool]:
    return column < cutoff if cutoff is not None else literal(True)


class LegacyActivityService:
    def __init__(self, session: Session) -> None:
        self._session = session

    def audit_start(self) -> datetime | None:
        """Primer evento de la bitácora: todo lo anterior es actividad reconstruida."""
        return self._session.scalar(select(func.min(AuditLog.created_at)))

    def events(
        self,
        *,
        cutoff: datetime | None,
        limit: int,
        offset: int,
        email: str | None = None,
    ) -> list[dict[str, Any]]:
        registered = select(
            literal("account.registered").label("kind"),
            User.created_at.label("occurred_at"),
            User.id.label("actor_user_id"),
            cast(literal(None), String).label("resource_name"),
            cast(literal(None), String).label("engine_id"),
            cast(literal(None), String).label("detail"),
        ).where(_before(User.created_at, cutoff))
        databases = select(
            literal("database.added").label("kind"),
            MonitoredDatabase.created_at.label("occurred_at"),
            MonitoredDatabase.owner_id.label("actor_user_id"),
            MonitoredDatabase.name.label("resource_name"),
            MonitoredDatabase.engine_id.label("engine_id"),
            cast(literal(None), String).label("detail"),
        ).where(_before(MonitoredDatabase.created_at, cutoff))
        alerts = (
            select(
                literal("alert.opened").label("kind"),
                Alert.created_at.label("occurred_at"),
                MonitoredDatabase.owner_id.label("actor_user_id"),
                MonitoredDatabase.name.label("resource_name"),
                MonitoredDatabase.engine_id.label("engine_id"),
                Alert.severity.label("detail"),
            )
            .select_from(Alert)
            .join(MonitoredDatabase, Alert.monitored_database_id == MonitoredDatabase.id)
            .where(_before(Alert.created_at, cutoff))
        )
        combined = union_all(registered, databases, alerts).subquery()
        statement = (
            select(combined, User.email.label("actor_email"))
            .join(User, User.id == combined.c.actor_user_id)
            .order_by(combined.c.occurred_at.desc(), combined.c.kind)
            .limit(limit)
            .offset(offset)
        )
        if email:
            statement = statement.where(User.email.icontains(email.strip(), autoescape=True))
        return [dict(row) for row in self._session.execute(statement).mappings()]

    def accounts(self, *, cutoff: datetime | None) -> list[dict[str, Any]]:
        databases = (
            select(
                MonitoredDatabase.owner_id.label("owner_id"),
                func.count().label("databases_added"),
                func.min(MonitoredDatabase.created_at).label("first_database_at"),
                func.max(MonitoredDatabase.created_at).label("last_database_at"),
            )
            .where(_before(MonitoredDatabase.created_at, cutoff))
            .group_by(MonitoredDatabase.owner_id)
            .subquery()
        )
        samples = (
            select(
                MonitoredDatabase.owner_id.label("owner_id"),
                func.count().label("samples_collected"),
                func.max(MetricSample.collected_at).label("last_sample_at"),
            )
            .select_from(MetricSample)
            .join(MonitoredDatabase, MetricSample.monitored_database_id == MonitoredDatabase.id)
            .where(_before(MetricSample.collected_at, cutoff))
            .group_by(MonitoredDatabase.owner_id)
            .subquery()
        )
        alerts = (
            select(
                MonitoredDatabase.owner_id.label("owner_id"),
                func.count().label("alerts_opened"),
            )
            .select_from(Alert)
            .join(MonitoredDatabase, Alert.monitored_database_id == MonitoredDatabase.id)
            .where(_before(Alert.created_at, cutoff))
            .group_by(MonitoredDatabase.owner_id)
            .subquery()
        )
        statement = (
            select(
                User.id,
                User.email,
                User.created_at,
                func.coalesce(databases.c.databases_added, 0).label("databases_added"),
                databases.c.first_database_at,
                databases.c.last_database_at,
                func.coalesce(samples.c.samples_collected, 0).label("samples_collected"),
                samples.c.last_sample_at,
                func.coalesce(alerts.c.alerts_opened, 0).label("alerts_opened"),
            )
            .outerjoin(databases, databases.c.owner_id == User.id)
            .outerjoin(samples, samples.c.owner_id == User.id)
            .outerjoin(alerts, alerts.c.owner_id == User.id)
            .where(_before(User.created_at, cutoff))
            .order_by(User.created_at, User.email)
            .limit(ACCOUNT_LIMIT)
        )
        return [dict(row) for row in self._session.execute(statement).mappings()]
