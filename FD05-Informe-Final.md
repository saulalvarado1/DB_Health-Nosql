<center>

![logo-upt](./media/logo-upt.png)

**UNIVERSIDAD PRIVADA DE TACNA**  
**FACULTAD DE INGENIERÍA**  
**Escuela Profesional de Ingeniería de Sistemas**

# **INFORME FINAL DEL PROYECTO (FD05)**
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
| :---: | :--- | :--- | :--- | :---: | :--- |
| 1.0 | Grupo 3 (SAJAU) | Docente | Docente | 18/11/2026 | Primera versión consolidada |
| 2.0 | Grupo 3 (SAJAU / ACER) | Grupo 3 | Docente | 18/12/2026 | Actualización final con 13 tablas 3FN, dashboard de utilización y auditoría, endurecimiento de seguridad, VS Code v1.3.0 y 164 pruebas en verde |

---

# Índice General

1. [Resumen Ejecutivo](#1-resumen-ejecutivo)
2. [Objetivos Medibles del Proyecto y Cumplimiento](#2-objetivos-medibles-del-proyecto-y-cumplimiento)
3. [Arquitectura del Sistema y Tecnologías](#3-arquitectura-del-sistema-y-tecnologías)
4. [Modelo de Datos y Persistencia Relacional (13 Tablas 3FN)](#4-modelo-de-datos-y-persistencia-relacional-13-tablas-3fn)
5. [Seguridad Zero-Trust y Requisitos No Funcionales](#5-seguridad-zero-trust-y-requisitos-no-funcionales)
6. [Reto de Integraciones Externas y Visual Studio Code](#6-reto-de-integraciones-externas-y-visual-studio-code)
7. [Infraestructura, Automatizaciones CI/CD y Despliegue en Producción](#7-infraestructura-automatizaciones-cicd-y-despliegue-en-producción)
8. [Verificación de Calidad y Pruebas Automatizadas](#8-verificación-de-calidad-y-pruebas-automatizadas)
9. [Evidencias en Video y Validación de Usuarios](#9-evidencias-en-video-y-validación-de-usuarios)
10. [Conclusiones y Recomendaciones](#10-conclusiones-y-recomendaciones)

---

## 1. Resumen Ejecutivo

**DB Health Monitor (v1.0)** es una plataforma centralizada y multiusuario de observabilidad proactiva y diagnóstico determinista para **MongoDB** y **Redis**, desplegada en producción en **[https://dbhealth.alvarado1.tech](https://dbhealth.alvarado1.tech)**.

El sistema opera de forma **100 % agentless** y de **estricta solo lectura**, normalizando **47 métricas técnicas** (20 de MongoDB y 27 de Redis) cada 30 segundos (configurable de 10 s a 86 400 s) en un **Puntaje de Salud determinista (`0–100`)** con explicaciones claras por métrica. Cuando ocurre una degradación, despacha alertas deduplicadas a **Telegram**, abre tickets automáticos en **GitHub Issues**, ofrece telemetría en vivo dentro de **Visual Studio Code** (`Grupo3UPTFAING.db-health-monitor-nosql v1.3.0` + participante `@dbhealth` en GitHub Copilot + Agent Skill) y registra trazabilidad global en el panel de **Actividad Administrativa**, que además reconstruye en la vista **Actividad previa** el uso anterior a la puesta en marcha de la bitácora.

---

## 2. Objetivos Medibles del Proyecto y Cumplimiento

| Objetivo | Meta Medible | Resultado Verificado | Estado |
| :--- | :--- | :--- | :---: |
| **Catálogo de métricas y motor de salud** | Normalizar >= 40 métricas NoSQL con score determinista `0–100`. | **47 métricas normalizadas** (20 MongoDB + 27 Redis) con diagnóstico por umbral, heurística e informativo. | ✅ Cumplido |
| **Base de datos relacional en 3FN** | Esquema normalizado con migraciones versionadas y DRP < 5 s. | **13 tablas en 3FN** en PostgreSQL (9 migraciones Alembic + 8 changelogs Liquibase), backups `pg_dump -Fc` con SHA-256 y RTO < 5 s. | ✅ Cumplido |
| **Concurrencia sin duplicación** | Planificación segura multi-worker sin alertas repetidas. | `SELECT ... FOR UPDATE OF monitoring_schedules SKIP LOCKED`, validación `lease_owner` e índice único parcial de alertas activas. | ✅ Cumplido |
| **Seguridad Zero-Trust** | 0 exposición de secretos, defensa SSRF/OAuth/XSS y 0 escrituras en BD cliente. | Argon2id, Fernet, OAuth `aud` estricto, bloqueo SSRF/`unix://`, CSP sin `'unsafe-inline'` en `script-src`, forensics redactado y aislamiento multi-bot. | ✅ Cumplido |
| **Reto de integraciones + VS Code** | Integrar >= 3 herramientas externas y/o extensión VS Code + skill/agente. | **4 integraciones activas** (Telegram, GitHub Issues, Google OAuth 2.0, VS Code Marketplace v1.3.0) + `@dbhealth` Copilot + Agent Skill. | ✅ Cumplido |
| **Calidad automatizada** | Cobertura automatizada de backend, frontend, extensión y E2E. | **164 pruebas unitarias/lógicas en verde** (126 backend + 33 frontend + 5 VS Code) + integración real + E2E Playwright. | ✅ Cumplido |

---

## 3. Arquitectura del Sistema y Tecnologías

El sistema está implementado como un **Monolito Modular** con arquitectura de Puertos y Adaptadores ([FD04-Informe-SAD.md](FD04-Informe-SAD.md)):

- **Frontend:** SPA en **React 19.3 + TypeScript 5.9 + Vite 8**, servida sobre **Nginx Unprivileged** con cabeceras de seguridad (CSP estricta, HSTS, `X-Frame-Options: DENY`).
- **Backend API & Worker:** **Python 3.13 + FastAPI + SQLAlchemy 2.0 + Pydantic v2**, con worker autónomo (`app.workers.monitoring`).
- **Persistencia de Plataforma:** **PostgreSQL** (esquema de 13 tablas en 3FN gestionado con **Alembic** y respaldado con **Liquibase**).
- **Motores Monitoreados (Read-Only):** **MongoDB** (`pymongo`: `ping`, `serverStatus`, `currentOp`) y **Redis** (`redis-py`: `PING`, `INFO`, `SLOWLOG`).
- **Criptografía y Acceso:** Contraseñas con **Argon2id**, JWT **HS256**, credenciales/tokens cifrados con **Fernet (AES-128-CBC + HMAC-SHA256)** y **Google OAuth 2.0**.

---

## 4. Modelo de Datos y Persistencia Relacional (13 Tablas 3FN)

El esquema relacional cumple estrictamente la **Tercera Forma Normal (3FN)** y se documenta columna por columna en [docs/data-dictionary.md](docs/data-dictionary.md):

1. `users`: cuentas de usuarios (Argon2id + `is_admin`).
2. `audit_logs`: bitácora global de accesos, origen (`client_ip`, `channel`, `browser`, `device`, `result`) y operaciones administrativas.
3. `database_engines`: catálogo maestro de motores (`mongodb`, `redis`).
4. `monitored_databases`: instancias por propietario, URI cifrada y configuración aislada de Telegram y GitHub Issues.
5. `monitoring_schedules`: programación 1:1 y estado de arrendamiento concurrente (`lease_owner`, `lease_expires_at`, `last_error`).
6. `metric_definitions`: catálogo normalizado de 47 métricas operativas.
7. `threshold_profiles`: perfiles reutilizables por usuario y motor (índice único parcial de perfil predeterminado).
8. `threshold_rules`: reglas numéricas `warning_value` / `critical_value` (`Numeric(18, 6)`).
9. `database_threshold_profiles`: asignación 1:1 de perfil por instancia.
10. `metric_samples`: encabezado inmutable (*append-only*) de cada recolección.
11. `metric_values`: valores numéricos atómicos por muestra y métrica (1FN/3FN).
12. `health_assessments`: evaluación consolidada del Health Score (`0–100`) y estado.
13. `alerts`: ciclo de vida de alertas (`open`, `acknowledged`, `resolved`) con índice único parcial de deduplicación activa.

---

## 5. Seguridad Zero-Trust y Requisitos No Funcionales

- **Protección SSRF y sockets locales (`network_safety.py`):** bloqueo incondicional de `unix://`, rutas de socket codificadas y direcciones de metadatos cloud (`169.254.169.254`, `metadata.google.internal`), más control de redes privadas/locales mediante `ALLOW_PRIVATE_DB_HOSTS`.
- **Google OAuth 2.0 fail-closed:** rechaza solicitudes si `GOOGLE_CLIENT_ID` no está definido y verifica `email_verified`, `iss` y `aud`.
- **Aislamiento multi-inquilino en integraciones:** `GITHUB_TOKEN` global restringido a admins sobre el repositorio del sistema; `TELEGRAM_BOT_TOKEN` compartido controlado por `ALLOW_SHARED_TELEGRAM_BOT`; cada `TelegramBotListener` filtra por `telegram_notifications_enabled = TRUE` y compara su bot token propietario.
- **Privacidad forense:** `inspect_incident` redacta argumentos de `SLOWLOG` y filtros de `currentOp` para evitar fuga de PII hacia alertas, Telegram o GitHub Issues.
- **Contenedores endurecidos:** imágenes multi-stage no-root, `read_only: true`, `cap_drop: [ALL]`, `no-new-privileges:true` y autenticación `scram-sha-256`.

---

## 6. Reto de Integraciones Externas y Visual Studio Code

| Integración | Funcionalidad Implementada | Evidencia |
| :--- | :--- | :--- |
| **Visual Studio Code (Marketplace)** | Extensión publicada (`Grupo3UPTFAING.db-health-monitor-nosql v1.3.0`) con Status Bar, Activity Bar, Webview de tendencia con CSP/escape XSS, participante `@dbhealth` en GitHub Copilot (`/status`, `/alerts`, `/diagnose`) y 2 LM Tools de solo lectura. | [`vscode-extension/`](vscode-extension/) · [Marketplace](https://marketplace.visualstudio.com/items?itemName=Grupo3UPTFAING.db-health-monitor-nosql) |
| **Agent Skill de IA** | Definición estructurada de endpoints de solo lectura y heurísticas de diagnóstico para agentes de IA. | [`.vscode/skills/dbhealth.md`](.vscode/skills/dbhealth.md) |
| **Telegram Bot API** | Alertas push deduplicadas (`warning`, `critical`, `recovery`), comandos `/status`, `/alerts`, `/ping`, `/help` y botones interactivos `status:` y `ack:`. | [`backend/app/services/telegram_bot.py`](backend/app/services/telegram_bot.py) |
| **GitHub Issues API** | Creación automatizada de incidentes críticos con telemetría y normalización de repositorios `owner/repo`. | [`backend/app/services/github_issues.py`](backend/app/services/github_issues.py) |
| **Google Cloud OAuth 2.0** | Inicio de sesión federado en producción bajo HTTPS. | [`backend/app/api/routes/authentication.py`](backend/app/api/routes/authentication.py) |

---

## 7. Infraestructura, Automatizaciones CI/CD y Despliegue en Producción

- **Producción en Vivo:** [https://dbhealth.alvarado1.tech](https://dbhealth.alvarado1.tech) · Health Check: [https://dbhealth.alvarado1.tech/api/v1/health](https://dbhealth.alvarado1.tech/api/v1/health)
- **Portal de Documentación y Diagramas (GitHub Pages):** [https://upt-faing-epis.github.io/si783-2026-ii-si783-2026-ii-proyecto-group-3/](https://upt-faing-epis.github.io/si783-2026-ii-si783-2026-ii-proyecto-group-3/)
- **Infraestructura como Código (Terraform AWS):** [`terraform/main.tf`](terraform/main.tf) (VPC, subred, SG con SSH cerrado por defecto, EC2 `t3.small` con IMDSv2 obligatorio, EBS `gp3` cifrado y secretos autogenerados con Fernet URL-safe Base64).
- **Pipelines Automatizados (`.github/workflows/`):**
  - `ci.yml`: Ruff + Alembic + Pytest (backend), ESLint + Vitest + Build (frontend), `npm test` (extensión VS Code) y verificación de Dockerfiles.
  - `terraform.yml`: `terraform fmt`/`validate`, `terraform test` (2 escenarios superados) y reporte automático de costos mensuales (`report_plan.py` / `COSTOS_ESTIMACION.md`).
  - `liquibase.yml`: Aplicación de 8 changelogs XML sobre PostgreSQL 18 y generación automática de reporte desde `DATABASECHANGELOG` (`changesets.csv`).
  - `backup.yml`: Respaldo `pg_dump -Fc`, verificación criptográfica SHA-256, simulacro automático de restauración DRP (`recovery-drill.sh`) y reporte de ejecución.
  - `release.yml` + `deploy.yml`: Publicación verificada de Release por tag `v*` encadenada mediante `workflow_call` al despliegue SSH en VPS con migraciones Alembic y verificación de `/api/v1/health/ready`.
  - `docs-automation.yml`: Sincronización automática en `README.md` de los diagramas de Componentes, Despliegue, Clases, DER y resumen del Diccionario de Datos desde AST.
  - `pages.yml`: Generación del detalle de cada clase, método y propiedad (`docs/technical-specification.md`) y despliegue automático a GitHub Pages.

---

## 8. Verificación de Calidad y Pruebas Automatizadas

| Capa | Herramienta | Resultado Verificado | Estado |
| :--- | :--- | :--- | :---: |
| **Backend Unit, Security & Logic** | Pytest + Ruff | **126 passed** (0 errores Ruff) | ✅ 100 % |
| **Backend Integración Real** | Pytest + PostgreSQL / MongoDB / Redis | Pruebas de aislamiento multi-tenant y concurrencia `SKIP LOCKED` | ✅ Verificado |
| **Frontend Lint, Unit & Build** | ESLint + Vitest + `tsc -b` + Vite | **33 passed** (9 archivos), 0 errores TS/ESLint, build OK | ✅ 100 % |
| **Extensión VS Code** | `node --test` (`npm test`) | **5 passed** (manifest, formatters, Copilot, serie histórica y XSS/CSP) | ✅ 100 % |
| **Pruebas E2E** | Playwright + Docker (`compose.e2e.yaml`) | Flujo completo de registro, MongoDB/Redis reales, alertas y pausa/eliminación | ✅ Sincronizado |
| **Backups & DRP** | `backup.ps1` / `restore.ps1` + CI | Sintaxis verificada + `recovery-drill.sh` + validación SHA-256 | ✅ Verificado |
| **Dashboard de Utilización del Producto** | `/admin/activity` (`AdminActivityPage.tsx`) | Resumen de usuarios activos, pantallas más visitadas, métricas por cuenta, canales (`web`, `vscode`, `telegram`, `api`) y actividad previa | ✅ Operativo |

---

## 9. Evidencias en Video y Validación de Usuarios

- **Video de Explicación / Venta de la Aplicación (máx. 10 min):** *(Insertar enlace oficial de YouTube / Drive una vez publicado)*
- **50 Videos de Clientes Utilizando y Explicando la Aplicación:** *(Insertar enlace a la carpeta/playlist pública de evidencias de User Testing)*

---

## 10. Conclusiones y Recomendaciones

### 10.1 Conclusiones
1. Se implementó y desplegó en producción **DB Health Monitor V1.0**, cumpliendo todos los requerimientos funcionales, no funcionales, de seguridad, base de datos 3FN e integraciones de SI-783 Base de Datos II.
2. El modelo de 13 tablas en PostgreSQL junto con `SKIP LOCKED`, deduplicación parcial de alertas y auditoría global garantiza consistencia transaccional y trazabilidad completa.
3. El endurecimiento de seguridad (OAuth `aud`, defensa SSRF/`unix://`, aislamiento multi-tenant en GitHub/Telegram, sanitización forense y CSP estricta) y las **164 pruebas automatizadas** en verde respaldan su operación confiable.

### 10.2 Recomendaciones
1. Configurar la rotación periódica de `CREDENTIALS_ENCRYPTION_KEY` y almacenamiento externo (S3/object storage) para los respaldos diarios.
2. En futuras iteraciones (V2.0), evaluar el soporte para nuevos conectores (como Valkey o MongoDB Sharded Clusters avanzados) manteniendo el mismo núcleo de evaluación agnóstico al motor.
