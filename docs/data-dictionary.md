# Diccionario de Datos — Base de Datos Relacional PostgreSQL
## DB Health Monitor (v1.0)
**Institución:** Universidad Privada de Tacna (UPT) — Facultad de Ingeniería (EPIS)  
**Curso:** SI-783 Base de Datos II (2026-II)  
**Docente:** Mag. Ing. Patrick Josué Cuadros Quiroga  
**Grupo:** Grupo 3 — Alvarado Urbano, Saúl José (2023078332) & Esteban Ramos, Ana Cecilia (2023078688)  
**Motor de Persistencia:** PostgreSQL 18 (Normalizado en Tercera Forma Normal — 3FN, 13 tablas operativas)  
**Migraciones Autorizadas:** Alembic `0001`–`0009` (`backend/migrations/versions/`) y Liquibase `01`–`08` (`liquibase/changelogs/`)  
**Esquema:** `public`  

---

## 1. Diagrama Entidad-Relación (DER — 13 Tablas 3FN)

```mermaid
erDiagram
    users ||--o{ monitored_databases : "posee (1:N)"
    users ||--o{ threshold_profiles : "define (1:N)"
    users ||--o{ audit_logs : "registra (1:N)"
    database_engines ||--o{ monitored_databases : "tipifica (1:N)"
    database_engines ||--o{ metric_definitions : "cataloga (1:N)"
    database_engines ||--o{ threshold_profiles : "asocia (1:N)"
    monitored_databases ||--|| monitoring_schedules : "programa (1:1)"
    monitored_databases ||--|| database_threshold_profiles : "asigna (1:1)"
    threshold_profiles ||--o{ database_threshold_profiles : "asocia (1:N)"
    threshold_profiles ||--o{ threshold_rules : "contiene (1:N)"
    metric_definitions ||--o{ threshold_rules : "define regla (1:N)"
    monitored_databases ||--o{ metric_samples : "recolecta (1:N)"
    metric_samples ||--o{ metric_values : "contiene valores (1:N)"
    metric_definitions ||--o{ metric_values : "califica metrica (1:N)"
    metric_samples ||--|| health_assessments : "evalua salud (1:1)"
    monitored_databases ||--o{ alerts : "genera (1:N)"
    metric_samples ||--o{ alerts : "asocia incidente (1:N)"
    threshold_rules ||--o{ alerts : "dispara (1:N)"

    users {
        uuid id PK
        varchar email UK
        varchar password_hash
        boolean is_active
        boolean is_admin
        timestamptz created_at
        timestamptz updated_at
    }

    audit_logs {
        uuid id PK
        uuid actor_user_id FK
        varchar action
        varchar resource_type
        varchar resource_id
        json details
        varchar client_ip
        varchar channel
        varchar browser
        varchar device
        varchar result
        timestamptz created_at
    }

    database_engines {
        varchar id PK
        varchar display_name UK
        boolean is_enabled
    }

    monitored_databases {
        uuid id PK
        uuid owner_id FK
        varchar engine_id FK
        varchar name
        text connection_uri_encrypted
        boolean is_enabled
        boolean telegram_notifications_enabled
        varchar telegram_chat_id
        text telegram_bot_token_encrypted
        boolean notify_on_warning
        boolean notify_on_critical
        boolean notify_on_recovery
        boolean github_issues_enabled
        varchar github_repository
        text github_token_encrypted
        timestamptz created_at
        timestamptz updated_at
    }

    monitoring_schedules {
        uuid id PK
        uuid monitored_database_id UK, FK
        integer interval_seconds
        boolean is_enabled
        timestamptz next_run_at
        timestamptz last_run_at
        varchar lease_owner
        timestamptz lease_expires_at
        text last_error
        timestamptz created_at
        timestamptz updated_at
    }

    metric_definitions {
        uuid id PK
        varchar engine_id FK
        varchar code
        varchar display_name
        varchar unit
        varchar alert_direction
        text description
        boolean is_enabled
        timestamptz created_at
        timestamptz updated_at
    }

    threshold_profiles {
        uuid id PK
        uuid owner_id FK
        varchar engine_id FK
        varchar name
        boolean is_default
        timestamptz created_at
        timestamptz updated_at
    }

    threshold_rules {
        uuid id PK
        uuid profile_id FK
        uuid metric_definition_id FK
        numeric warning_value
        numeric critical_value
        timestamptz created_at
        timestamptz updated_at
    }

    database_threshold_profiles {
        uuid monitored_database_id PK, FK
        uuid threshold_profile_id FK
        timestamptz created_at
        timestamptz updated_at
    }

    metric_samples {
        uuid id PK
        uuid monitored_database_id FK
        timestamptz collected_at
        boolean collection_succeeded
        text error_message
    }

    metric_values {
        uuid id PK
        uuid sample_id FK
        uuid metric_definition_id FK
        numeric numeric_value
    }

    health_assessments {
        uuid id PK
        uuid sample_id UK, FK
        integer score
        varchar status
        timestamptz evaluated_at
    }

    alerts {
        uuid id PK
        uuid monitored_database_id FK
        uuid sample_id FK
        uuid threshold_rule_id FK
        varchar deduplication_key
        varchar severity
        varchar status
        text message
        timestamptz resolved_at
        timestamptz created_at
        timestamptz updated_at
    }
```

