# Especificación Técnica de Clases, Métodos y Propiedades

> Documento generado automáticamente desde el código fuente (`backend/app/`) mediante `backend/scripts/generate_technical_docs.py`.

- **Total de clases documentadas:** `98`
- **Total de propiedades / atributos anotados:** `361`
- **Total de métodos:** `131`

---

## Módulo `app.api`

### `PageVisit` (BaseModel)
- **Archivo/Módulo:** `app.api.routes.authentication`
- **Propiedades / Atributos:**
  - `page: Literal['dashboard', 'databases', 'database_create', 'database_detail', 'thresholds', 'alerts', 'docs', 'admin_activity']`

### `AuditLogResponse` (BaseModel)
- **Archivo/Módulo:** `app.api.schemas.admin`
- **Propiedades / Atributos:**
  - `id: UUID`
  - `actor_user_id: UUID | None`
  - `actor_email: str | None`
  - `client_ip: str | None`
  - `channel: str | None`
  - `browser: str | None`
  - `device: str | None`
  - `result: str | None`
  - `action: str`
  - `resource_type: str`
  - `resource_id: str | None`
  - `details: dict[str, Any] | None`
  - `created_at: datetime`

### `PageUsageResponse` (BaseModel)
- **Archivo/Módulo:** `app.api.schemas.admin`
- **Propiedades / Atributos:**
  - `page: str`
  - `visits: int`

### `UsageSummaryResponse` (BaseModel)
- **Archivo/Módulo:** `app.api.schemas.admin`
- **Propiedades / Atributos:**
  - `start: datetime`
  - `end: datetime`
  - `users_logged_in: int`
  - `failed_logins: int`
  - `pages: list[PageUsageResponse]`

### `AccountActivityResponse` (BaseModel)
- **Archivo/Módulo:** `app.api.schemas.admin`
- **Propiedades / Atributos:**
  - `id: UUID`
  - `email: str`
  - `created_at: datetime`
  - `last_login: datetime | None`
  - `login_count: int`

### `LegacyEventResponse` (BaseModel)
- **Archivo/Módulo:** `app.api.schemas.admin`
- **Propiedades / Atributos:**
  - `kind: str`
  - `occurred_at: datetime`
  - `actor_user_id: UUID`
  - `actor_email: str`
  - `resource_name: str | None`
  - `engine_id: str | None`
  - `detail: str | None`

### `LegacyAccountResponse` (BaseModel)
- **Archivo/Módulo:** `app.api.schemas.admin`
- **Propiedades / Atributos:**
  - `id: UUID`
  - `email: str`
  - `created_at: datetime`
  - `databases_added: int`
  - `first_database_at: datetime | None`
  - `last_database_at: datetime | None`
  - `samples_collected: int`
  - `last_sample_at: datetime | None`
  - `alerts_opened: int`

### `LegacyActivityResponse` (BaseModel)
- **Archivo/Módulo:** `app.api.schemas.admin`
- **Propiedades / Atributos:**
  - `audit_started_at: datetime | None`
  - `accounts: list[LegacyAccountResponse]`
  - `events: list[LegacyEventResponse]`

### `AlertResponse` (BaseModel)
- **Archivo/Módulo:** `app.api.schemas.alerts`
- **Propiedades / Atributos:**
  - `id: UUID`
  - `monitored_database_id: UUID`
  - `sample_id: UUID | None`
  - `threshold_rule_id: UUID | None`
  - `severity: AlertSeverity`
  - `status: AlertStatus`
  - `message: str`
  - `resolved_at: datetime | None`
  - `created_at: datetime`
  - `updated_at: datetime`

### `RegisterRequest` (BaseModel)
- **Archivo/Módulo:** `app.api.schemas.authentication`
- **Propiedades / Atributos:**
  - `email: EmailStr`
  - `password: str`

### `LoginRequest` (BaseModel)
- **Archivo/Módulo:** `app.api.schemas.authentication`
- **Propiedades / Atributos:**
  - `email: EmailStr`
  - `password: str`

### `UserResponse` (BaseModel)
- **Archivo/Módulo:** `app.api.schemas.authentication`
- **Propiedades / Atributos:**
  - `id: UUID`
  - `email: EmailStr`
  - `is_active: bool`
  - `is_admin: bool`
  - `created_at: datetime`

### `AccessTokenResponse` (BaseModel)
- **Archivo/Módulo:** `app.api.schemas.authentication`
- **Propiedades / Atributos:**
  - `access_token: str`
  - `token_type: str`

### `GoogleLoginRequest` (BaseModel)
- **Archivo/Módulo:** `app.api.schemas.authentication`
- **Propiedades / Atributos:**
  - `credential: str`

### `CreateMonitoredDatabaseRequest` (BaseModel)
- **Archivo/Módulo:** `app.api.schemas.monitored_databases`
- **Propiedades / Atributos:**
  - `name: str`
  - `engine: DatabaseEngine`
  - `connection_uri: SecretStr`
  - `interval_seconds: int`
- **Métodos:**
  - `name_must_not_be_blank(value: str) -> str`
  - `connection_uri_must_not_be_blank(value: SecretStr) -> SecretStr`

### `MonitoredDatabaseResponse` (BaseModel)
- **Archivo/Módulo:** `app.api.schemas.monitored_databases`
- **Propiedades / Atributos:**
  - `id: UUID`
  - `name: str`
  - `engine: str`
  - `interval_seconds: int`
  - `is_enabled: bool`
  - `created_at: datetime`
  - `telegram_notifications_enabled: bool`
  - `telegram_chat_id: str | None`
  - `has_telegram_bot_token: bool`
  - `notify_on_warning: bool`
  - `notify_on_critical: bool`
  - `notify_on_recovery: bool`
  - `github_issues_enabled: bool`
  - `github_repository: str | None`
  - `has_github_token: bool`

