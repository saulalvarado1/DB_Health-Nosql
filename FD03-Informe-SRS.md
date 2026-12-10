<center>

![logo-upt](./media/logo-upt.png)

**UNIVERSIDAD PRIVADA DE TACNA**  
**FACULTAD DE INGENIERÍA**  
**Escuela Profesional de Ingeniería de Sistemas**

# **ESPECIFICACIÓN DE REQUERIMIENTOS DE SOFTWARE — SRS (FD03)**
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
| 1.0 | Grupo 3 (SAJAU / ACER) | Grupo 3 | Docente | 10/12/2026 | Especificación oficial SRS conforme a ISO/IEC/IEEE 29148 para DB Health Monitor v1.0 |

---

## 1. Propósito y Alcance
Este documento especifica de forma verificable los **Requerimientos Funcionales (RF)**, **Requisitos No Funcionales (RNF)**, actores, reglas de negocio y criterios de aceptación de **DB Health Monitor V1.0**. Su trazabilidad enlaza el Documento de Visión ([FD02-Informe-Vision.md](FD02-Informe-Vision.md)) con la Arquitectura ([FD04-Informe-SAD.md](FD04-Informe-SAD.md)), el esquema de datos ([docs/data-dictionary.md](docs/data-dictionary.md)) y las pruebas automatizadas.

---

## 2. Actores del Sistema

| Actor | Descripción | Permisos |
| :--- | :--- | :--- |
| **Usuario / DBA** | Propietario autenticado de instancias MongoDB y Redis. | CRUD de sus propias instancias, umbrales, historial, alertas, exportaciones, Telegram, GitHub y extensión VS Code. |
| **Administrador de Plataforma** | Cuenta con `users.is_admin = TRUE`. | Todos los permisos de DBA + consulta del panel de actividad global (`/api/v1/admin/*`). |
| **Worker de Monitoreo** | Proceso autónomo en segundo plano (`app.workers.monitoring`). | Reserva tareas vencidas (`SKIP LOCKED`), recolecta telemetría read-only, evalúa salud y despacha alertas. |
| **Sistemas Externos** | MongoDB, Redis, Google OAuth 2.0, Telegram Bot API, GitHub Issues API, VS Code / Copilot. | Intercambio de telemetría, autenticación federada o notificaciones bajo contratos REST/TCP. |

---

## 3. Requerimientos Funcionales (RF)