---

## 2. Detalle Estructural por Tabla (13 Tablas)

### Tabla 1: `users`
Almacena las cuentas de usuarios de la plataforma con contraseñas protegidas mediante Argon2id y control de rol administrativo.

| Columna | Tipo de Dato | Nulo | Por Defecto | Llave | Descripción |
| :--- | :--- | :---: | :---: | :---: | :--- |
| `id` | `UUID` | NO | — | **PK** | Identificador único del usuario (UUID v4). |
| `email` | `VARCHAR(320)` | NO | — | **UK** | Correo electrónico normalizado de inicio de sesión (único). |
| `password_hash` | `VARCHAR(255)` | NO | — | — | Contraseña hasheada mediante **Argon2id**. |
| `is_active` | `BOOLEAN` | NO | `TRUE` | — | Estado operativo de la cuenta. |
| `is_admin` | `BOOLEAN` | NO | `FALSE` | — | Bandera de acceso al panel global de auditoría administrativa (migración `0008`). |
| `created_at` | `TIMESTAMPTZ` | NO | `NOW()` | — | Fecha y hora de registro en UTC. |
| `updated_at` | `TIMESTAMPTZ` | NO | `NOW()` | — | Fecha y hora de última modificación. |

* **Restricciones / Índices:** `ix_users_email` (`UNIQUE` sobre `email`).

---

### Tabla 2: `audit_logs`
Bitácora inmutable de accesos, visitas, operaciones de bases de datos, cambios de umbrales y comandos de integraciones (migraciones `0008` y `0009`).

| Columna | Tipo de Dato | Nulo | Por Defecto | Llave | Descripción |
| :--- | :--- | :---: | :---: | :---: | :--- |
| `id` | `UUID` | NO | — | **PK** | Identificador único del evento de auditoría. |
| `actor_user_id` | `UUID` | SÍ | `NULL` | **FK** | Referencia a `users(id)` (`ON DELETE SET NULL`). |
| `action` | `VARCHAR(80)` | NO | — | — | Código de acción auditada (`auth.login`, `database.create`, `telegram.command`, etc.). |
| `resource_type` | `VARCHAR(80)` | NO | — | — | Tipo de recurso afectado (`user`, `monitored_database`, `alert`, `page`, etc.). |
| `resource_id` | `VARCHAR(120)` | SÍ | `NULL` | — | Identificador del recurso afectado. |
| `details` | `JSON` | SÍ | `NULL` | — | Metadatos no sensibles del evento (campos modificados, conteos, repositorio). |
| `client_ip` | `VARCHAR(45)` | SÍ | `NULL` | — | Dirección IPv4/IPv6 observada del cliente. |
| `channel` | `VARCHAR(16)` | SÍ | `NULL` | — | Canal de acceso (`web`, `vscode`, `telegram`, `api`). |
| `browser` | `VARCHAR(24)` | SÍ | `NULL` | — | Navegador o cliente detectado. |
| `device` | `VARCHAR(24)` | SÍ | `NULL` | — | Tipo de dispositivo (`desktop`, `mobile`, `bot`, `cli`). |
| `result` | `VARCHAR(16)` | SÍ | `NULL` | — | Resultado de la operación (`success`, `failure`, `received`). |
| `created_at` | `TIMESTAMPTZ` | NO | `NOW()` | — | Marca temporal del evento en UTC. |