### `UpdateMonitoredDatabaseRequest` (BaseModel)
- **Archivo/Módulo:** `app.api.schemas.monitored_databases`
- **Propiedades / Atributos:**
  - `name: str | None`
  - `interval_seconds: int | None`
  - `is_enabled: bool | None`
  - `telegram_notifications_enabled: bool | None`
  - `telegram_chat_id: str | None`
  - `telegram_bot_token: SecretStr | None`
  - `clear_telegram_bot_token: bool | None`
  - `notify_on_warning: bool | None`
  - `notify_on_critical: bool | None`
  - `notify_on_recovery: bool | None`
  - `github_issues_enabled: bool | None`
  - `github_repository: str | None`
  - `github_token: SecretStr | None`
  - `clear_github_token: bool | None`
- **Métodos:**
  - `updated_name_must_not_be_blank(value: str | None) -> str | None`
  - `normalize_repository(value: str | None) -> str | None`
  - `update_must_contain_a_change() -> 'UpdateMonitoredDatabaseRequest'`

### `TelegramTestNotificationRequest` (BaseModel)
- **Archivo/Módulo:** `app.api.schemas.monitored_databases`
- **Propiedades / Atributos:**
  - `chat_id: str | None`
  - `bot_token: SecretStr | None`

### `TelegramTestNotificationResponse` (BaseModel)
- **Archivo/Módulo:** `app.api.schemas.monitored_databases`
- **Propiedades / Atributos:**
  - `success: bool`
  - `message: str`

### `GitHubTestIssueRequest` (BaseModel)
- **Archivo/Módulo:** `app.api.schemas.monitored_databases`
- **Propiedades / Atributos:**
  - `repository: str | None`
  - `token: SecretStr | None`
- **Métodos:**
  - `normalize_repository(value: str | None) -> str | None`

### `GitHubTestIssueResponse` (BaseModel)
- **Archivo/Módulo:** `app.api.schemas.monitored_databases`
- **Propiedades / Atributos:**
  - `success: bool`
  - `message: str`
  - `issue_url: str | None`

### `TestConnectionRequest` (BaseModel)
- **Archivo/Módulo:** `app.api.schemas.monitored_databases`
- **Propiedades / Atributos:**
  - `engine: DatabaseEngine`
  - `connection_uri: SecretStr`
- **Métodos:**
  - `test_uri_must_not_be_blank(value: SecretStr) -> SecretStr`

### `TestConnectionResponse` (BaseModel)
- **Archivo/Módulo:** `app.api.schemas.monitored_databases`
- **Propiedades / Atributos:**
  - `success: bool`
  - `message: str`
  - `latency_ms: int | None`

### `MonitoringRunResponse` (BaseModel)
- **Archivo/Módulo:** `app.api.schemas.monitoring`
- **Propiedades / Atributos:**
  - `sample_id: UUID`
  - `collected_at: datetime`
  - `collection_succeeded: bool`
  - `health_score: int`
  - `health_status: HealthStatus`
  - `metric_count: int`
- **Métodos:**
  - `from_result(result: MonitoringRunResult) -> 'MonitoringRunResponse'`

### `MetricValueHistoryResponse` (BaseModel)
- **Archivo/Módulo:** `app.api.schemas.monitoring`
- **Propiedades / Atributos:**
  - `code: str`
  - `display_name: str`
  - `unit: str`
  - `value: float`
  - `status: MetricDiagnosticStatus`
  - `diagnostic_basis: MetricDiagnosticBasis`
  - `message: str`

### `MonitoringHistoryResponse` (BaseModel)
- **Archivo/Módulo:** `app.api.schemas.monitoring`
- **Propiedades / Atributos:**
  - `sample_id: UUID`
  - `collected_at: datetime`
  - `collection_succeeded: bool`
  - `error_message: str | None`
  - `health_score: int`
  - `health_status: HealthStatus`
  - `evaluated_at: datetime`
  - `metrics: list[MetricValueHistoryResponse]`

### `ThresholdRuleResponse` (BaseModel)
- **Archivo/Módulo:** `app.api.schemas.thresholds`
- **Propiedades / Atributos:**
  - `metric_definition_id: UUID`
  - `metric_code: str`
  - `display_name: str`
  - `unit: str`
  - `alert_direction: AlertDirection`
  - `warning_value: float`
  - `critical_value: float`

### `ThresholdProfileResponse` (BaseModel)
- **Archivo/Módulo:** `app.api.schemas.thresholds`
- **Propiedades / Atributos:**
  - `id: UUID`
  - `name: str`
  - `engine: str`
  - `is_default: bool`
  - `rules: list[ThresholdRuleResponse]`

### `UpdateThresholdRuleRequest` (BaseModel)
- **Archivo/Módulo:** `app.api.schemas.thresholds`
- **Propiedades / Atributos:**
  - `warning_value: FiniteFloat`
  - `critical_value: FiniteFloat`

---

## Módulo `app.core`

