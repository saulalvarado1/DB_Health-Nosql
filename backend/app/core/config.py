from functools import lru_cache

from pydantic import Field, PostgresDsn, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Valores de configuración obtenidos del entorno."""

    app_name: str = "DB Health Monitor"
    api_v1_prefix: str = "/api/v1"
    environment: str = "development"
    database_url: PostgresDsn
    jwt_secret_key: SecretStr
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    credentials_encryption_key: SecretStr
    log_level: str = "INFO"
    cors_allowed_origins: list[str] = Field(default_factory=list)
    allow_private_db_hosts: bool | None = None
    allow_shared_telegram_bot: bool = False
    monitoring_worker_poll_seconds: int = Field(default=5, ge=1, le=300)
    monitoring_lease_seconds: int = Field(default=90, ge=10, le=3_600)
    monitoring_worker_batch_size: int = Field(default=25, ge=1, le=500)
    telegram_bot_token: SecretStr | None = None
    github_token: SecretStr | None = None
    github_repository: str = "UPT-FAING-EPIS/si783-2026-ii-si783-2026-ii-proyecto-group-3"
    google_client_id: str | None = None
    admin_user_email: str = "sa2023078332@virtual.upt.pe"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore", case_sensitive=False)

    @field_validator("cors_allowed_origins")
    @classmethod
    def reject_wildcard_cors_origin(cls, value: list[str]) -> list[str]:
        cleaned = [origin.strip() for origin in value if origin.strip()]
        if "*" in cleaned:
            raise ValueError(
                "CORS_ALLOWED_ORIGINS no puede incluir '*' cuando allow_credentials está habilitado."
            )
        return cleaned

    @property
    def allows_private_db_hosts(self) -> bool:
        if self.allow_private_db_hosts is not None:
            return self.allow_private_db_hosts
        return self.environment.strip().lower() != "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