* **Índices:** `ix_audit_logs_actor_user_id`, `ix_audit_logs_action`, `ix_audit_logs_created_at`.

---

### Tabla 3: `database_engines`
Catálogo maestro de motores NoSQL y en memoria soportados en V1.0.

| Columna | Tipo de Dato | Nulo | Por Defecto | Llave | Descripción |
| :--- | :--- | :---: | :---: | :---: | :--- |
| `id` | `VARCHAR(40)` | NO | — | **PK** | Identificador técnico del motor (`mongodb`, `redis`). |
| `display_name` | `VARCHAR(80)` | NO | — | **UK** | Nombre legible comercial (`MongoDB`, `Redis`). |
| `is_enabled` | `BOOLEAN` | NO | `TRUE` | — | Habilitación del motor en la plataforma. |

---

### Tabla 4: `monitored_databases`
Instancias registradas por cada usuario para monitoreo continuo, con credenciales cifradas y configuración aislada de notificaciones.

| Columna | Tipo de Dato | Nulo | Por Defecto | Llave | Descripción |
| :--- | :--- | :---: | :---: | :---: | :--- |
| `id` | `UUID` | NO | — | **PK** | Identificador único de la instancia monitoreada. |
| `owner_id` | `UUID` | NO | — | **FK** | Referencia a `users(id)` (`ON DELETE CASCADE`, aislamiento multiusuario). |
| `engine_id` | `VARCHAR(40)` | NO | — | **FK** | Referencia a `database_engines(id)` (`ON DELETE RESTRICT`). |
| `name` | `VARCHAR(120)` | NO | — | — | Nombre asignado por el usuario a la instancia. |
| `connection_uri_encrypted` | `TEXT` | NO | — | — | URI de conexión cifrada en reposo con **Fernet (AES-128-CBC + HMAC-SHA256)**. |
| `is_enabled` | `BOOLEAN` | NO | `TRUE` | — | Activa o pausa la instancia. |
| `telegram_notifications_enabled` | `BOOLEAN` | NO | `FALSE` | — | Habilita alertas hacia Telegram (migración `0006`). |
| `telegram_chat_id` | `VARCHAR(100)` | SÍ | `NULL` | — | Chat ID de usuario, grupo o canal destino. |
| `telegram_bot_token_encrypted` | `TEXT` | SÍ | `NULL` | — | Bot Token personalizado cifrado con Fernet. |
| `notify_on_warning` | `BOOLEAN` | NO | `FALSE` | — | Envía alertas en transiciones a `warning`. |
| `notify_on_critical` | `BOOLEAN` | NO | `TRUE` | — | Envía alertas en transiciones a `critical`. |
| `notify_on_recovery` | `BOOLEAN` | NO | `TRUE` | — | Envía aviso de recuperación cuando el estado vuelve a `healthy`. |
| `github_issues_enabled` | `BOOLEAN` | NO | `FALSE` | — | Habilita creación automática de GitHub Issues ante alertas críticas (migración `0007`). |
| `github_repository` | `VARCHAR(200)` | SÍ | `NULL` | — | Repositorio normalizado en formato `owner/repo`. |
| `github_token_encrypted` | `TEXT` | SÍ | `NULL` | — | Personal Access Token (PAT) de GitHub cifrado con Fernet. |
| `created_at` | `TIMESTAMPTZ` | NO | `NOW()` | — | Fecha de registro. |
| `updated_at` | `TIMESTAMPTZ` | NO | `NOW()` | — | Fecha de última modificación. |

* **Restricciones / Índices:** `uq_monitored_database_owner_engine_name` (`UNIQUE (owner_id, engine_id, name)`), `ix_monitored_databases_owner_id`.

---

### Tabla 5: `monitoring_schedules`
Planificador concurrente 1:1 para reserva atómica de tareas por workers mediante arrendamientos (*leases*) y `SELECT ... FOR UPDATE OF monitoring_schedules SKIP LOCKED`.