| ID | Requerimiento Funcional | Criterio de Aceptación Verificable |
| :---: | :--- | :--- |
| **RF-01** | **Registro y autenticación local segura:** Permitir registro (`POST /api/v1/auth/register`) e inicio de sesión (`POST /api/v1/auth/login`) con correo y contraseña mínima de 12 caracteres. | Contraseñas almacenadas con Argon2id; emisión de JWT HS256; creación automática de perfiles de umbral predeterminados. |
| **RF-02** | **Autenticación federada con Google OAuth 2.0:** Permitir acceso vía `POST /api/v1/auth/google`. | Falla cerrado (`503`) si `GOOGLE_CLIENT_ID` no está configurado; valida `email_verified`, `iss` y coincidencia estricta de `aud`. |
| **RF-03** | **Prueba de conectividad previa y protección SSRF:** Validar conectividad real (`POST /api/v1/databases/test-connection`) antes de persistir la instancia. | Verifica `ping`, oculta credenciales ante fallos, bloquea siempre `unix://` y metadatos cloud (`169.254.169.254`), y controla redes privadas vía `ALLOW_PRIVATE_DB_HOSTS`. |
| **RF-04** | **Gestión CRUD de instancias monitoreadas:** Registrar, listar, consultar, pausar/activar, renombrar, ajustar intervalo (10–86 400 s) y eliminar instancias MongoDB o Redis. | Aislamiento estricto por `owner_id`; credenciales cifradas en reposo con Fernet y jamás expuestas en respuestas ni logs. |
| **RF-05** | **Recolección periódica y manual de 47 métricas:** Extraer 20 métricas de MongoDB (`ping`, `serverStatus`) y 27 de Redis (`PING`, `INFO`) cada 30 s por defecto o bajo demanda (`POST /collect`). | Operaciones 100 % de solo lectura; en Atlas M0 restringido devuelve solo `availability = 1.0` sin fabricar ceros falsos. |
| **RF-06** | **Motor determinista de Health Score (0–100):** Evaluar métricas normalizadas contra reglas configuradas generando puntaje y estado (`healthy`, `warning`, `critical`). | Penalización determinista (`-20` por regla warning, `-50` por critical, acotado `[0, 100]`) con diagnóstico por métrica (`threshold`, `heuristic`, `informational`). |
| **RF-07** | **Gestión de umbrales por instancia:** Consultar y modificar valores `warning_value` y `critical_value` por métrica (`PATCH /databases/{id}/thresholds/{code}`). | Valida dirección (`above`/`below`), límites finitos acordes a `Numeric(18, 6)` y clona perfil exclusivo al personalizar. |
| **RF-08** | **Alertamiento deduplicado e inspección forense sanitizada:** Generar, deduplicar, reconocer (`POST /alerts/{id}/acknowledge`) y resolver automáticamente alertas. | Índice único parcial impide alertas duplicadas activas; `SLOWLOG` filtra por recencia (`<= 90 s`), `currentOp` exige `>= 1 s` y redacta argumentos/filtros de clientes. |
| **RF-09** | **Historial temporal y exportación de reportes:** Consultar historial filtrado (`1h`, `6h`, `24h`, `7d`, `all`) y exportar en CSV (UTF-8 BOM) o JSON (`GET /export`). | Respuestas paginadas/limitadas con métricas y diagnósticos; descarga directa desde la interfaz web. |
| **RF-10** | **Integración bidireccional con Telegram Bot API:** Enviar alertas (`warning`, `critical`, `recovery`), probar envío (`/telegram-test`) y responder comandos `/status`, `/alerts`, `/ping`, `/help` y botones `status:` / `ack:`. | Exige `telegram_notifications_enabled = TRUE`, valida formato de `chat_id`, aísla cada bot listener por su token y controla bot compartido vía `ALLOW_SHARED_TELEGRAM_BOT`. |
| **RF-11** | **Integración con GitHub Issues API:** Crear tickets automáticos ante alertas críticas y soportar prueba manual (`/github-issue-test`). | Normaliza URLs/repos `owner/repo`, cifra PAT por instancia y restringe el `GITHUB_TOKEN` global solo a admins sobre el repo del sistema. |
| **RF-12** | **Extensión oficial de Visual Studio Code + Copilot + Agent Skill:** Mostrar salud en Status Bar y Activity Bar, graficar tendencia en Webview seguro y exponer `@dbhealth` (`/status`, `/alerts`, `/diagnose`) y 2 LM Tools de solo lectura. | Webview con escape HTML y CSP con `nonce`; serie histórica usando `collected_at`/`health_score`; `autoRefreshSeconds` configurable; skill en `.vscode/skills/dbhealth.md`. |
| **RF-13** | **Auditoría global y panel administrativo:** Registrar eventos de autenticación, visitas, CRUD y comandos en `audit_logs` con IP/canal/navegador/dispositivo/resultado y consultarlos en `/admin/activity`. | Endpoints `/api/v1/admin/*` protegidos por `get_current_admin` (`403` para usuarios regulares). La vista **Actividad previa** (`GET /api/v1/admin/legacy-activity`) reconstruye el uso anterior a la bitácora desde fechas de cuentas, instancias, muestras y alertas, sin exponer URI ni credenciales. |

---

## 4. Requisitos No Funcionales (RNF)

| ID | Categoría | Especificación Medible |
| :---: | :--- | :--- |
| **RNF-01** | **Seguridad en reposo y tránsito** | Contraseñas Argon2id, secretos Fernet (AES-128-CBC + HMAC-SHA256), JWT HS256, HTTPS/TLS con HSTS, CSP sin `'unsafe-inline'` en `script-src`, contenedores no-root `read_only: true` y `cap_drop: [ALL]`. |
| **RNF-02** | **Aislamiento multiusuario** | 100 % de las rutas de negocio filtran por `owner_id == current_user.id`; verificado por `test_tenant_isolation_integration.py`. |
| **RNF-03** | **No intrusión** | El sistema no ejecuta comandos de escritura ni modifica colecciones/claves en MongoDB o Redis. |
| **RNF-04** | **Concurrencia y escalabilidad del worker** | Reserva atómica con `SELECT ... FOR UPDATE OF monitoring_schedules SKIP LOCKED`, validación de `lease_owner` y commits previos a I/O externo. |
| **RNF-05** | **Integridad de datos (3FN)** | Esquema PostgreSQL de 13 tablas en 3FN gestionado por migraciones versionadas (Alembic + Liquibase). |
| **RNF-06** | **Recuperación ante desastres (DRP)** | Respaldos automáticos `pg_dump -Fc` con verificación SHA-256, retención de 7 días y RTO verificado **< 5 segundos**. |
| **RNF-07** | **Mantenibilidad y calidad de código** | Estándar de programación documentado ([docs/coding-standards.md](docs/coding-standards.md)), Ruff + ESLint + TypeScript estricto con 0 errores y **157 pruebas automatizadas** en CI. |
| **RNF-08** | **Usabilidad y respuesta** | SPA responsiva (desktop y móvil), auto-actualización consciente de visibilidad de pestaña y timeouts HTTP acotados (15 s frontend / 5 s conectores). |

*(Detalle ampliado en [docs/non-functional-requirements.md](docs/non-functional-requirements.md)).*