### `Settings` (BaseSettings)
- **Archivo/Módulo:** `app.core.config`
- **Descripción:** Valores de configuración obtenidos del entorno.
- **Propiedades / Atributos:**
  - `app_name: str`
  - `api_v1_prefix: str`
  - `environment: str`
  - `database_url: PostgresDsn`
  - `jwt_secret_key: SecretStr`
  - `jwt_algorithm: str`
  - `access_token_expire_minutes: int`
  - `credentials_encryption_key: SecretStr`
  - `log_level: str`
  - `cors_allowed_origins: list[str]`
  - `allow_private_db_hosts: bool | None`
  - `allow_shared_telegram_bot: bool`
  - `monitoring_worker_poll_seconds: int`
  - `monitoring_lease_seconds: int`
  - `monitoring_worker_batch_size: int`
  - `telegram_bot_token: SecretStr | None`
  - `github_token: SecretStr | None`
  - `github_repository: str`
  - `google_client_id: str | None`
  - `admin_user_email: str`
  - `allows_private_db_hosts: bool`
- **Métodos:**
  - `reject_wildcard_cors_origin(value: list[str]) -> list[str]`

### `Base` (DeclarativeBase)
- **Archivo/Módulo:** `app.core.database`
- **Descripción:** Clase base para los modelos persistentes.

### `CredentialsCipher`
- **Archivo/Módulo:** `app.core.secrets`
- **Descripción:** Cifra secretos de conexión antes de guardarlos en PostgreSQL.
- **Métodos:**
  - `__init__(encryption_key: str | None) -> None`
  - `encrypt(value: str) -> str`
  - `decrypt(encrypted_value: str) -> str`

---

## Módulo `app.domain`

### `RegisterUserCommand`
- **Archivo/Módulo:** `app.domain.commands`
- **Propiedades / Atributos:**
  - `email: str`
  - `password: str`

### `RegisterMonitoredDatabaseCommand`
- **Archivo/Módulo:** `app.domain.commands`
- **Propiedades / Atributos:**
  - `name: str`
  - `engine_id: str`
  - `connection_uri: str`
  - `interval_seconds: int`

### `UpdateMonitoredDatabaseCommand`
- **Archivo/Módulo:** `app.domain.commands`
- **Propiedades / Atributos:**
  - `name: str | None`
  - `interval_seconds: int | None`
  - `is_enabled: bool | None`
  - `telegram_notifications_enabled: bool | None`
  - `telegram_chat_id: str | None`
  - `clear_telegram_chat_id: bool`
  - `telegram_bot_token: str | None`
  - `clear_telegram_bot_token: bool | None`
  - `notify_on_warning: bool | None`
  - `notify_on_critical: bool | None`
  - `notify_on_recovery: bool | None`
  - `github_issues_enabled: bool | None`
  - `github_repository: str | None`
  - `clear_github_repository: bool`
  - `github_token: str | None`
  - `clear_github_token: bool | None`

### `DomainError` (Exception)
- **Archivo/Módulo:** `app.domain.errors`
- **Descripción:** Error controlado que puede comunicarse de forma segura por la API.

### `ResourceNotFoundError` (DomainError)
- **Archivo/Módulo:** `app.domain.errors`

### `ResourceConflictError` (DomainError)
- **Archivo/Módulo:** `app.domain.errors`

### `AuthenticationError` (DomainError)
- **Archivo/Módulo:** `app.domain.errors`

### `ConfigurationError` (DomainError)
- **Archivo/Módulo:** `app.domain.errors`

### `ServiceUnavailableError` (DomainError)
- **Archivo/Módulo:** `app.domain.errors`

### `ConnectorUnavailableError` (DomainError)
- **Archivo/Módulo:** `app.domain.errors`

### `DatabaseEngine` (StrEnum)
- **Archivo/Módulo:** `app.domain.models`

### `HealthStatus` (StrEnum)
- **Archivo/Módulo:** `app.domain.models`

### `MetricDiagnosticStatus` (StrEnum)
- **Archivo/Módulo:** `app.domain.models`

### `MetricDiagnosticBasis` (StrEnum)
- **Archivo/Módulo:** `app.domain.models`

### `MetricSample`
- **Archivo/Módulo:** `app.domain.models`
- **Propiedades / Atributos:**
  - `database_id: UUID`
  - `collected_at: datetime`
  - `values: Mapping[str, float | int | str | bool]`

### `HealthAssessment`
- **Archivo/Módulo:** `app.domain.models`
- **Propiedades / Atributos:**
  - `score: int`
  - `status: HealthStatus`
  - `reasons: tuple[str, ...]`

### `ForensicIncident`
- **Archivo/Módulo:** `app.domain.ports`
- **Descripción:** Evidencia forense de una consulta u operación anómala que desestabilizó el motor.
- **Propiedades / Atributos:**
  - `operation: str`
  - `duration_seconds: float`
  - `client_address: str | None`
  - `namespace: str | None`
  - `detected_at: datetime`
  - `summary: str`

### `DatabaseConnector` (ABC)
- **Archivo/Módulo:** `app.domain.ports`
- **Descripción:** Contrato que todo motor NoSQL debe implementar.
- **Propiedades / Atributos:**
  - `engine: DatabaseEngine`
- **Métodos:**
  - `test_connection(connection_uri: str) -> None` — Verifica que la URI sea válida y la instancia responda sin modificar datos.
  - `collect_metrics(connection_uri: str) -> Mapping[str, float]` — Comprueba la conexión y devuelve métricas normalizadas.
  - `inspect_incident(connection_uri: str) -> ForensicIncident | None` — Inspecciona operaciones bloqueantes o comandos lentos sin bloquear el motor.

---

## Módulo `app.infrastructure`