| Columna | Tipo de Dato | Nulo | Por Defecto | Llave | Descripción |
| :--- | :--- | :---: | :---: | :---: | :--- |
| `id` | `UUID` | NO | — | **PK** | Identificador único de la programación. |
| `monitored_database_id` | `UUID` | NO | — | **UK, FK** | Referencia 1:1 a `monitored_databases(id)` (`ON DELETE CASCADE`). |
| `interval_seconds` | `INTEGER` | NO | `30` | — | Frecuencia de recolección en segundos (`CHECK >= 10`). |
| `is_enabled` | `BOOLEAN` | NO | `TRUE` | — | Habilita o pausa la ejecución programada. |
| `next_run_at` | `TIMESTAMPTZ` | NO | `NOW()` | — | Marca temporal del próximo ciclo vencido. |
| `last_run_at` | `TIMESTAMPTZ` | SÍ | `NULL` | — | Última ejecución completada. |
| `lease_owner` | `VARCHAR(120)` | SÍ | `NULL` | — | Identificador del worker que mantiene el arrendamiento activo. |
| `lease_expires_at` | `TIMESTAMPTZ` | SÍ | `NULL` | — | Expiración del arrendamiento para tolerancia a fallos. |
| `last_error` | `TEXT` | SÍ | `NULL` | — | Diagnóstico seguro del último fallo de ejecución del worker. |
| `created_at` | `TIMESTAMPTZ` | NO | `NOW()` | — | Fecha de creación. |
| `updated_at` | `TIMESTAMPTZ` | NO | `NOW()` | — | Fecha de última actualización. |

* **Check Constraints / Índices:** `ck_monitoring_schedule_minimum_interval` (`interval_seconds >= 10`), `UNIQUE (monitored_database_id)`, `ix_monitoring_schedules_due (is_enabled, next_run_at)`.

---

### Tabla 6: `metric_definitions`
Catálogo maestro de las **47 métricas técnicas normalizadas** (20 de MongoDB y 27 de Redis, sembradas en migraciones `0001`, `0004` y `0005`).

| Columna | Tipo de Dato | Nulo | Por Defecto | Llave | Descripción |
| :--- | :--- | :---: | :---: | :---: | :--- |
| `id` | `UUID` | NO | — | **PK** | Identificador único de la definición. |
| `engine_id` | `VARCHAR(40)` | NO | — | **FK** | Referencia a `database_engines(id)` (`ON DELETE CASCADE`). |
| `code` | `VARCHAR(100)` | NO | — | — | Código normalizado (`memory_usage_percent`, `connections_usage_percent`, etc.). |
| `display_name` | `VARCHAR(120)` | NO | — | — | Nombre legible para la UI. |
| `unit` | `VARCHAR(30)` | NO | — | — | Unidad (`percent`, `MB`, `bytes`, `clients`, `seconds`, etc.). |
| `alert_direction` | `VARCHAR(10)` | NO | — | — | Dirección de severidad (`above` o `below`). |
| `description` | `TEXT` | SÍ | `NULL` | — | Descripción técnica de la métrica. |
| `is_enabled` | `BOOLEAN` | NO | `TRUE` | — | Habilitación de la métrica en recolección. |
| `created_at` | `TIMESTAMPTZ` | NO | `NOW()` | — | Fecha de creación. |
| `updated_at` | `TIMESTAMPTZ` | NO | `NOW()` | — | Fecha de actualización. |

* **Restricciones:** `uq_metric_definition_engine_code` (`UNIQUE (engine_id, code)`), `ck_metric_definition_alert_direction` (`alert_direction IN ('above', 'below')`).

---

### Tabla 7: `threshold_profiles`
Perfiles reutilizables de umbrales por usuario y motor. Al personalizar una instancia se clona un perfil exclusivo para no afectar otras instancias.

| Columna | Tipo de Dato | Nulo | Por Defecto | Llave | Descripción |
| :--- | :--- | :---: | :---: | :---: | :--- |
| `id` | `UUID` | NO | — | **PK** | Identificador del perfil. |
| `owner_id` | `UUID` | NO | — | **FK** | Referencia a `users(id)` (`ON DELETE CASCADE`). |
| `engine_id` | `VARCHAR(40)` | NO | — | **FK** | Referencia a `database_engines(id)` (`ON DELETE CASCADE`). |
| `name` | `VARCHAR(100)` | NO | — | — | Nombre del perfil (`Predeterminado` o personalizado). |
| `is_default` | `BOOLEAN` | NO | `FALSE` | — | Marca el perfil predeterminado por `(owner_id, engine_id)`. |
| `created_at` | `TIMESTAMPTZ` | NO | `NOW()` | — | Fecha de creación. |
| `updated_at` | `TIMESTAMPTZ` | NO | `NOW()` | — | Fecha de actualización. |

