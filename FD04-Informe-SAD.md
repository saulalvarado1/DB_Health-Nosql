<center>

![logo-upt](./media/logo-upt.png)

**UNIVERSIDAD PRIVADA DE TACNA**  
**FACULTAD DE INGENIERÍA**  
**Escuela Profesional de Ingeniería de Sistemas**

# **INFORME DE ARQUITECTURA DE SOFTWARE — SAD (FD04)**
## **DB Health Monitor: Plataforma Multi-Inquilino de Observabilidad Proactiva y Diagnóstico de Salud para Bases de Datos NoSQL (MongoDB y Redis)**

**Curso:** SI-783 Base de Datos II (2026-II)  
**Docente:** Mag. Ing. Patrick Josué Cuadros Quiroga  
**Grupo:** Grupo 3  

**Integrantes:**  
- **ESTEBAN RAMOS, ANA CECILIA** (`2023078688`)  
- **ALVARADO URBANO, SAÚL JOSÉ** (`2023078332`)  

**Tacna – Perú**  
**2026**

</center>

---

## Control de Versiones

| Versión | Hecha por | Revisada por | Aprobada por | Fecha | Motivo |
| :---: | :---: | :---: | :---: | :---: | :--- |
| 1.0 | Grupo 3 (SAJAU / ACER) | Grupo 3 | Docente | 10/12/2026 | Documento oficial de Arquitectura de Software (SAD) para DB Health Monitor v1.0 |

---

## 1. Estilo Arquitectónico: Monolito Modular + Puertos y Adaptadores

**DB Health Monitor** adopta el patrón de **Monolito Modular** con separación estricta de capas y principios de **Arquitectura Hexagonal (Ports & Adapters)**. Esta decisión evita la sobrecarga operativa de microservicios mientras garantiza fronteras limpias entre HTTP, casos de uso, persistencia relacional y conectores específicos de motor.

```mermaid
flowchart TB
    subgraph Clientes
        Web["React 19 + TypeScript SPA"]
        VSCode["Extensión VS Code v1.3.0\n+ @dbhealth Copilot"]
        TelegramUser["DBA en Telegram"]
    end

    subgraph Edge["Proxy / DMZ"]
        Nginx["Nginx Unprivileged (:8080)\nCSP + HSTS + Reverse Proxy"]
    end

    subgraph Backend["Monolito Modular (FastAPI / Python 3.13)"]
        API["Capa API\nroutes / schemas / presenters / access_audit"]
        Services["Capa Servicios\nmonitoring / health_score / alerts / audit / notifications / github_issues"]
        Domain["Dominio\nDatabaseConnector (ABC) / commands / errors / enums"]
        Repos["Repositorios SQLAlchemy 2.0"]
        Connectors["Conectores Read-Only + network_safety.py\nMongoDBConnector / RedisConnector"]
        Worker["Background Worker\nMonitoringWorker + MultiBotTelegramManager"]
    end

    subgraph Persistencia["Persistencia Plataforma"]
        PG[("PostgreSQL (13 tablas 3FN)")]
    end

    subgraph Externos["Servicios y BD Monitoreadas"]
        Mongo[("MongoDB\n(ping / serverStatus / currentOp)")]
        Redis[("Redis\n(PING / INFO / SLOWLOG)")]
        Google["Google OAuth 2.0"]
        TGAPI["Telegram Bot API"]
        GHAPI["GitHub Issues API"]
    end

    Web --> Nginx
    VSCode --> Nginx
    Nginx --> API
    API --> Services
    Services --> Domain
    Services --> Repos
    Repos --> PG
    Worker --> Repos
    Worker --> Services
    Services --> Connectors
    Connectors --> Mongo
    Connectors --> Redis
    API --> Google
    Services --> TGAPI
    TelegramUser <--> TGAPI
    Services --> GHAPI
```

---

## 2. Vista Lógica (Capas y Módulos del Backend y Frontend)