### `MongoDBConnector` (DatabaseConnector)
- **Archivo/Módulo:** `app.infrastructure.connectors.mongodb`
- **Métodos:**
  - `test_connection(connection_uri: str) -> None`
  - `collect_metrics(connection_uri: str) -> dict[str, float]`
  - `inspect_incident(connection_uri: str) -> ForensicIncident | None` — Extrae la operación en progreso más lenta o bloqueante mediante currentOp (sin exponer datos).

### `RedisConnector` (DatabaseConnector)
- **Archivo/Módulo:** `app.infrastructure.connectors.redis`
- **Métodos:**
  - `test_connection(connection_uri: str) -> None`
  - `collect_metrics(connection_uri: str) -> dict[str, float]`
  - `inspect_incident(connection_uri: str, max_age_seconds: int) -> ForensicIncident | None` — Extrae una consulta lenta reciente de SLOWLOG en Redis (sin exponer argumentos).

### `ConnectorRegistry`
- **Archivo/Módulo:** `app.infrastructure.connectors.registry`
- **Descripción:** Resuelve el adaptador correcto sin acoplar los servicios a sus clases.
- **Métodos:**
  - `__init__(connectors: list[DatabaseConnector]) -> None`
  - `get(engine_id: str) -> DatabaseConnector`

### `TimestampedModel`
- **Archivo/Módulo:** `app.infrastructure.persistence.models`
- **Propiedades / Atributos:**
  - `created_at: Mapped[datetime]`
  - `updated_at: Mapped[datetime]`

### `User` (TimestampedModel, Base)
- **Archivo/Módulo:** `app.infrastructure.persistence.models`
- **Tabla PostgreSQL:** `users`
- **Propiedades / Atributos:**
  - `id: Mapped[UUID]`
  - `email: Mapped[str]`
  - `password_hash: Mapped[str]`
  - `is_active: Mapped[bool]`
  - `is_admin: Mapped[bool]`
  - `monitored_databases: Mapped[list['MonitoredDatabase']]`
  - `threshold_profiles: Mapped[list['ThresholdProfile']]`
  - `audit_logs: Mapped[list['AuditLog']]`

### `AuditLog` (Base)
- **Archivo/Módulo:** `app.infrastructure.persistence.models`
- **Tabla PostgreSQL:** `audit_logs`
- **Descripción:** Registro de acciones relevantes realizadas en la plataforma.
- **Propiedades / Atributos:**
  - `id: Mapped[UUID]`
  - `actor_user_id: Mapped[UUID | None]`
  - `action: Mapped[str]`
  - `resource_type: Mapped[str]`
  - `resource_id: Mapped[str | None]`
  - `details: Mapped[dict[str, Any] | None]`
  - `created_at: Mapped[datetime]`
  - `client_ip: Mapped[str | None]`
  - `channel: Mapped[str | None]`
  - `browser: Mapped[str | None]`
  - `device: Mapped[str | None]`
  - `result: Mapped[str | None]`
  - `actor_user: Mapped[User | None]`

### `DatabaseEngine` (Base)
- **Archivo/Módulo:** `app.infrastructure.persistence.models`
- **Tabla PostgreSQL:** `database_engines`
- **Descripción:** Catálogo extensible de motores que la plataforma puede monitorear.
- **Propiedades / Atributos:**
  - `id: Mapped[str]`
  - `display_name: Mapped[str]`
  - `is_enabled: Mapped[bool]`
  - `monitored_databases: Mapped[list['MonitoredDatabase']]`
  - `metric_definitions: Mapped[list['MetricDefinition']]`
  - `threshold_profiles: Mapped[list['ThresholdProfile']]`

### `MonitoredDatabase` (TimestampedModel, Base)
- **Archivo/Módulo:** `app.infrastructure.persistence.models`
- **Tabla PostgreSQL:** `monitored_databases`
- **Descripción:** Una instancia externa perteneciente a un usuario.
- **Propiedades / Atributos:**
  - `id: Mapped[UUID]`
  - `owner_id: Mapped[UUID]`
  - `engine_id: Mapped[str]`
  - `name: Mapped[str]`
  - `connection_uri_encrypted: Mapped[str]`
  - `is_enabled: Mapped[bool]`
  - `telegram_notifications_enabled: Mapped[bool]`
  - `telegram_chat_id: Mapped[str | None]`
  - `telegram_bot_token_encrypted: Mapped[str | None]`
  - `notify_on_warning: Mapped[bool]`
  - `notify_on_critical: Mapped[bool]`
  - `notify_on_recovery: Mapped[bool]`
  - `github_issues_enabled: Mapped[bool]`
  - `github_repository: Mapped[str | None]`
  - `github_token_encrypted: Mapped[str | None]`
  - `owner: Mapped[User]`
  - `engine: Mapped[DatabaseEngine]`
  - `schedule: Mapped['MonitoringSchedule']`
  - `threshold_assignment: Mapped['DatabaseThresholdProfile']`
  - `samples: Mapped[list['MetricSample']]`
  - `alerts: Mapped[list['Alert']]`

### `MonitoringSchedule` (TimestampedModel, Base)
- **Archivo/Módulo:** `app.infrastructure.persistence.models`
- **Tabla PostgreSQL:** `monitoring_schedules`
- **Descripción:** Configuración de ejecución separada de la identidad de la instancia.
- **Propiedades / Atributos:**
  - `id: Mapped[UUID]`
  - `monitored_database_id: Mapped[UUID]`
  - `interval_seconds: Mapped[int]`
  - `is_enabled: Mapped[bool]`
  - `next_run_at: Mapped[datetime]`
  - `last_run_at: Mapped[datetime | None]`
  - `lease_owner: Mapped[str | None]`
  - `lease_expires_at: Mapped[datetime | None]`
  - `last_error: Mapped[str | None]`
  - `monitored_database: Mapped[MonitoredDatabase]`