* **Restricciones / Índices:** `uq_threshold_profile_owner_engine_name`, índice único parcial `uq_threshold_profiles_default_per_engine_owner` (`WHERE is_default = TRUE`).

---

### Tabla 8: `threshold_rules`
Reglas numéricas individuales asociadas a una métrica dentro de un perfil de umbrales.

| Columna | Tipo de Dato | Nulo | Por Defecto | Llave | Descripción |
| :--- | :--- | :---: | :---: | :---: | :--- |
| `id` | `UUID` | NO | — | **PK** | Identificador de la regla. |
| `profile_id` | `UUID` | NO | — | **FK** | Referencia a `threshold_profiles(id)` (`ON DELETE CASCADE`). |
| `metric_definition_id` | `UUID` | NO | — | **FK** | Referencia a `metric_definitions(id)` (`ON DELETE RESTRICT`). |
| `warning_value` | `NUMERIC(18,6)` | NO | — | — | Umbral numérico de advertencia (*Warning*). |
| `critical_value` | `NUMERIC(18,6)` | NO | — | — | Umbral numérico crítico (*Critical*). |
| `created_at` | `TIMESTAMPTZ` | NO | `NOW()` | — | Fecha de creación. |
| `updated_at` | `TIMESTAMPTZ` | NO | `NOW()` | — | Fecha de actualización. |

* **Restricciones:** `uq_threshold_rule_profile_metric` (`UNIQUE (profile_id, metric_definition_id)`).

---

### Tabla 9: `database_threshold_profiles`
Tabla de asociación 1:1 que vincula cada instancia monitoreada con su perfil de umbrales vigente.

| Columna | Tipo de Dato | Nulo | Por Defecto | Llave | Descripción |
| :--- | :--- | :---: | :---: | :---: | :--- |
| `monitored_database_id` | `UUID` | NO | — | **PK, FK** | Referencia a `monitored_databases(id)` (`ON DELETE CASCADE`). |
| `threshold_profile_id` | `UUID` | NO | — | **FK** | Referencia a `threshold_profiles(id)` (`ON DELETE RESTRICT`). |
| `created_at` | `TIMESTAMPTZ` | NO | `NOW()` | — | Fecha de asignación. |
| `updated_at` | `TIMESTAMPTZ` | NO | `NOW()` | — | Fecha de actualización. |

---

### Tabla 10: `metric_samples`
Encabezado histórico inmutable (*append-only*) de cada ciclo de recolección ejecutado.

| Columna | Tipo de Dato | Nulo | Por Defecto | Llave | Descripción |
| :--- | :--- | :---: | :---: | :---: | :--- |
| `id` | `UUID` | NO | — | **PK** | Identificador único de la muestra. |
| `monitored_database_id` | `UUID` | NO | — | **FK** | Referencia a `monitored_databases(id)` (`ON DELETE CASCADE`). |
| `collected_at` | `TIMESTAMPTZ` | NO | — | — | Marca temporal exacta de recolección en UTC provista por el servicio. |
| `collection_succeeded` | `BOOLEAN` | NO | — | — | Indica si la lectura remota tuvo éxito. |
| `error_message` | `TEXT` | SÍ | `NULL` | — | Diagnóstico seguro (sin credenciales) cuando falla la recolección. |

* **Índices:** `ix_metric_samples_database_collected` (`monitored_database_id, collected_at`).

---

### Tabla 11: `metric_values`
Valores numéricos atómicos por métrica dentro de una muestra (cumplimiento estricto de 1FN/3FN).

| Columna | Tipo de Dato | Nulo | Por Defecto | Llave | Descripción |
| :--- | :--- | :---: | :---: | :---: | :--- |
| `id` | `UUID` | NO | — | **PK** | Identificador del valor atómico. |
| `sample_id` | `UUID` | NO | — | **FK** | Referencia a `metric_samples(id)` (`ON DELETE CASCADE`). |
| `metric_definition_id` | `UUID` | NO | — | **FK** | Referencia a `metric_definitions(id)` (`ON DELETE RESTRICT`). |
| `numeric_value` | `NUMERIC(20,6)` | NO | — | — | Valor numérico normalizado recolectado. |

