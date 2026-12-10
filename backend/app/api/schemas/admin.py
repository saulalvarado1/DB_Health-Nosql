from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class AuditLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    actor_user_id: UUID | None
    actor_email: str | None
    client_ip: str | None
    channel: str | None
    browser: str | None
    device: str | None
    result: str | None
    action: str
    resource_type: str
    resource_id: str | None
    details: dict[str, Any] | None
    created_at: datetime


class PageUsageResponse(BaseModel):
    page: str
    visits: int


class UsageSummaryResponse(BaseModel):
    start: datetime
    end: datetime
    users_logged_in: int
    failed_logins: int
    pages: list[PageUsageResponse]


class AccountActivityResponse(BaseModel):
    id: UUID
    email: str
    created_at: datetime
    last_login: datetime | None
    login_count: int