### `MetricDefinition` (TimestampedModel, Base)
- **Archivo/Módulo:** `app.infrastructure.persistence.models`
- **Tabla PostgreSQL:** `metric_definitions`
- **Descripción:** Catálogo: una métrica pertenece a un motor y tiene una unidad estable.
- **Propiedades / Atributos:**
  - `id: Mapped[UUID]`
  - `engine_id: Mapped[str]`
  - `code: Mapped[str]`
  - `display_name: Mapped[str]`
  - `unit: Mapped[str]`
  - `alert_direction: Mapped[str]`
  - `description: Mapped[str | None]`
  - `is_enabled: Mapped[bool]`
  - `engine: Mapped[DatabaseEngine]`
  - `values: Mapped[list['MetricValue']]`
  - `threshold_rules: Mapped[list['ThresholdRule']]`

### `ThresholdProfile` (TimestampedModel, Base)
- **Archivo/Módulo:** `app.infrastructure.persistence.models`
- **Tabla PostgreSQL:** `threshold_profiles`
- **Descripción:** Conjunto reutilizable de umbrales de un motor para un usuario.
- **Propiedades / Atributos:**
  - `id: Mapped[UUID]`
  - `owner_id: Mapped[UUID]`
  - `engine_id: Mapped[str]`
  - `name: Mapped[str]`
  - `is_default: Mapped[bool]`
  - `owner: Mapped[User]`
  - `engine: Mapped[DatabaseEngine]`
  - `rules: Mapped[list['ThresholdRule']]`
  - `assignments: Mapped[list['DatabaseThresholdProfile']]`

### `ThresholdRule` (TimestampedModel, Base)
- **Archivo/Módulo:** `app.infrastructure.persistence.models`
- **Tabla PostgreSQL:** `threshold_rules`
- **Descripción:** Umbrales de una métrica dentro de un perfil, sin repetir el catálogo.
- **Propiedades / Atributos:**
  - `id: Mapped[UUID]`
  - `profile_id: Mapped[UUID]`
  - `metric_definition_id: Mapped[UUID]`
  - `warning_value: Mapped[float]`
  - `critical_value: Mapped[float]`
  - `profile: Mapped[ThresholdProfile]`
  - `metric_definition: Mapped[MetricDefinition]`
  - `alerts: Mapped[list['Alert']]`

### `DatabaseThresholdProfile` (TimestampedModel, Base)
- **Archivo/Módulo:** `app.infrastructure.persistence.models`
- **Tabla PostgreSQL:** `database_threshold_profiles`
- **Descripción:** Asignación de exactamente un perfil a cada instancia monitoreada.
- **Propiedades / Atributos:**
  - `monitored_database_id: Mapped[UUID]`
  - `threshold_profile_id: Mapped[UUID]`
  - `monitored_database: Mapped[MonitoredDatabase]`
  - `profile: Mapped[ThresholdProfile]`

### `MetricSample` (Base)
- **Archivo/Módulo:** `app.infrastructure.persistence.models`
- **Tabla PostgreSQL:** `metric_samples`
- **Descripción:** Cabecera de cada intento de recolección; no contiene métricas repetidas.
- **Propiedades / Atributos:**
  - `id: Mapped[UUID]`
  - `monitored_database_id: Mapped[UUID]`
  - `collected_at: Mapped[datetime]`
  - `collection_succeeded: Mapped[bool]`
  - `error_message: Mapped[str | None]`
  - `monitored_database: Mapped[MonitoredDatabase]`
  - `values: Mapped[list['MetricValue']]`
  - `health_assessment: Mapped['HealthAssessment']`
  - `alerts: Mapped[list['Alert']]`

### `MetricValue` (Base)
- **Archivo/Módulo:** `app.infrastructure.persistence.models`
- **Tabla PostgreSQL:** `metric_values`
- **Descripción:** Un valor atómico por métrica y muestra: mantiene la primera forma normal.
- **Propiedades / Atributos:**
  - `id: Mapped[UUID]`
  - `sample_id: Mapped[UUID]`
  - `metric_definition_id: Mapped[UUID]`
  - `numeric_value: Mapped[float]`
  - `sample: Mapped[MetricSample]`
  - `metric_definition: Mapped[MetricDefinition]`

### `HealthAssessment` (Base)
- **Archivo/Módulo:** `app.infrastructure.persistence.models`
- **Tabla PostgreSQL:** `health_assessments`
- **Propiedades / Atributos:**
  - `id: Mapped[UUID]`
  - `sample_id: Mapped[UUID]`
  - `score: Mapped[int]`
  - `status: Mapped[str]`
  - `evaluated_at: Mapped[datetime]`
  - `sample: Mapped[MetricSample]`

### `Alert` (TimestampedModel, Base)
- **Archivo/Módulo:** `app.infrastructure.persistence.models`
- **Tabla PostgreSQL:** `alerts`
- **Propiedades / Atributos:**
  - `id: Mapped[UUID]`
  - `monitored_database_id: Mapped[UUID]`
  - `sample_id: Mapped[UUID | None]`
  - `threshold_rule_id: Mapped[UUID | None]`
  - `deduplication_key: Mapped[str]`
  - `severity: Mapped[str]`
  - `status: Mapped[str]`
  - `message: Mapped[str]`
  - `resolved_at: Mapped[datetime | None]`
  - `monitored_database: Mapped[MonitoredDatabase]`
  - `sample: Mapped[MetricSample | None]`
  - `threshold_rule: Mapped[ThresholdRule | None]`

