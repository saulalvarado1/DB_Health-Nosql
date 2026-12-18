# Estándar de Programación y Guía de Estilo de Código
## DB Health Monitor (v1.0)
**Institución:** Universidad Privada de Tacna (UPT) — Facultad de Ingeniería (EPIS)  
**Curso:** SI-783 Base de Datos II (2026-II)  
**Docente:** Mag. Ing. Patrick Josué Cuadros Quiroga  
**Grupo:** Grupo 3 — Alvarado Urbano, Saúl José (`2023078332`) & Esteban Ramos, Ana Cecilia (`2023078688`)  
**Versión:** 1.0 — Diciembre 2026  

---

## 1. Propósito y Alcance

Este documento establece las directrices, convenciones de nomenclatura, reglas de seguridad y estándares de codificación obligatorios para el desarrollo, mantenimiento y evolución de **DB Health Monitor**. Aplica a todos los componentes del repositorio:

- **Backend y Worker asíncrono:** Python 3.11–3.13, FastAPI, SQLAlchemy 2.0, Pydantic v2 (`backend/`).
- **Frontend SPA:** React 19, TypeScript 5.9, Vite 8, ESLint 10 (`frontend/`).
- **Extensión de IDE y Agente:** Extensión oficial de Visual Studio Code (`vscode-extension/`) y Skill operativa (`.vscode/skills/dbhealth.md`).
- **Persistencia Relacional y Migraciones:** PostgreSQL 18 en 3FN, Alembic (`backend/migrations/`) y Liquibase (`liquibase/`).
- **Infraestructura, Contenedores y Automatización:** Terraform (`terraform/`), Docker Compose (`compose.yaml`), estrategias de respaldo (`backups/`) y pipelines de GitHub Actions (`.github/workflows/`).

---

## 2. Principios de Arquitectura y Seguridad por Diseño

1. **Monolito Modular en Capas Desacopladas:**
   - **Rutas (`app/api/routes/`):** Entrada HTTP, autenticación JWT, validación de esquemas Pydantic y traducción de excepciones de dominio a respuestas HTTP.
   - **Servicios (`app/services/`):** Reglas de negocio, motor determinista de puntaje de salud (0–100), ciclo de vida de alertas, auditoría y despacho a integraciones (Telegram y GitHub Issues).
   - **Repositorios (`app/infrastructure/repositories/`):** Consultas y persistencia transaccional en PostgreSQL sin filtrar detalles HTTP ni de conectores externos.
   - **Conectores (`app/infrastructure/connectors/`):** Adaptadores aislados de solo lectura para **MongoDB** y **Redis** que normalizan métricas crudas al catálogo estándar; el motor de salud nunca depende de comandos propietarios de cada base.
2. **Aislamiento Multi-Inquilino Estricto (*Multi-Tenancy* por Propiedad):**
   - Toda consulta, edición, recolección, umbral, alerta o comando interactivo de bot debe verificar propiedad (`owner_id == current_user.id`). El acceso cruzado entre usuarios está prohibido.
3. **Cero Secretos en Claro (*Zero-Trust Security*):**
   - Contraseñas de usuarios hasheadas exclusivamente con **Argon2id** (`pwdlib[argon2]`).
   - URIs de bases monitoreadas, Bot Tokens personalizados de Telegram y Personal Access Tokens (PAT) de GitHub cifrados en reposo con **Fernet (AES-128-CBC + HMAC-SHA256)** mediante `CredentialsCipher`.
   - Redacción obligatoria de credenciales y valores sensibles en mensajes de error, diagnósticos forenses (`slowlog` / `currentOp`), logs y respuestas JSON de la API.
4. **Mínimo Privilegio y Protección Anti-SSRF:**
   - Los conectores operan únicamente con comandos de lectura/diagnóstico (`serverStatus`, `ping`, `INFO`, `SLOWLOG GET`); **jamás modifican datos del cliente**.
   - Toda URI de conexión pasa por validación de red (`app/core/network_safety.py`), bloqueando esquemas locales inseguros (`unix://`) y rangos privados/loopback/link-local (`169.254.169.254`) en producción salvo autorización explícita (`ALLOW_PRIVATE_DB_HOSTS`).

---

## 3. Estándar de Programación para el Backend (Python / FastAPI)

