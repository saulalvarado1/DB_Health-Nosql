from typing import Literal

import httpx
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, get_session
from app.api.schemas.authentication import (
    AccessTokenResponse,
    GoogleLoginRequest,
    LoginRequest,
    RegisterRequest,
    UserResponse,
)
from app.core.config import settings
from app.core.security import create_access_token
from app.domain.commands import RegisterUserCommand
from app.domain.errors import AuthenticationError, ServiceUnavailableError
from app.infrastructure.persistence.models import User
from app.services.audit import record_audit
from app.services.authentication import AuthenticationService

router = APIRouter(prefix="/auth")


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(
    request: RegisterRequest,
    session: Session = Depends(get_session),
) -> UserResponse:
    user = AuthenticationService(session).register(
        RegisterUserCommand(email=str(request.email), password=request.password)
    )
    record_audit(
        session,
        actor_user_id=user.id,
        action="auth.register",
        resource_type="user",
        resource_id=str(user.id),
    )
    session.commit()
    return UserResponse.model_validate(user)


@router.post("/login", response_model=AccessTokenResponse)
def login(request: LoginRequest, session: Session = Depends(get_session)) -> AccessTokenResponse:
    user = AuthenticationService(session).authenticate(str(request.email), request.password)
    record_audit(
        session,
        actor_user_id=user.id,
        action="auth.login",
        resource_type="user",
        resource_id=str(user.id),
    )
    session.commit()
    return AccessTokenResponse(access_token=create_access_token(user.id))


@router.post("/google", response_model=AccessTokenResponse)
def login_with_google(
    request: GoogleLoginRequest,
    session: Session = Depends(get_session),
) -> AccessTokenResponse:
    configured_client_id = (settings.google_client_id or "").strip()
    if not configured_client_id:
        raise ServiceUnavailableError(
            "El inicio de sesión con Google no está configurado en este servidor."
        )

    credential = request.credential.strip()
    if not credential:
        raise AuthenticationError("El token de Google no puede estar vacío.")

    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.get(
                "https://oauth2.googleapis.com/tokeninfo",
                params={"id_token": credential},
            )
    except httpx.HTTPError as err:
        raise AuthenticationError("Error de red al conectar con Google.") from err

    if resp.status_code != 200:
        raise AuthenticationError("Token de Google inválido o expirado.")

    payload = resp.json()
    email = payload.get("email")
    email_verified = payload.get("email_verified")
    if not email or str(email_verified).lower() not in {"true", "1"}:
        raise AuthenticationError("El correo de Google no está verificado.")

    token_iss = payload.get("iss")
    if token_iss is not None and token_iss not in {"accounts.google.com", "https://accounts.google.com"}:
        raise AuthenticationError("El emisor del token de Google no es válido.")

    token_aud = payload.get("aud")
    if token_aud != configured_client_id:
        raise AuthenticationError("El token de Google no coincide con el cliente configurado.")

    user = AuthenticationService(session).authenticate_or_register_google(email)
    record_audit(
        session,
        actor_user_id=user.id,
        action="auth.google_login",
        resource_type="user",
        resource_id=str(user.id),
    )
    session.commit()
    return AccessTokenResponse(access_token=create_access_token(user.id))


class PageVisit(BaseModel):
    page: Literal["dashboard", "databases", "database_create", "database_detail",
                  "thresholds", "alerts", "docs", "admin_activity"]


@router.post("/page-visits", status_code=status.HTTP_204_NO_CONTENT)
def record_page_visit(
    visit: PageVisit, current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> None:
    if visit.page == "admin_activity" and not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Se requiere una cuenta administradora.")
    record_audit(session, actor_user_id=current_user.id, action="page.view",
                 resource_type="page", resource_id=visit.page)
    session.commit()


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)) -> UserResponse:
    return UserResponse.model_validate(current_user)