### `AlertRepository`
- **Archivo/Módulo:** `app.infrastructure.repositories.alerts`
- **Descripción:** Consultas de alertas; mantiene el acceso SQL fuera de los servicios.
- **Métodos:**
  - `__init__(session: Session) -> None`
  - `open_or_update(monitored_database_id: UUID, sample_id: UUID, threshold_rule_id: UUID | None, deduplication_key: str, severity: str, message: str) -> Alert`
  - `resolve_absent(monitored_database_id: UUID, active_keys: Collection[str], resolved_at: datetime) -> None`
  - `list_active_for_database(monitored_database_id: UUID) -> list[Alert]`
  - `list_for_owner(owner_id: UUID, status_filter: str | None) -> list[Alert]`
  - `get_for_owner(alert_id: UUID, owner_id: UUID) -> Alert | None`
  - `_active_for_key(monitored_database_id: UUID, deduplication_key: str) -> Alert | None`

### `MonitoringHistoryRepository`
- **Archivo/Módulo:** `app.infrastructure.repositories.history`
- **Descripción:** Consulta muestras históricas sin romper el aislamiento por propietario.
- **Métodos:**
  - `__init__(session: Session) -> None`
  - `list_for_database_and_owner(database_id: UUID, owner_id: UUID, limit: int, since: datetime | None) -> list[MetricSample]`

### `MetricCatalogRepository`
- **Archivo/Módulo:** `app.infrastructure.repositories.metrics`
- **Métodos:**
  - `__init__(session: Session) -> None`
  - `enabled_for_engine(engine_id: str) -> dict[str, MetricDefinition]`

### `MonitoredDatabaseRepository`
- **Archivo/Módulo:** `app.infrastructure.repositories.monitored_databases`
- **Métodos:**
  - `__init__(session: Session) -> None`
  - `get_engine(engine_id: str) -> DatabaseEngine | None`
  - `add(monitored_database: MonitoredDatabase) -> MonitoredDatabase`
  - `remove(monitored_database: MonitoredDatabase) -> None`
  - `get_for_owner(database_id: UUID, owner_id: UUID) -> MonitoredDatabase | None`
  - `list_for_owner(owner_id: UUID) -> list[MonitoredDatabase]`

### `MonitoringScheduleRepository`
- **Archivo/Módulo:** `app.infrastructure.repositories.schedules`
- **Descripción:** Coordina ejecuciones vencidas sin permitir que dos workers las recojan.
- **Métodos:**
  - `__init__(session: Session) -> None`
  - `claim_due(worker_id: str, now: datetime, lease_seconds: int, batch_size: int) -> list[UUID]`
  - `get_claimed(schedule_id: UUID, worker_id: str, now: datetime) -> MonitoringSchedule | None`
  - `complete(schedule: MonitoringSchedule, completed_at: datetime, error_message: str | None, worker_id: str | None) -> bool`

### `ThresholdProfileRepository`
- **Archivo/Módulo:** `app.infrastructure.repositories.thresholds`
- **Métodos:**
  - `__init__(session: Session) -> None`
  - `create_defaults_for_user(owner_id: object) -> None`
  - `get_default_for_owner_and_engine(owner_id: object, engine_id: str) -> ThresholdProfile | None`
  - `rules_for_database(monitored_database_id: object) -> list[tuple[ThresholdRule, MetricDefinition]]`
  - `get_assigned_for_database_and_owner(database_id: UUID, owner_id: UUID) -> ThresholdProfile | None`
  - `get_enabled_metric_for_engine(engine_id: str, metric_code: str) -> MetricDefinition | None`
  - `clone_for_database(profile: ThresholdProfile, monitored_database: MonitoredDatabase) -> ThresholdProfile` — Copia un perfil compartido antes de que una instancia lo personalice.
  - `remove_if_unassigned(profile: ThresholdProfile) -> None` — Evita conservar perfiles personalizados sin ninguna instancia asignada.

### `UserRepository`
- **Archivo/Módulo:** `app.infrastructure.repositories.users`
- **Métodos:**
  - `__init__(session: Session) -> None`
  - `get_by_id(user_id: UUID) -> User | None`
  - `get_by_email(email: str) -> User | None`
  - `add(user: User) -> User`

---

## Módulo `app.services`

### `AlertSignal`
- **Archivo/Módulo:** `app.services.alerts`
- **Descripción:** Una condición actual que merece una alerta visible para el usuario.
- **Propiedades / Atributos:**
  - `deduplication_key: str`
  - `severity: HealthStatus`
  - `message: str`
  - `threshold_rule_id: UUID | None`

### `AlertLifecycleRepository` (Protocol)
- **Archivo/Módulo:** `app.services.alerts`
- **Métodos:**
  - `open_or_update(monitored_database_id: UUID, sample_id: UUID, threshold_rule_id: UUID | None, deduplication_key: str, severity: str, message: str) -> Alert`
  - `resolve_absent(monitored_database_id: UUID, active_keys: Collection[str], resolved_at: datetime) -> None`

### `AlertLifecycleService`
- **Archivo/Módulo:** `app.services.alerts`
- **Descripción:** Abre, actualiza o resuelve alertas al finalizar una evaluación.
- **Métodos:**
  - `__init__(repository: AlertLifecycleRepository) -> None`
  - `synchronize(monitored_database_id: UUID, sample_id: UUID, signals: Iterable[AlertSignal], evaluated_at: datetime) -> None`

