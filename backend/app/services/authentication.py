import secrets

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import hash_password, verify_password
from app.domain.commands import RegisterUserCommand
from app.domain.errors import AuthenticationError, ResourceConflictError
from app.infrastructure.persistence.models import User
from app.infrastructure.repositories.thresholds import ThresholdProfileRepository
from app.infrastructure.repositories.users import UserRepository


class AuthenticationService:
    """Casos de uso de registro y autenticación, sin conocer HTTP."""

    def __init__(self, session: Session) -> None:
        self._session = session
        self._users = UserRepository(session)

    def register(self, command: RegisterUserCommand) -> User:
        normalized_email = command.email.strip().lower()
        if self._users.get_by_email(normalized_email) is not None:
            raise ResourceConflictError("Ya existe una cuenta con ese correo.")

        if normalized_email == settings.admin_user_email.lower():
            raise ResourceConflictError("Este correo está reservado para administración.")
        user = User(
            email=normalized_email,
            password_hash=hash_password(command.password),
            is_admin=False,
        )
        self._users.add(user)
        try:
            self._session.flush()
            ThresholdProfileRepository(self._session).create_defaults_for_user(user.id)
            self._session.commit()
        except IntegrityError as error:
            self._session.rollback()
            raise ResourceConflictError("Ya existe una cuenta con ese correo.") from error
        self._session.refresh(user)
        return user

    def authenticate(self, email: str, password: str) -> User:
        user = self._users.get_by_email(email.strip().lower())
        if user is None or not user.is_active or not verify_password(password, user.password_hash):
            raise AuthenticationError("Correo o contraseña incorrectos.")
        return user

    def authenticate_or_register_google(self, email: str) -> User:
        normalized_email = email.strip().lower()
        user = self._users.get_by_email(normalized_email)
        if user is not None:
            if not user.is_active:
                raise AuthenticationError("La cuenta de usuario está desactivada.")
            if user.email == settings.admin_user_email.lower() and not user.is_admin:
                user.is_admin = True
                self._session.commit()
            return user

        random_secret = secrets.token_urlsafe(32)
        user = User(
            email=normalized_email,
            password_hash=hash_password(random_secret),
            is_admin=normalized_email == settings.admin_user_email.lower(),
        )
        self._users.add(user)
        try:
            self._session.flush()
            ThresholdProfileRepository(self._session).create_defaults_for_user(user.id)
            self._session.commit()
        except IntegrityError as error:
            self._session.rollback()
            existing = self._users.get_by_email(normalized_email)
            if existing is not None:
                if not existing.is_active:
                    raise AuthenticationError("La cuenta de usuario está desactivada.") from error
                return existing
            raise ResourceConflictError("Ya existe una cuenta con ese correo.") from error
        self._session.refresh(user)
        return user
