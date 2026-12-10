from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.core.time import to_peru_time
from app.infrastructure.persistence.models import AuditLog, User

LOGIN_ACTIONS = ("auth.login", "auth.google_login")


def record_audit(
    session: Session,
    *,
    actor_user_id: UUID | None,
    action: str,
    resource_type: str,
    resource_id: str | None = None,
    details: dict[str, Any] | None = None,
    result: str = "success",
) -> AuditLog:
    """Registra una acción sin almacenar credenciales, tokens ni URI."""
    entry = AuditLog(
        actor_user_id=actor_user_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        details=details,
        result=result,
        **session.info.get("audit_origin", {}),
    )
    session.add(entry)
    return entry


class AuditLogService:
    def __init__(self, session: Session) -> None:
        self._session = session

    def accounts(self, *, limit: int, offset: int, email: str | None):
        logins = (
            select(
                AuditLog.actor_user_id,
                func.max(AuditLog.created_at).label("last_login"),
                func.count().label("login_count"),
            )
            .where(
                AuditLog.action.in_(LOGIN_ACTIONS),
                AuditLog.actor_user_id.is_not(None),
                AuditLog.result.is_distinct_from("failure"),
            )
            .group_by(AuditLog.actor_user_id)
            .subquery()
        )
        statement = (
            select(
                User.id,
                User.email,
                User.created_at,
                logins.c.last_login,
                func.coalesce(logins.c.login_count, 0).label("login_count"),
            )
            .outerjoin(logins, logins.c.actor_user_id == User.id)
            .order_by(User.email)
            .limit(limit)
            .offset(offset)
        )
        if email:
            statement = statement.where(User.email.icontains(email.strip(), autoescape=True))
        return self._session.execute(statement).mappings().all()

    def usage_summary(self, days: int, *, now: datetime | None = None):
        end = to_peru_time(now)
        start = end.replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=days - 1)
        window = (
            AuditLog.created_at >= start.astimezone(UTC),
            AuditLog.created_at <= end.astimezone(UTC),
        )
        users, failures = self._session.execute(
            select(
                func.count(func.distinct(AuditLog.actor_user_id)).filter(
                    AuditLog.result.is_distinct_from("failure")
                ),
                func.count().filter(AuditLog.result == "failure"),
            ).where(*window, AuditLog.action.in_(LOGIN_ACTIONS))
        ).one()
        visits = func.count().label("visits")
        pages = (
            self._session.execute(
                select(AuditLog.resource_id.label("page"), visits)
                .where(
                    *window,
                    AuditLog.action == "page.view",
                    AuditLog.resource_id.is_not(None),
                    AuditLog.actor_user_id.is_not(None),
                    AuditLog.result == "success",
                )
                .group_by(AuditLog.resource_id)
                .order_by(visits.desc(), AuditLog.resource_id)
            )
            .mappings()
            .all()
        )
        return {
            "start": start,
            "end": end,
            "users_logged_in": users,
            "failed_logins": failures,
            "pages": pages,
        }

    def list_global(
        self,
        *,
        limit: int = 100,
        offset: int = 0,
        action: str | None = None,
        actor_email: str | None = None,
        actor_id: UUID | None = None,
        channel: str | None = None,
        result: str | None = None,
    ) -> list[AuditLog]:
        statement = (
            select(AuditLog)
            .options(joinedload(AuditLog.actor_user))
            .order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
            .limit(limit)
            .offset(offset)
        )
        if actor_id is not None:
            statement = statement.where(AuditLog.actor_user_id == actor_id)
        if action:
            statement = statement.where(AuditLog.action == action)
        if channel:
            statement = statement.where(AuditLog.channel == channel)
        if result:
            statement = statement.where(AuditLog.result == result)
        if actor_email:
            statement = statement.join(AuditLog.actor_user).where(
                User.email.icontains(actor_email.strip(), autoescape=True)
            )
        return list(self._session.scalars(statement).all())