### `AlertManagementService`
- **Archivo/Módulo:** `app.services.alerts`
- **Descripción:** Casos de uso visibles para las alertas de un usuario.
- **Métodos:**
  - `__init__(session: Session) -> None`
  - `list_for_owner(owner_id: UUID, status_filter: str | None) -> list[Alert]`
  - `acknowledge(alert_id: UUID, owner_id: UUID) -> Alert`

### `AuditLogService`
- **Archivo/Módulo:** `app.services.audit`
- **Métodos:**
  - `__init__(session: Session) -> None`
  - `accounts(limit: int, offset: int, email: str | None) -> Any`
  - `usage_summary(days: int, now: datetime | None) -> Any`
  - `list_global(limit: int, offset: int, action: str | None, actor_email: str | None, actor_id: UUID | None, channel: str | None, result: str | None) -> list[AuditLog]`

### `AuthenticationService`
- **Archivo/Módulo:** `app.services.authentication`
- **Descripción:** Casos de uso de registro y autenticación, sin conocer HTTP.
- **Métodos:**
  - `__init__(session: Session) -> None`
  - `register(command: RegisterUserCommand) -> User`
  - `authenticate(email: str, password: str) -> User`
  - `authenticate_or_register_google(email: str) -> User`

### `DatabaseRegistryService`
- **Archivo/Módulo:** `app.services.database_registry`
- **Descripción:** Registra instancias sin exponer ni guardar secretos en texto plano.
- **Métodos:**
  - `__init__(session: Session, cipher: CredentialsCipher) -> None`
  - `register(owner: User, command: RegisterMonitoredDatabaseCommand) -> MonitoredDatabase`
  - `update(database_id: UUID, owner_id: UUID, command: UpdateMonitoredDatabaseCommand) -> MonitoredDatabase`
  - `delete(database_id: UUID, owner_id: UUID) -> None`

### `GitHubIssueResult`
- **Archivo/Módulo:** `app.services.github_issues`
- **Propiedades / Atributos:**
  - `created: bool`
  - `issue_number: int | None`
  - `issue_url: str | None`
  - `error_message: str | None`

### `GitHubIssueService`
- **Archivo/Módulo:** `app.services.github_issues`
- **Descripción:** Abre y gestiona GitHub Issues cuando una base de datos experimenta incidentes críticos.
- **Propiedades / Atributos:**
  - `repository: str | None`
- **Métodos:**
  - `__init__(token: str | None, repository: str | None, http_client: httpx.Client | None, allow_global_token: bool) -> None`
  - `create_critical_alert_issue(database_name: str, engine_id: str, health_score: int, error_detail: str, labels: list[str] | None) -> GitHubIssueResult`

### `HealthRule`
- **Archivo/Módulo:** `app.services.health_score`
- **Propiedades / Atributos:**
  - `metric_code: str`
  - `display_name: str`
  - `direction: str`
  - `warning_value: float`
  - `critical_value: float`

### `MonitoringHistoryEntry`
- **Archivo/Módulo:** `app.services.history`
- **Propiedades / Atributos:**
  - `sample: MetricSample`
  - `diagnostics: Mapping[str, MetricDiagnostic]`

### `MonitoringHistoryService`
- **Archivo/Módulo:** `app.services.history`
- **Descripción:** Obtiene el historial de una instancia después de verificar su propietario.
- **Métodos:**
  - `__init__(session: Session) -> None`
  - `list_for_owner(database_id: UUID, owner_id: UUID, limit: int, since: datetime | None) -> list[MonitoringHistoryEntry]`

### `LegacyActivityService`
- **Archivo/Módulo:** `app.services.legacy_activity`
- **Métodos:**
  - `__init__(session: Session) -> None`
  - `audit_start() -> datetime | None` — Primer evento de la bitácora: todo lo anterior es actividad reconstruida.
  - `events(cutoff: datetime | None, limit: int, offset: int, email: str | None) -> list[dict[str, Any]]`
  - `accounts(cutoff: datetime | None) -> list[dict[str, Any]]`

### `MetricDiagnostic`
- **Archivo/Módulo:** `app.services.metric_diagnostics`
- **Propiedades / Atributos:**
  - `status: MetricDiagnosticStatus`
  - `basis: MetricDiagnosticBasis`
  - `message: str`

### `MonitoringRunResult`
- **Archivo/Módulo:** `app.services.monitoring`
- **Propiedades / Atributos:**
  - `sample_id: UUID`
  - `collected_at: datetime`
  - `collection_succeeded: bool`
  - `health_score: int`
  - `health_status: HealthStatus`
  - `metric_count: int`

### `MonitoringService`
- **Archivo/Módulo:** `app.services.monitoring`
- **Descripción:** Orquesta una recolección sin conocer detalles de MongoDB o Redis.
- **Métodos:**
  - `__init__(session: Session, cipher: CredentialsCipher, connectors: ConnectorRegistry, notifier: TelegramNotificationService | None) -> None`
  - `collect_once(monitored_database: MonitoredDatabase) -> MonitoringRunResult`
  - `_store_failed_sample(monitored_database: MonitoredDatabase, collected_at: datetime, reason: str | None) -> MonitoringRunResult`
  - `_dispatch_notifications(monitored_database: MonitoredDatabase, active_alerts_before: dict[str, str], current_signals: tuple[AlertSignal, ...] | list[AlertSignal], health_score: int, health_status: str) -> None`
  - `_dispatch_github_issue(monitored_database: MonitoredDatabase, error_detail: str, health_score: int) -> None`
  - `_health_rule(rule: ThresholdRule, definition: MetricDefinition) -> HealthRule`
  - `_threshold_alert_signals(metrics: dict[str, float], configured_rules: list[tuple[ThresholdRule, MetricDefinition]]) -> list[AlertSignal]`