* **Restricciones:** `uq_metric_value_sample_definition` (`UNIQUE (sample_id, metric_definition_id)`).

---

### Tabla 12: `health_assessments`
Resultado consolidado del motor determinista de puntaje de salud (0 a 100) para cada muestra.

| Columna | Tipo de Dato | Nulo | Por Defecto | Llave | Descripción |
| :--- | :--- | :---: | :---: | :---: | :--- |
| `id` | `UUID` | NO | — | **PK** | Identificador de la evaluación. |
| `sample_id` | `UUID` | NO | — | **UK, FK** | Referencia 1:1 a `metric_samples(id)` (`ON DELETE CASCADE`). |
| `score` | `INTEGER` | NO | — | — | Puntaje determinista entre `0` y `100`. |
| `status` | `VARCHAR(20)` | NO | — | — | Estado (`healthy`, `warning`, `critical`, `unknown`). |
| `evaluated_at` | `TIMESTAMPTZ` | NO | — | — | Fecha de cálculo de la evaluación en UTC. |

* **Check Constraints:** `ck_health_assessment_score_range` (`score >= 0 AND score <= 100`), `ck_health_assessment_status` (`status IN ('healthy', 'warning', 'critical', 'unknown')`).

---

### Tabla 13: `alerts`
Ciclo de vida de incidentes generados por violación de umbrales, pérdida de conectividad o incidencias forenses sanitizadas.

| Columna | Tipo de Dato | Nulo | Por Defecto | Llave | Descripción |
| :--- | :--- | :---: | :---: | :---: | :--- |
| `id` | `UUID` | NO | — | **PK** | Identificador único de la alerta. |
| `monitored_database_id` | `UUID` | NO | — | **FK** | Referencia a `monitored_databases(id)` (`ON DELETE CASCADE`). |
| `sample_id` | `UUID` | SÍ | `NULL` | **FK** | Muestra que originó o actualizó el incidente (`ON DELETE SET NULL`). |
| `threshold_rule_id` | `UUID` | SÍ | `NULL` | **FK** | Regla de umbral disparadora (`ON DELETE SET NULL`). |
| `deduplication_key` | `VARCHAR(160)` | NO | — | — | Clave estable de condición para evitar alertas duplicadas activas (migración `0003`). |
| `severity` | `VARCHAR(20)` | NO | — | — | Severidad (`warning`, `critical`). |
| `status` | `VARCHAR(20)` | NO | `'open'` | — | Estado (`open`, `acknowledged`, `resolved`). |
| `message` | `TEXT` | NO | — | — | Mensaje descriptivo del incidente sin exposición de datos sensibles. |
| `resolved_at` | `TIMESTAMPTZ` | SÍ | `NULL` | — | Marca temporal de resolución automática. |
| `created_at` | `TIMESTAMPTZ` | NO | `NOW()` | — | Fecha de creación. |
| `updated_at` | `TIMESTAMPTZ` | NO | `NOW()` | — | Última actualización. |

* **Check Constraints:** `ck_alert_severity`, `ck_alert_status`.
* **Índices:** `ix_alerts_database_status (monitored_database_id, status)` e índice único parcial `uq_alerts_active_deduplication` sobre `(monitored_database_id, deduplication_key) WHERE status IN ('open', 'acknowledged')`.

---

## 3. Matriz Consolidada de Integridad Referencial (Claves Foráneas y Cascadas)

El motor PostgreSQL aplica las reglas referenciales directamente a nivel DDL (con `passive_deletes=True` en SQLAlchemy 2.0) para garantizar atomicidad y eliminaciones sin recorrido fila por fila en aplicación:

| Tabla Origen | Columna FK | Tabla Referenciada | Acción `ON DELETE` | Propósito Operativo |
| :--- | :--- | :--- | :---: | :--- |
| `audit_logs` | `actor_user_id` | `users(id)` | `SET NULL` | Preserva trazabilidad histórica de auditoría aunque se elimine un usuario. |
| `monitored_databases` | `owner_id` | `users(id)` | `CASCADE` | Elimina instancias asociadas al dar de baja a su propietario. |
| `monitored_databases` | `engine_id` | `database_engines(id)` | `RESTRICT` | Impide borrar un motor mientras existan instancias registradas. |
| `monitoring_schedules` | `monitored_database_id` | `monitored_databases(id)` | `CASCADE` | Limpia la programación 1:1 al eliminar la instancia monitoreada. |
| `metric_definitions` | `engine_id` | `database_engines(id)` | `CASCADE` | Vincula el catálogo de métricas a la existencia del motor. |
| `threshold_profiles` | `owner_id` | `users(id)` | `CASCADE` | Elimina perfiles personalizados pertenecientes al usuario. |
| `threshold_profiles` | `engine_id` | `database_engines(id)` | `CASCADE` | Mantiene consistencia con el catálogo de motores. |
| `threshold_rules` | `profile_id` | `threshold_profiles(id)` | `CASCADE` | Elimina las reglas al eliminar un perfil de umbrales sin uso. |
| `threshold_rules` | `metric_definition_id` | `metric_definitions(id)` | `RESTRICT` | Protege definiciones de métricas referenciadas por reglas. |
| `database_threshold_profiles` | `monitored_database_id` | `monitored_databases(id)` | `CASCADE` | Desvincula el perfil en cascada al borrar la instancia. |
| `database_threshold_profiles` | `threshold_profile_id` | `threshold_profiles(id)` | `RESTRICT` | Impide borrar un perfil mientras siga asignado a una instancia. |
| `metric_samples` | `monitored_database_id` | `monitored_databases(id)` | `CASCADE` | Borra en bloque las cabeceras históricas al eliminar la instancia. |
| `metric_values` | `sample_id` | `metric_samples(id)` | `CASCADE` | Borra atómicamente los valores numéricos de cada muestra eliminada. |
| `metric_values` | `metric_definition_id` | `metric_definitions(id)` | `RESTRICT` | Impide eliminar métricas con valores históricos registrados. |
| `health_assessments` | `sample_id` | `metric_samples(id)` | `CASCADE` | Elimina la evaluación 1:1 junto con su muestra. |
| `alerts` | `monitored_database_id` | `monitored_databases(id)` | `CASCADE` | Elimina el historial de alertas al borrar la instancia monitoreada. |
| `alerts` | `sample_id` | `metric_samples(id)` | `SET NULL` | Desacopla la muestra de referencia sin romper integridad transaccional. |
| `alerts` | `threshold_rule_id` | `threshold_rules(id)` | `SET NULL` | Conserva alertas históricas si cambia o se reemplaza un perfil de reglas. |

---

## 4. Cumplimiento de Normalización (1FN, 2FN y 3FN) y Control de Versiones

1. **Primera Forma Normal (1FN):** Ninguna tabla almacena listas separadas por comas ni columnas repetidas por métrica (`metric_1`, `metric_2`). Cada medición recolectada se descompone en filas atómicas dentro de `metric_values (sample_id, metric_definition_id, numeric_value)`. *(El campo `audit_logs.details` almacena únicamente contexto diagnóstico inmutable de auditoría sin participar en claves ni joins operativos).*
2. **Segunda Forma Normal (2FN):** Todas las tablas poseen claves primarias simples (`UUID` o código natural `database_engines.id`), y en las restricciones compuestas (`uq_metric_value_sample_definition`, `uq_threshold_rule_profile_metric`) los atributos no clave (`numeric_value`, `warning_value`, `critical_value`) dependen funcionalmente de la totalidad de la combinación candidata.
3. **Tercera Forma Normal (3FN):** No existen dependencias transitivas entre atributos no clave:
   - Los metadatos de métricas (`display_name`, `unit`, `alert_direction`) residen exclusivamente en `metric_definitions`, nunca duplicados en `metric_values` ni `threshold_rules`.
   - El puntaje y estado de salud (`score`, `status`) se separan de la cabecera de recolección (`metric_samples`) en `health_assessments`.
   - El estado operativo del worker (`next_run_at`, `lease_owner`, `lease_expires_at`) se aísla en `monitoring_schedules` sin contaminar la entidad de dominio `monitored_databases`.
4. **Tablas de Control de Migraciones:** En tiempo de despliegue existen adicionalmente las tablas técnicas de versionado de esquema `alembic_version` (migraciones runtime `0001`–`0009`) y `databasechangelog` / `databasechangeloglock` (pipeline automatizado de auditoría Liquibase `01`–`08`).