### Backend (`backend/app/`)
- **`api/`**: enrutamiento REST (`/api/v1/*`), validación de esquemas Pydantic v2, presenters que jamás exponen secretos (`presenters.py`), dependencias JWT/Admin (`dependencies.py`) y auditoría automática de origen (`access_audit.py`).
- **`core/`**: configuración validada con Pydantic Settings (`config.py`), motor SQLAlchemy (`database.py`), hashing Argon2id + JWT HS256 (`security.py`), cifrado Fernet (`secrets.py`), normalización de repos GitHub (`github.py`) y formato horario Perú UTC-5 (`time.py`).
- **`domain/`**: entidades/enums (`HealthStatus`, `DatabaseEngine`, `AlertStatus`), comandos inmutables (`commands.py`), errores de dominio (`errors.py`) y puerto `DatabaseConnector` (`ports.py`).
- **`services/`**: lógica agnóstica al motor (`health_score.py`, `metric_diagnostics.py`, `monitoring.py`, `alerts.py`, `thresholds.py`, `database_registry.py`, `history.py`, `reports.py`, `audit.py`, `notifications.py`, `telegram_bot.py`, `github_issues.py`).
- **`infrastructure/`**: modelos ORM (`persistence/models.py`), repositorios (`repositories/*`), conectores (`connectors/mongodb.py`, `connectors/redis.py`, `connectors/registry.py`) y defensa SSRF (`connectors/network_safety.py`).
- **`workers/`**: demonio de ejecución concurrente (`monitoring.py`).

### Frontend (`frontend/src/`)
- SPA en **React 19 + TypeScript 5.9 + Vite 8**, sin dependencias pesadas de UI/gráficos (gráficos SVG propios en `HealthChart.tsx`, CSS modular con variables en `styles.css`).
- Capas claras: `core/` (entorno, formato `es-PE`, errores, `token-store.ts`), `api/` (`contracts.ts`, `http-client.ts`, `resources.ts`), `auth/` (`AuthContext.tsx`), `hooks/` (`useAutoRefresh.ts`), `services/` (`dashboard.ts`), `components/` y 9 páginas (`pages/*`).

---

## 3. Vista de Procesos y Concurrencia

```mermaid
sequenceDiagram
    participant W as MonitoringWorker
    participant PG as PostgreSQL (3FN)
    participant C as Connector (Mongo/Redis)
    participant Ext as Telegram / GitHub

    W->>PG: SELECT ... FROM monitoring_schedules FOR UPDATE OF monitoring_schedules SKIP LOCKED
    PG-->>W: Reserva lote (lease_owner, lease_expires_at)
    W->>C: validate_connection_uri() + collect_metrics() [read-only]
    C-->>W: Métricas normalizadas (20 Mongo / 27 Redis)
    W->>W: assess_metrics() -> Health Score (0-100) + inspect_incident() sanitizado
    W->>PG: INSERT metric_samples, metric_values, health_assessments + sync alerts + COMMIT
    W->>Ext: Despachar notificaciones/issues (fuera de transacción DB)
    W->>PG: UPDATE monitoring_schedules SET next_run_at=... WHERE id=... AND lease_owner=worker_id
```

---

## 4. Vista de Datos y Despliegue

- **Persistencia (3FN):** 13 tablas relacionales en PostgreSQL gestionadas con migraciones Alembic (`0001`–`0009`) y paridad en Liquibase (`01`–`08`). Ver diagrama ER y diccionario completo en [docs/data-dictionary.md](docs/data-dictionary.md).
- **Despliegue Contenerizado ([compose.yaml](compose.yaml)):**
  - 5 servicios aislados en dos redes Docker (`backend` privada y `edge` de entrada): `postgres`, `migrate` (one-shot `alembic upgrade head`), `api` (Uvicorn `:8000`), `worker` (Python daemon) y `frontend` (Nginx Unprivileged `:8080`).
  - Endurecimiento: `USER 10001`/`101`, `read_only: true`, `cap_drop: [ALL]`, `no-new-privileges:true`, `scram-sha-256`.
- **Infraestructura como Código (IaC):** [terraform/main.tf](terraform/main.tf) aprovisiona VPC, subred pública, Security Group (SSH cerrado por defecto), EC2 Ubuntu 24.04 con IMDSv2 obligatorio, EBS `gp3` cifrado y secretos autogenerados con clave Fernet URL-safe Base64.

---

## 5. Decisiones Arquitectónicas Clave (ADR)

| ADR | Decisión | Justificación |
| :---: | :--- | :--- |
| **ADR-01** | Monolito modular en lugar de microservicios | Equipo de 2 integrantes; elimina latencia y complejidad operativa de red preservando desacople interno. |
| **ADR-02** | Monitoreo *agentless* de solo lectura | Compatible con servicios gestionados (Atlas, Redis Cloud) sin privilegios administrativos ni riesgo de alterar datos cliente. |
| **ADR-03** | PostgreSQL `FOR UPDATE SKIP LOCKED` para workers | Evita introducir brokers adicionales (Celery/RabbitMQ) aprovechando garantías ACID nativas de PostgreSQL. |
| **ADR-04** | Defensa en profundidad (OAuth `aud`, SSRF guard, CSP, Zero-Trust) | Mitiga account takeover, escaneo de red interna, sockets `unix://`, fuga de PII en forensics y XSS. |