### `TelegramDeliveryResult`
- **Archivo/Módulo:** `app.services.notifications`
- **Propiedades / Atributos:**
  - `delivered: bool`
  - `status_code: int | None`
  - `error_message: str | None`

### `TelegramNotificationService`
- **Archivo/Módulo:** `app.services.notifications`
- **Descripción:** Envía notificaciones de alerta y salud a través de la API de Telegram.
- **Métodos:**
  - `__init__(cipher: CredentialsCipher | None, http_client: httpx.Client | None) -> None`
  - `resolve_bot_token(database: MonitoredDatabase | None, allow_global_token: bool | None) -> str | None` — Obtiene el bot token específico de la base de datos o, si está autorizado, el global.
  - `send_message(bot_token: str, chat_id: str, text: str, parse_mode: str, reply_markup: dict[str, Any] | None) -> TelegramDeliveryResult` — Envía un mensaje directo a Telegram via HTTP POST.
  - `send_test_notification(database: MonitoredDatabase, custom_chat_id: str | None, custom_bot_token: str | None, allow_global_token: bool | None) -> TelegramDeliveryResult` — Envía un mensaje de prueba para validar que el bot y chat_id funcionen.
  - `notify_alert_event(database: MonitoredDatabase, event_type: str, message: str, health_score: int, health_status: str) -> TelegramDeliveryResult | None` — Evalúa si la base de datos tiene habilitada la notificación y envía el aviso.

### `ReportExportService`
- **Archivo/Módulo:** `app.services.reports`
- **Descripción:** Genera reportes de salud estructurados en CSV y JSON a partir del historial de una instancia.
- **Métodos:**
  - `__init__(database: MonitoredDatabase, entries: list[MonitoringHistoryEntry]) -> None`
  - `_interval_seconds() -> int | str`
  - `export_csv() -> str`
  - `export_json() -> dict[str, Any]`
  - `_get_unit(code: str) -> str`

### `TelegramBotListener`
- **Archivo/Módulo:** `app.services.telegram_bot`
- **Descripción:** Escucha comandos de usuarios en Telegram y responde en tiempo real.
- **Métodos:**
  - `__init__(bot_token: str, session_factory, is_global_bot: bool, cipher: CredentialsCipher | None) -> None`
  - `_get_cipher() -> CredentialsCipher`
  - `_is_database_authorized_for_chat(db: MonitoredDatabase | None, str_chat_id: str) -> bool`
  - `_get_authorized_databases_for_chat(session: Session, str_chat_id: str) -> list[MonitoredDatabase]` — Devuelve las instancias vinculadas al chat y, en el bot global, las del mismo dueño.
  - `start_background() -> None` — Inicia el escucha interactivo en un hilo en segundo plano.
  - `stop() -> None`
  - `_run_loop() -> None`
  - `poll_updates() -> None` — Obtiene y procesa nuevos mensajes y clics de botones en Telegram.
  - `_send_response(chat_id: int | str, text: str, reply_markup: dict[str, Any] | None) -> None`
  - `_answer_callback_query(callback_query_id: str, text: str) -> None`
  - `_resolve_actor_user_id(session: Session, chat_id: int | str | None) -> UUID | None`
  - `_record_command(name: str, chat_id: int | str | None) -> None`
  - `_handle_message(message: dict[str, Any]) -> None`
  - `_cmd_help(chat_id: int | str) -> None`
  - `_cmd_ping(chat_id: int | str) -> None`
  - `_cmd_status(chat_id: int | str) -> None`
  - `_cmd_alerts(chat_id: int | str) -> None`
  - `_cmd_database_status(chat_id: int | str, db_uuid: UUID) -> None`
  - `_handle_callback_query(query: dict[str, Any]) -> None`

### `MultiBotTelegramManager`
- **Archivo/Módulo:** `app.services.telegram_bot`
- **Descripción:** Administra listeners de Telegram para el bot global y bots personalizados guardados en BD.
- **Métodos:**
  - `__init__(global_token: str | None, session_factory, sync_interval_seconds: float) -> None`
  - `sync_once() -> None`
  - `start_background() -> None`
  - `stop() -> None`
  - `_run_loop() -> None`

### `ThresholdManagementService`
- **Archivo/Módulo:** `app.services.thresholds`
- **Descripción:** Consulta y personaliza umbrales de una instancia sin afectar a las demás.
- **Métodos:**
  - `__init__(session: Session) -> None`
  - `get_for_owner(database_id: UUID, owner_id: UUID) -> ThresholdProfile`
  - `update_rule(database_id: UUID, owner_id: UUID, metric_code: str, warning_value: float, critical_value: float) -> ThresholdProfile`

---

## Módulo `app.workers`

### `WorkerRunSummary`
- **Archivo/Módulo:** `app.workers.monitoring`
- **Propiedades / Atributos:**
  - `claimed: int`
  - `completed: int`
  - `failed: int`

### `MonitoringWorker`
- **Archivo/Módulo:** `app.workers.monitoring`
- **Descripción:** Ejecuta recolecciones vencidas mediante reservas temporales en PostgreSQL.
- **Métodos:**
  - `__init__(session_factory: SessionFactory, worker_id: str, lease_seconds: int, batch_size: int, now: Callable[[], datetime]) -> None`
  - `run_once() -> WorkerRunSummary`
  - `_claim_due_schedules() -> list[UUID]`
  - `_run_claimed_schedule(schedule_id: UUID) -> bool`

---