### 3.1 Guía de Estilo, Formato y Análisis Estático
- **Guía Base:** Cumplimiento estricto de [PEP 8](https://peps.python.org/pep-0008/).
- **Linter Oficial:** [Ruff](https://docs.astral.sh/ruff/) configurado en `backend/pyproject.toml`:
  - Longitud máxima de línea: **100 caracteres** (`line-length = 100`).
  - Sangría: **4 espacios** (sin tabuladores) y codificación UTF-8.
  - Excepción documentada: `ignore = ["B008"]` únicamente para inyección declarativa `Depends(...)` en firmas de rutas FastAPI.
  - Prohibido el uso de `return`, `break` o `continue` dentro de bloques `finally` (regla `B012`), para no silenciar excepciones activas.

### 3.2 Convenciones de Nomenclatura en Python
- **Módulos y paquetes:** `snake_case` corto y descriptivo (`database_registry.py`, `network_safety.py`).
- **Clases y Excepciones:** `PascalCase` (`MonitoringService`, `TelegramNotificationService`, `ResourceNotFoundError`).
- **Funciones, métodos y variables:** `snake_case` (`collect_once`, `resolve_bot_token`).
- **Constantes globales:** `UPPER_SNAKE_CASE` (`TELEGRAM_API_BASE`, `DEFAULT_INTERVAL_SECONDS`).
- **Atributos internos de instancia:** prefijo con guion bajo simple (`self._session`, `self._cipher`).

### 3.3 Tipado Estático y Esquemas de Datos
- **Type Hints obligatorios** en todas las firmas de funciones y métodos usando sintaxis moderna (`str | None`, `list[UUID]`, `dict[str, float]`).
- Contratos de entrada/salida definidos con **Pydantic v2** (`BaseModel`, `ConfigDict`).
- Campos sensibles en peticiones encapsulados con `SecretStr` para impedir exposición accidental en trazas o logs.

### 3.4 Manejo de Errores de Dominio
- Las capas de dominio y servicios lanzan jerarquías tipadas de `DomainError` traducidas centralizadamente en la capa API:
  - `AuthenticationError` → `HTTP 401 Unauthorized`
  - `AuthorizationError` → `HTTP 403 Forbidden`
  - `ResourceNotFoundError` → `HTTP 404 Not Found`
  - `ResourceConflictError` → `HTTP 409 Conflict`
  - `ConfigurationError` → `HTTP 400 Bad Request`
  - `ConnectorUnavailableError` / `ServiceUnavailableError` → `HTTP 503 Service Unavailable`
- Prohibido exponer trazas SQL internas o cadenas de conexión en respuestas de error al cliente o callbacks de bots.

### 3.5 Persistencia ORM y Concurrencia del Worker
- Uso de **SQLAlchemy 2.0** con mapeo declarativo tipado (`Mapped[...]` y `mapped_column(...)`).
- Toda relación ORM respaldada por `ON DELETE CASCADE` o `ON DELETE SET NULL` en PostgreSQL debe declarar `passive_deletes=True` para delegar el borrado atómico al motor relacional sin cargar colecciones históricas en memoria.
- La reserva concurrente de recolecciones en `MonitoringWorker` utiliza bloqueo pesimista sin espera sobre la tabla objetivo (`with_for_update(skip_locked=True, of=MonitoringSchedule)`) combinado con verificación de propietario de arrendamiento (`lease_owner == worker_id`).
- Toda transacción de base de datos debe cerrarse (`session.commit()`) **antes** de realizar llamadas HTTP externas (Telegram API o GitHub REST API) para no retener conexiones del pool.

---

## 4. Estándar de Programación para el Frontend (React 19 / TypeScript / Vite)

### 4.1 Tipado Estricto y Linting
- TypeScript compilado en modo estricto (`"strict": true`, verificación previa al build con `tsc -b`).
- **Prohibido el uso de `any`:** Todos los payloads de red se tipan explícitamente en `frontend/src/api/contracts.ts`.
- Análisis estático obligatorio con **ESLint 10** (`eslint-plugin-react-hooks`, `eslint-plugin-react-refresh`, `typescript-eslint`) con **0 errores**.

### 4.2 Organización y Nomenclatura
- **Componentes y Páginas React:** `PascalCase.tsx` (`DatabasesPage.tsx`, `DatabaseDetailPage.tsx`), implementados como componentes funcionales puros con Hooks.
- **Hooks personalizados:** `camelCase` con prefijo `use` (`useAutoRefresh.ts`).
- **Clientes y utilidades:** `kebab-case.ts` o `camelCase.ts` según capa (`http-client.ts`, `token-store.ts`, `resources.ts`).
- **Desacoplamiento de red:** Los componentes nunca invocan `fetch` directamente; consumen los módulos tipados de `frontend/src/api/resources.ts` con timeout controlado (`AbortController` de 15 s) y manejo centralizado de expiración JWT (`401`).

### 4.3 Resiliencia Visual y Seguridad en Cliente
- Todo formulario o acción asíncrona gestiona estados de carga (`busy` / `disabled`) para evitar envíos duplicados, y presenta retroalimentación mediante `ErrorNotice` y `SuccessNotice`.
- Validación numérica defensiva (`Number.isFinite`) antes de renderizar métricas o gráficas SVG.
- Cabeceras de seguridad y `Content-Security-Policy` (CSP) aplicadas desde Nginx en contenedor de producción.

---

## 5. Estándar para Extensión VS Code y Agent Skill

- **Gestión de Credenciales:** Los tokens JWT en la extensión (`vscode-extension/extension.js`) se almacenan exclusivamente en `context.secrets` (`SecretStorage` cifrado del sistema operativo), nunca en `settings.json` en texto plano.
- **Seguridad en Webviews:** Todo panel HTML en VS Code aplica `Content-Security-Policy` estricta basada en `nonce` criptográfico por renderizado y escapa cualquier dato dinámico (`escapeHtml`) para prevenir XSS.
- **Pruebas Automatizadas:** La lógica de transporte, escape HTML, renderizado de gráficas y árbol de instancias cuenta con pruebas ejecutables mediante el runner nativo de Node.js (`node --test extension.test.js`).

---

## 6. Estándar de Base de Datos Relacional (PostgreSQL 18)

1. **Normalización:** Esquema relacional diseñado y verificado en **Tercera Forma Normal (3FN)** (ver [Diccionario de Datos](data-dictionary.md)).
2. **Convenciones de Nomenclatura SQL:**
   - **Tablas:** plural en `snake_case` (`monitored_databases`, `metric_samples`, `health_assessments`).
   - **Columnas:** singular en `snake_case` (`owner_id`, `interval_seconds`, `collected_at`); booleanos con prefijo semántico (`is_enabled`, `is_admin`, `notify_on_critical`).
   - **Claves primarias:** `id` de tipo `UUID` (o código natural inmutable en catálogos maestros como `database_engines.id`).
   - **Claves foráneas:** `<entidad_singular>_id` con regla `ON DELETE` explícita (`CASCADE`, `RESTRICT` o `SET NULL`).
   - **Restricciones e índices:** prefijos obligatorios `uq_` (unicidad), `ck_` (*check constraints*) e `ix_` (índices B-Tree o parciales).
   - **Marcas temporales:** siempre con zona horaria (`TIMESTAMPTZ` en UTC en almacenamiento; conversión a `America/Lima` únicamente en capa de presentación).
3. **Gobernanza de Esquema y Migraciones:**
   - Todo cambio estructural se versiona mediante migraciones reversibles (`upgrade()` / `downgrade()`) en **Alembic** (`backend/migrations/versions/`) y mantiene paridad auditada en changelogs SQL de **Liquibase** (`liquibase/changelogs/`).
   - Prohibido modificar tablas manualmente en entornos desplegados fuera del flujo de migraciones.

---

## 7. Estándar de Infraestructura, Contenedores y Control de Versiones

### 7.1 Endurecimiento de Contenedores e IaC
- **Docker (`compose.yaml` y `Dockerfile`):** Ejecución obligatoria con usuario sin privilegios (`uid 10001`), sistema de archivos raíz de solo lectura (`read_only: true`), `cap_drop: [ALL]` y `no-new-privileges: true`.
- **Terraform (`terraform/`):** Código formateado (`terraform fmt -check`), validado (`terraform validate`) y probado con `terraform test` (`main.tftest.hcl`), exigiendo metadatos EC2 `IMDSv2` (`http_tokens = "required"`), volúmenes EBS cifrados y reglas de Security Group de mínimo privilegio.

### 7.2 Control de Versiones (Git) y Conventional Commits
- Mensajes de commit estructurados bajo **Conventional Commits**:
  - `feat(<alcance>): ...` — Nueva funcionalidad.
  - `fix(<alcance>): ...` — Corrección de defecto o vulnerabilidad.
  - `test(<alcance>): ...` — Pruebas unitarias, de integración o E2E.
  - `docs(<alcance>): ...` — Documentación técnica, informes FD o diagramas.
  - `ci(<alcance>): ...` / `chore(<alcance>): ...` — Pipelines GitHub Actions, infraestructura o mantenimiento.
- **Higiene estricta (`.gitignore`):** Prohibido versionar `.env`, `.venv`, `node_modules/`, `__pycache__/`, `*.tfstate`, volcados `.dump`/`.sql` de clientes o llaves privadas SSH.

---

## 8. Verificación Automatizada de Calidad

Todo cambio debe superar localmente y en GitHub Actions (`ci.yml`) las siguientes validaciones antes de integrarse a `main`:

```bash
# 1. Backend: análisis estático (Ruff) y pruebas automatizadas (Pytest)
cd backend
ruff check .
pytest -m "not real_services"

# 2. Frontend: linter (ESLint), pruebas unitarias (Vitest) y compilación estricta (TypeScript + Vite)
cd ../frontend
npm run lint
npm test
npm run build

# 3. Extensión de VS Code: suite de pruebas unitarias
cd ../vscode-extension
npm test
```
