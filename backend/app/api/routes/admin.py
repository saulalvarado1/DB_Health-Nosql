from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_admin, get_session
from app.api.schemas.admin import (
    AccountActivityResponse,
    AuditLogResponse,
    LegacyActivityResponse,
    UsageSummaryResponse,
)
from app.infrastructure.persistence.models import AuditLog, User
from app.services.audit import AuditLogService
from app.services.legacy_activity import LegacyActivityService

router = APIRouter(prefix="/admin")


def audit_log_response(audit_entry: AuditLog) -> AuditLogResponse:
    return AuditLogResponse(
        id=audit_entry.id,
        actor_user_id=audit_entry.actor_user_id,
        actor_email=audit_entry.actor_user.email if audit_entry.actor_user else None,
        action=audit_entry.action,
        client_ip=audit_entry.client_ip,
        channel=audit_entry.channel,
        device=audit_entry.device,
        browser=audit_entry.browser,
        result=audit_entry.result,
        resource_type=audit_entry.resource_type,
        resource_id=audit_entry.resource_id,
        details=audit_entry.details,
        created_at=audit_entry.created_at,
    )


@router.get("/audit-logs", response_model=list[AuditLogResponse])
def list_audit_logs(
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    action: str | None = Query(default=None, max_length=80),
    channel: str | None = Query(default=None, max_length=16),
    result: str | None = Query(default=None, max_length=16),
    actor_id: UUID | None = None,
    actor_email: str | None = Query(default=None, max_length=320),
    _: User = Depends(get_current_admin),
    session: Session = Depends(get_session),
) -> list[AuditLogResponse]:
    entries = AuditLogService(session).list_global(
        limit=limit,
        offset=offset,
        action=action,
        channel=channel,
        result=result,
        actor_email=actor_email,
        actor_id=actor_id,
    )
    return [audit_log_response(entry) for entry in entries]


@router.get("/usage-summary", response_model=UsageSummaryResponse)
def usage_summary(
    period: Literal["today", "7d", "30d"] = "7d",
    _: User = Depends(get_current_admin),
    session: Session = Depends(get_session),
):
    return AuditLogService(session).usage_summary({"today": 1, "7d": 7, "30d": 30}[period])


@router.get("/accounts", response_model=list[AccountActivityResponse])
def account_activity(
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    actor_email: str | None = Query(default=None, max_length=320),
    _: User = Depends(get_current_admin),
    session: Session = Depends(get_session),
):
    return AuditLogService(session).accounts(limit=limit, offset=offset, email=actor_email)


@router.get("/legacy-activity", response_model=LegacyActivityResponse)
def legacy_activity(
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    actor_email: str | None = Query(default=None, max_length=320),
    _: User = Depends(get_current_admin),
    session: Session = Depends(get_session),
):
    """Actividad anterior a la bitácora, reconstruida desde fechas de otras tablas."""
    service = LegacyActivityService(session)
    cutoff = service.audit_start()
    return {
        "audit_started_at": cutoff,
        "accounts": service.accounts(cutoff=cutoff) if offset == 0 else [],
        "events": service.events(cutoff=cutoff, limit=limit, offset=offset, email=actor_email),
    }
