# DB Health Monitor (v1.0)
### Plataforma de Observabilidad Proactiva y Diagnóstico de Salud para Bases de Datos NoSQL y en Memoria

[![CI Status](https://img.shields.io/badge/CI-GitHub_Actions_Passing-2ea44f?style=for-the-badge&logo=githubactions&logoColor=white)](#pipeline-de-cicd-y-automatización)
[![Release](https://img.shields.io/badge/Release-v1.0.0-0284c7?style=for-the-badge&logo=github&logoColor=white)](#módulos-del-sistema)
[![Database](https://img.shields.io/badge/PostgreSQL-18_(3FN)-336791?style=for-the-badge&logo=postgresql&logoColor=white)](#modelo-de-datos-relacional-en-3fn)
[![Backend](https://img.shields.io/badge/FastAPI-Python_3.13-009688?style=for-the-badge&logo=fastapi&logoColor=white)](#arquitectura-de-software)
[![Frontend](https://img.shields.io/badge/React_19-TypeScript-61dafb?style=for-the-badge&logo=react&logoColor=black)](#arquitectura-de-software)
[![Docker](https://img.shields.io/badge/Docker-Compose_Ready-2496ed?style=for-the-badge&logo=docker&logoColor=white)](#despliegue-reproducible)

---

## 🏛️ Información Institucional y Equipo de Proyecto

* **Institución:** Universidad Privada de Tacna (UPT)
* **Facultad:** Facultad de Ingeniería (FAING)
* **Escuela:** Escuela Profesional de Ingeniería de Sistemas (EPIS)
* **Asignatura:** SI-783 Base de Datos II (2026-II)
* **Docente:** Mag. Ing. Patrick Josué Cuadros Quiroga
* **Equipo de Desarrollo:** **Grupo 3**
  * **Esteban Ramos, Ana Cecilia** (`2023078688`)
  * **Alvarado Urbano, Saúl José** (`2023078332`)
* **Repositorio Oficial:** [`UPT-FAING-EPIS/si783-2026-ii-si783-2026-ii-proyecto-group-3`](https://github.com/UPT-FAING-EPIS/si783-2026-ii-si783-2026-ii-proyecto-group-3)
* **Despliegue en Producción (VPS Dedicado en la Nube):** [https://dbhealth.alvarado1.tech](https://dbhealth.alvarado1.tech)
* **Extensión Oficial de Visual Studio Code:** [DB Health Monitor en Visual Studio Marketplace](https://marketplace.visualstudio.com/items?itemName=Grupo3UPTFAING.db-health-monitor-nosql)
* **API Health Check en Vivo:** [https://dbhealth.alvarado1.tech/api/v1/health](https://dbhealth.alvarado1.tech/api/v1/health)
* **Portal de Documentación Técnica:** [GitHub Pages Documentation](https://upt-faing-epis.github.io/si783-2026-ii-si783-2026-ii-proyecto-group-3/)

---

## 💡 ¿Qué es DB Health Monitor?

**DB Health Monitor** es una plataforma centralizada y multiusuario de observabilidad para **MongoDB** y **Redis**. Permite a DBAs, ingenieros DevOps y líderes técnicos supervisar la salud integral de sus bases de datos en tiempo real mediante un enfoque no invasivo:

1. **Arquitectura 100% Agentless (Sin Agentes):** No requiere instalar software residente en los servidores clientes. Extrae telemetría mediante conexiones remotas estándar y comandos nativos ligeros de solo lectura (`serverStatus`, `INFO`).
2. **Score de Salud Determinista (0 a 100):** Consolida 47 métricas técnicas en un indicador de salud comprensible en 3 segundos (`Saludable: 80-100`, `Advertencia: 50-79`, `Crítico: 0-49`), con explicaciones legibles de causas de penalización.
3. **Alertamiento Proactivo vía Telegram Bot:** Envía notificaciones instantáneas push a los dispositivos móviles de guardia ante caídas de conexión o violación de umbrales, con control inteligente de duplicados.
4. **Seguridad Zero-Trust:** Cifrado simétrico en reposo con **AES-128 Fernet** para cadenas de conexión, hasheo de contraseñas de usuarios con **Argon2id** y autenticación stateless con **JWT**.
5. **Dashboard de Utilización del Producto y Auditoría Global:** Panel en vivo (`/admin/activity` — *Actividad global*) con resumen de adopción y uso por período (usuarios distintos autenticados, intentos fallidos, ranking de pantallas más visitadas), métricas por cuenta, bitácora multicanal (`Web`, `VS Code`, `Telegram`, `API`) con IP/navegador/dispositivo y vista de **Actividad previa** reconstruida.

---

## 📌 Problemática Detallada con Fuentes y Objetivos Medibles

### Planteamiento del Problema Sustentado
Según el ranking de **DB-Engines (2026)** y la **Stack Overflow Developer Survey**, **MongoDB** y **Redis** figuran entre los 6 motores de bases de datos más utilizados en producción. Sin embargo, los equipos de desarrollo, startups y entornos académicos enfrentan tres brechas críticas documentadas:

1. **Degradación silenciosa y detección reactiva (*MTTD elevado*):** La documentación técnica oficial de **MongoDB (`serverStatus`, WiredTiger cache y saturación de conexiones)** y de **Redis (`INFO`, `maxmemory`, `evicted_keys`, `mem_fragmentation_ratio` y `SLOWLOG`)** advierte que el agotamiento de memoria, la fragmentación o los comandos bloqueantes degradan progresivamente la latencia antes de la caída total.
2. **Barrera económica e intrusión de agentes:** Suites SaaS comerciales como **Datadog Database Monitoring** o **New Relic** superan los **US\$ 150–300+/mes** y exigen agentes residentes con privilegios en el host, inviables en capas gestionadas (*MongoDB Atlas M0*, *Redis Cloud*) o presupuestos acotados.
3. **Alertamiento desconectado del flujo diario:** Como establece la ingeniería **Google SRE (Beyer et al., 2016)**, un panel pasivo que nadie observa permanentemente no reduce el tiempo de respuesta; el diagnóstico debe integrarse directamente en mensajería móvil, gestión de tickets y el IDE del desarrollador.

### Objetivos de Investigación y Solución Medibles

| Código | Tipo | Objetivo | Meta e Indicador Verificado |
| :---: | :---: | :--- | :--- |
| **OE-01** | Investigación | Modelar un índice determinista de salud NoSQL sobre telemetría nativa de solo lectura. | **47 métricas normalizadas** (20 MongoDB + 27 Redis) evaluadas en un **Health Score `0–100`** explicable. |
| **OE-02** | Base de Datos | Diseñar persistencia relacional en **PostgreSQL 18 en 3FN** con control de cambios y DRP. | **13 tablas en 3FN** (9 migraciones Alembic + 8 changelogs Liquibase), `FOR UPDATE SKIP LOCKED` y **RTO < 5 s** verificado con SHA-256. |
| **OE-03** | Seguridad | Garantizar aislamiento multiusuario *Zero-Trust* sin modificar datos del cliente. | **100 %** credenciales Fernet, Argon2id, OAuth `aud`, defensa Anti-SSRF (`network_safety.py`) y **0 escrituras** en BD monitoreadas. |
| **OE-04** | Integración | Integrar observabilidad activa en herramientas externas y en Visual Studio Code. | **4 integraciones en producción** (Telegram Bot bidireccional, GitHub Issues, Google OAuth 2.0, Extensión VS Code Marketplace + `@dbhealth` + Agent Skill). |
| **OE-05** | Calidad y Uso | Automatizar infraestructura, CI/CD, documentación y medición de adopción del producto. | **164 pruebas automatizadas** en verde, 8 workflows GitHub Actions, despliegue vivo en `https://dbhealth.alvarado1.tech` y **Dashboard de utilización del producto**. |

*(Sustento completo, análisis financiero VAN/TIR/B-C y referencias bibliográficas en **[FD01-Informe-Factibilidad.md](FD01-Informe-Factibilidad.md)**).*

---

## 🔌 Ecosistema de Integraciones y Reto de Conectividad

La plataforma cuenta con un ecosistema completo de **4 integraciones activas en producción**:

| Herramienta | Tipo de Integración | Funcionalidad y Propósito |
|:---|:---|:---|
| **Visual Studio Code** | **Extensión Oficial (Marketplace)** | Monitoreo en tiempo real de MongoDB y Redis directamente en el Activity Bar y Status Bar del IDE (`Grupo3UPTFAING.db-health-monitor-nosql`). |
| **Google Cloud Platform** | **Google OAuth 2.0 (Federado)** | Inicio de sesión seguro con Google en producción bajo `https://dbhealth.alvarado1.tech`. |
| **GitHub** | **GitHub Issues API** | Generación autónoma de incidentes y tickets de soporte cuando una base de datos entra en estado crítico (`critical`). |
| **Telegram** | **Telegram Bot API** | Despacho instantáneo de alertas push a canales y chats de DBAs con métricas de penalización de salud. |

---

## 🏗️ Arquitectura de Software y Diagramas de Ingeniería

El sistema está estructurado como un **Monolito Modular** de alto rendimiento, aplicando los principios de la Arquitectura Hexagonal (Puertos y Adaptadores) y el Patrón Repositorio.

<!-- AUTO-GENERATED-DOCS:START -->
> *Sección sincronizada automáticamente desde el código fuente (`backend/scripts/generate_technical_docs.py`) — **13 tablas 3FN** y **98 clases** verificadas.*

### 1. Diagrama de Componentes (C4 Nivel 2)

```mermaid
graph TD
    User["👤 Usuario / DBA"] -->|HTTPS| Nginx["🌐 Nginx Web Proxy (:8080)"]
    VSCode["💻 Extensión VS Code v1.3.0 + @dbhealth"] -->|Bearer JWT| Nginx
    Nginx -->|Sirve SPA estática| ReactApp["⚛️ React 19 + TypeScript SPA"]
    Nginx -->|Redirige /api/v1| FastAPI["⚡ Backend API (FastAPI / Python 3.13)"]

    FastAPI -->|SQLAlchemy 2.0| PostgreSQL[("🐘 PostgreSQL (13 Tablas 3FN)")]

    subgraph "Worker de Monitoreo Autónomo"
        Worker["🔄 MonitoringWorker (Python 3.13)"]
        Worker -->|FOR UPDATE SKIP LOCKED| PostgreSQL
        Worker -->|Alertas y ChatOps| TelegramBot["📱 Telegram Bot API"]
        Worker -->|Incidentes críticos| GitHubAPI["🐙 GitHub Issues API"]
    end

    subgraph "Infraestructura Monitoreada (Agentless Read-Only)"
        Worker -->|ping / serverStatus / currentOp| MongoDB[("🍃 MongoDB")]
        Worker -->|PING / INFO / SLOWLOG| Redis[("⚡ Redis")]
    end
```

### 2. Diagrama de Despliegue (Deployment Diagram)

```mermaid
graph TB
    Browser["💻 Navegador / VS Code / Telegram"] -->|HTTPS :443| Edge["🌐 Nginx Unprivileged (:8080)
CSP + HSTS + SPA"]
    subgraph "Docker Compose Stack (VPS / AWS EC2 Terraform)"
        Edge -->|/api/v1| API["⚡ FastAPI Uvicorn (:8000)"]
        Worker["🔄 MonitoringWorker + MultiBotTelegramManager"]
        Migrate["🗄️ Alembic Migrate (one-shot)"]
        PG[("🐘 PostgreSQL
Volumen persistente")]
        Migrate --> PG
        API --> PG
        Worker --> PG
    end
    Worker -->|TCP :27017| RemoteMongo[("🍃 MongoDB Remoto")]
    Worker -->|TCP :6379| RemoteRedis[("⚡ Redis Remoto")]
    Worker -->|HTTPS :443| ExtAPIs["📱 Telegram / 🐙 GitHub / 🔐 Google OAuth"]
```

### 3. Diagrama de Clases (Core de Dominio, Conectores y Servicios)

```mermaid
classDiagram
    class DatabaseConnector {
        <<abstract>>
        +test_connection(connection_uri: str) None
        +collect_metrics(connection_uri: str) dict
        +inspect_incident(connection_uri: str) ForensicIncident
    }
    class MongoDBConnector {
        +engine: DatabaseEngine
        +test_connection(connection_uri: str) None
        +collect_metrics(connection_uri: str) dict
        +inspect_incident(connection_uri: str) ForensicIncident
    }
    class RedisConnector {
        +engine: DatabaseEngine
        +test_connection(connection_uri: str) None
        +collect_metrics(connection_uri: str) dict
        +inspect_incident(connection_uri: str) ForensicIncident
    }
    class MonitoringService {
        +collect_once(monitored_database: MonitoredDatabase) MonitoringRunResult
    }
    class AuthenticationService {
        +register(command: RegisterUserCommand) User
        +authenticate(email: str, password: str) User
        +authenticate_or_register_google(email: str) User
    }
    class AuditLogService {
        +list_global(...) dict
        +usage_summary(...) dict
    }
    class TelegramNotificationService {
        +resolve_bot_token(database: MonitoredDatabase) str
        +send_message(...) TelegramDeliveryResult
        +notify_alert_event(...) TelegramDeliveryResult
    }
    class GitHubIssueService {
        +create_critical_alert_issue(...) GitHubIssueResult
    }
    DatabaseConnector <|.. MongoDBConnector
    DatabaseConnector <|.. RedisConnector
    MonitoringService --> DatabaseConnector : usa vía ConnectorRegistry
    MonitoringService --> TelegramNotificationService : notifica
    MonitoringService --> GitHubIssueService : crea incidentes
```

### 4. Diagrama Entidad-Relación (DER — 13 Tablas 3FN)

```mermaid
erDiagram
    users ||--o{ monitored_databases : "posee (1:N)"
    users ||--o{ audit_logs : "registra (1:N)"
    users ||--o{ threshold_profiles : "define (1:N)"
    database_engines ||--o{ monitored_databases : "tipifica (1:N)"
    database_engines ||--o{ metric_definitions : "cataloga (1:N)"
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
```

### 5. Resumen del Diccionario de Datos (13 Tablas en PostgreSQL 3FN)

| Tabla SQL | Modelo ORM | Estructura |
| :--- | :--- | :---: |
| `users` | `User` | 8 atributos |
| `audit_logs` | `AuditLog` | 13 atributos |
| `database_engines` | `DatabaseEngine` | 6 atributos |
| `monitored_databases` | `MonitoredDatabase` | 21 atributos |
| `monitoring_schedules` | `MonitoringSchedule` | 10 atributos |
| `metric_definitions` | `MetricDefinition` | 11 atributos |
| `threshold_profiles` | `ThresholdProfile` | 9 atributos |
| `threshold_rules` | `ThresholdRule` | 8 atributos |
| `database_threshold_profiles` | `DatabaseThresholdProfile` | 4 atributos |
| `metric_samples` | `MetricSample` | 9 atributos |
| `metric_values` | `MetricValue` | 6 atributos |
| `health_assessments` | `HealthAssessment` | 6 atributos |
| `alerts` | `Alert` | 12 atributos |

📖 **[Diccionario de Datos Completo (columna por columna)](docs/data-dictionary.md)**  
📖 **[Estándar de Programación](docs/coding-standards.md)**  
📖 **[Especificación Técnica Auto-Generada de Clases, Métodos y Propiedades](docs/technical-specification.md)**
<!-- AUTO-GENERATED-DOCS:END -->

---

## 📦 Módulos del Sistema y Entregables de la Rúbrica

| Módulo / Directorio | Descripción y Propósito | Estado / Rúbrica |
| :--- | :--- | :---: |
| [`backend/`](backend/) | API REST en FastAPI, worker de fondo, auditoría administrativa y modelos de dominio. | ✅ Verificado (126 tests) |
| [`frontend/`](frontend/) | Interfaz gráfica SPA en React 19, TypeScript 5.9, Vitest y gráficos SVG. | ✅ Verificado (33 tests) |
| [`terraform/`](terraform/) | Infraestructura como Código (IaC) en AWS, pruebas `terraform test` y [Reporte de Costos](terraform/COSTOS_ESTIMACION.md). | ✅ Tests + Costos en CI |
| [`liquibase/`](liquibase/) | Control de versiones de la BD con 8 changelogs XML y [Reporte de Ejecuciones](liquibase/report/REPORTE_MIGRACIONES_LIQUIBASE.md). | ✅ Reporte CSV en CI |
| [`backups/`](backups/) | Scripts automatizados de backup (`pg_dump -Fc`), verificación SHA-256 y [Reporte DRP](backups/report/REPORTE_BACKUPS_Y_RECUPERACION.md). | ✅ Ensayo DRP en CI |
| [`.github/workflows/`](.github/workflows/) | 8 workflows: `ci.yml`, `terraform.yml`, `liquibase.yml`, `backup.yml`, `release.yml`, `deploy.yml`, `docs-automation.yml` y `pages.yml`. | ✅ 100 % Automatizado |
| [`docs/`](docs/) | Documentación técnica (`98 clases / 131 métodos`), [Diccionario de Datos](docs/data-dictionary.md) y [Estándar de Programación](docs/coding-standards.md). | ✅ GitHub Pages |
| [`vscode-extension/`](vscode-extension/) | Extensión oficial de VS Code `v1.3.0` (`@dbhealth` Copilot + Webview) y [Agent Skill](.vscode/skills/dbhealth.md). | ✅ Verificado (5 tests) |

---

## 🎯 Reto de Integraciones Externas (3 Herramientas + VS Code)

Para dar cumplimiento estricto y sobresaliente al **Reto de Integraciones** de la asignatura, el sistema implementa la tríada de integración continua:

1. **📱 Herramienta 1 — Telegram Bot API (Alertamiento Móvil Bidireccional):**
   * Despacho proactivo de alertas con severidad (`CRITICAL`, `WARNING`, `RECOVERY`) y deduplicación inteligente.
   * Botones interactivos en línea (*Inline Keyboards*) para **Reconocer Incidentes** desde el celular y enlace directo a la web.
   * Asistente conversacional con comandos en vivo: `/status`, `/alerts`, `/ping` y `/help`.
2. **🐙 Herramienta 2 — GitHub Issues API (Gestión Automática de Incidentes):**
   * Creación desatendida de tickets/issues en el repositorio GitHub oficial cuando una base de datos cae a estado crítico.
   * Carga de telemetría, causa raíz, Score 0/100 y etiquetado automático (`critical-alert`, `bug`).
3. **💻 Herramienta 3 & Reto VS Code — Extensión de Visual Studio Code & Agent Skill:**
   * **Extensión nativa (`vscode-extension/`):** Indicador de salud en la barra de estado (`Status Bar`), explorador lateral en el `Activity Bar` con árbol de métricas (latencia, memoria, conexiones) y paleta de comandos.
   * **Agent Skill (`.vscode/skills/dbhealth.md`):** Definición de contexto para agentes de IA (Copilot / Cursor / Antigravity) para diagnosticar bases de datos en lenguaje natural.

---

## 📊 Dashboard de Utilización del Producto

La plataforma incorpora un **Dashboard de Utilización del Producto** integrado en producción (`/admin/activity` — menú **Actividad global**, implementado en [`AdminActivityPage.tsx`](frontend/src/pages/AdminActivityPage.tsx) y [`AuditLogService`](backend/app/services/audit.py)) con cuatro vistas analíticas en tiempo real:

1. **Resumen de Uso (`GET /api/v1/admin/usage-summary`):** Métricas agregadas por ventana temporal (`24h`, `7d`, `30d`, `all`) con conteo de **usuarios únicos que iniciaron sesión**, **intentos fallidos de acceso**, **total de visitas** y ranking ordenado de **pantallas más visitadas** (`Dashboard`, `Bases de datos`, `Detalle de instancia`, `Configuración`, `Alertas`, `Documentación`, `Actividad global`).
2. **Adopción por Cuenta (`GET /api/v1/admin/accounts`):** Tabla de usuarios registrados con cantidad de bases monitoreadas, total de acciones auditadas, fecha del último acceso e inspección individual de actividad por usuario.
3. **Bitácora Multicanal en Tiempo Real (`GET /api/v1/admin/audit-logs`):** Eventos filtrables por acción, correo, resultado y canal de consumo (**`Web`**, **`VS Code`**, **`Telegram`**, **`API`**), registrando IP observada, navegador y tipo de dispositivo.
4. **Actividad Previa Reconstruida (`GET /api/v1/admin/legacy-activity`):** Reconstruye de forma transparente la adopción histórica previa a la activación de la bitácora (cuentas registradas, instancias agregadas, muestras recolectadas y alertas abiertas).

---

## 🚀 Despliegue Rápido y Ejecución

### 1. Despliegue Local con Docker Compose (Recomendado)
Requiere tener instalados Docker y Docker Compose:

```powershell
# 1. Generar variables de entorno seguras
.\deploy\generate-env.ps1

# 2. Levantar toda la plataforma en contenedores aislados
docker compose --env-file .env.deploy up --build -d

# 3. Comprobar estado de los servicios
docker compose --env-file .env.deploy ps
```
La aplicación queda disponible inmediatamente en: **`http://localhost:8080`**

Para detener los contenedores conservando los datos de PostgreSQL:
```powershell
docker compose --env-file .env.deploy down
```

---

### 2. Infraestructura en la Nube con Terraform (AWS)
```bash
cd terraform
cp terraform.tfvars.example terraform.tfvars
terraform init
terraform plan
terraform apply
```
*(Al finalizar, Terraform devuelve la URL e IP pública de la instancia aprovisionada).*

---

### 3. Migraciones de Base de Datos con Liquibase
Ejecución sin necesidad de instalar Java (utilizando el contenedor oficial de Liquibase):
```powershell
# Aplicar todos los changesets pendientes:
.\liquibase\run-liquibase.ps1 -Action update

# Ver historial de cambios aplicados:
.\liquibase\run-liquibase.ps1 -Action history
```

---

### 4. Respaldo y Restauración de Base de Datos (Backups & DRP)
```powershell
# Generar un respaldo inmediato con rotación automática de 7 días:
.\backups\scripts\backup.ps1

# Restaurar con validación criptográfica previa SHA-256:
.\backups\scripts\restore.ps1
```

---

## 🧪 Pruebas Automatizadas y Calidad de Código

El proyecto cuenta con suites de pruebas unitarias, de integración y extremo a extremo:

* **Pruebas de Backend (Pytest):**
  ```powershell
  cd backend
  pytest -m "not real_services" -v
  ```
* **Linter de Backend (Ruff):**
  ```powershell
  cd backend
  ruff check .
  ```
* **Pruebas y Linter de Frontend (Vitest + ESLint):**
  ```powershell
  cd frontend
  npm run lint
  npm run test
  npm run build
  ```
* **Pruebas E2E Aisladas (Navegador real con Docker):**
  ```powershell
  .\deploy\run-e2e.ps1
  ```

---

## 📄 Informes y Documentos Oficiales del Proyecto

En la raíz del repositorio se encuentran los informes oficiales de ingeniería de software de **DB Health Monitor**:

* 📑 **[FD01-Informe-Factibilidad.md](FD01-Informe-Factibilidad.md):** Informe de Factibilidad, Problema Detallado con Fuentes y Objetivos Medibles.
* 📑 **[FD02-Informe-Vision.md](FD02-Informe-Vision.md):** Documento de Visión y Alcance V1.0.
* 📑 **[FD03-Informe-SRS.md](FD03-Informe-SRS.md):** Especificación de Requerimientos de Software (SRS).
* 📑 **[FD04-Informe-SAD.md](FD04-Informe-SAD.md):** Informe de Arquitectura de Software (SAD).
* 📑 **[FD05-Informe-Final.md](FD05-Informe-Final.md):** Informe Final del Proyecto.
* 📖 **[docs/data-dictionary.md](docs/data-dictionary.md):** Diccionario de Datos Completo (13 tablas 3FN).
* 📖 **[docs/coding-standards.md](docs/coding-standards.md):** Estándar de Programación.
* 🎤 **[GUIA_EXPOSICION_PROYECTO.txt](GUIA_EXPOSICION_PROYECTO.txt):** Guion de exposición y preguntas técnicas.

---

## 🎥 Evidencias en Video (Semanas 2, 3 y 4)

* **Video de explicación / venta de la aplicación (máx. 10 min):** *(Agregar enlace al publicar)*
* **50 videos de clientes utilizando y explicando la aplicación:** *(Agregar enlace a la carpeta/playlist pública)*

## Publicación y operación

El workflow de backup migra una base temporal, crea un dump, comprueba su SHA-256 y restaura en otra base. El informe de cada ensayo queda en Actions. Los respaldos de datos operativos se gestionan con los scripts de [backup y restauración](backups/README.md).

Una etiqueta de versión existente en la historia de `main` puede publicarse desde Release. El despliegue comprueba el resultado de CI del mismo commit en main, verifica la identidad SSH del VPS y espera a que Compose y la API estén saludables. El repositorio encargado del VPS usa `ENABLE_RELEASE_DEPLOY=true`. En el entorno `production`, configura `VPS_HOST`, `VPS_USER`, `VPS_SSH_KEY` y `VPS_KNOWN_HOSTS` con la clave pública del servidor verificada por un canal de confianza. Para un puerto SSH personalizado usa el formato `[host]:puerto` en known_hosts. `VPS_PORT`, `VPS_APP_DIR` y `PUBLIC_HEALTH_URL` permiten personalizar la conexión. Con tres repositorios que comparten VPS, activa el despliegue automático en uno solo.

La publicación de Pages usa la rama `gh-pages` desde la raíz. El workflow genera el inventario del README, el diccionario y los diagramas desde el modelo SQLAlchemy y Compose. En un PR genera un artefacto de revisión. Al integrar en `main`, publica el portal y actualiza las secciones generadas si cambiaron. El token de Actions necesita permiso de escritura sobre las ramas correspondientes.

<!-- inventory:start -->
## Inventario reproducible

13 tablas de la plataforma y 5 servicios en Compose (api, frontend, migrate, postgres, worker).

- [Diccionario de Datos Completo (13 tablas 3FN)](docs/data-dictionary.md)
- [Especificación Técnica de Clases, Métodos y Propiedades](docs/technical-specification.md)
- [Estándar de Programación](docs/coding-standards.md)
- [Guion y Guía de Exposición del Proyecto](GUIA_EXPOSICION_PROYECTO.txt)

<details><summary>Ver los cuatro diagramas generados</summary>

## Despliegue y dependencias de Docker Compose

```mermaid
flowchart LR
  client["Navegador"] --> frontend
  subgraph host["Servidor con Docker Compose"]
    postgres["postgres"]
    migrate["migrate"]
    api["api"]
    worker["worker"]
    frontend["frontend"]
  end
  migrate --> postgres
  api --> migrate
  worker --> migrate
  frontend --> api
```

## Relaciones del modelo persistente

```mermaid
erDiagram
  alerts {
    UUID id
    UUID monitored_database_id
    UUID sample_id
    UUID threshold_rule_id
    VARCHAR deduplication_key
    VARCHAR severity
    VARCHAR status
    TEXT message
    TIMESTAMP resolved_at
    TIMESTAMP created_at
    TIMESTAMP updated_at
  }
  monitored_databases ||--o{ alerts : "monitored_database_id"
  metric_samples |o--o{ alerts : "sample_id"
  threshold_rules |o--o{ alerts : "threshold_rule_id"
  audit_logs {
    UUID id
    UUID actor_user_id
    VARCHAR action
    VARCHAR resource_type
    VARCHAR resource_id
    JSON details
    TIMESTAMP created_at
    VARCHAR client_ip
    VARCHAR channel
    VARCHAR browser
    VARCHAR device
    VARCHAR result
  }
  users |o--o{ audit_logs : "actor_user_id"
  database_engines {
    VARCHAR id
    VARCHAR display_name
    BOOLEAN is_enabled
  }
  database_threshold_profiles {
    UUID monitored_database_id
    UUID threshold_profile_id
    TIMESTAMP created_at
    TIMESTAMP updated_at
  }
  monitored_databases ||--o| database_threshold_profiles : "monitored_database_id"
  threshold_profiles ||--o{ database_threshold_profiles : "threshold_profile_id"
  health_assessments {
    UUID id
    UUID sample_id
    INTEGER score
    VARCHAR status
    TIMESTAMP evaluated_at
  }
  metric_samples ||--o| health_assessments : "sample_id"
  metric_definitions {
    UUID id
    VARCHAR engine_id
    VARCHAR code
    VARCHAR display_name
    VARCHAR unit
    VARCHAR alert_direction
    TEXT description
    BOOLEAN is_enabled
    TIMESTAMP created_at
    TIMESTAMP updated_at
  }
  database_engines ||--o{ metric_definitions : "engine_id"
  metric_samples {
    UUID id
    UUID monitored_database_id
    TIMESTAMP collected_at
    BOOLEAN collection_succeeded
    TEXT error_message
  }
  monitored_databases ||--o{ metric_samples : "monitored_database_id"
  metric_values {
    UUID id
    UUID sample_id
    UUID metric_definition_id
    NUMERIC numeric_value
  }
  metric_definitions ||--o{ metric_values : "metric_definition_id"
  metric_samples ||--o{ metric_values : "sample_id"
  monitored_databases {
    UUID id
    UUID owner_id
    VARCHAR engine_id
    VARCHAR name
    TEXT connection_uri_encrypted
    BOOLEAN is_enabled
    BOOLEAN telegram_notifications_enabled
    VARCHAR telegram_chat_id
    TEXT telegram_bot_token_encrypted
    BOOLEAN notify_on_warning
    BOOLEAN notify_on_critical
    BOOLEAN notify_on_recovery
    BOOLEAN github_issues_enabled
    VARCHAR github_repository
    TEXT github_token_encrypted
    TIMESTAMP created_at
    TIMESTAMP updated_at
  }
  database_engines ||--o{ monitored_databases : "engine_id"
  users ||--o{ monitored_databases : "owner_id"
  monitoring_schedules {
    UUID id
    UUID monitored_database_id
    INTEGER interval_seconds
    BOOLEAN is_enabled
    TIMESTAMP next_run_at
    TIMESTAMP last_run_at
    VARCHAR lease_owner
    TIMESTAMP lease_expires_at
    TEXT last_error
    TIMESTAMP created_at
    TIMESTAMP updated_at
  }
  monitored_databases ||--o| monitoring_schedules : "monitored_database_id"
  threshold_profiles {
    UUID id
    UUID owner_id
    VARCHAR engine_id
    VARCHAR name
    BOOLEAN is_default
    TIMESTAMP created_at
    TIMESTAMP updated_at
  }
  database_engines ||--o{ threshold_profiles : "engine_id"
  users ||--o{ threshold_profiles : "owner_id"
  threshold_rules {
    UUID id
    UUID profile_id
    UUID metric_definition_id
    NUMERIC warning_value
    NUMERIC critical_value
    TIMESTAMP created_at
    TIMESTAMP updated_at
  }
  metric_definitions ||--o{ threshold_rules : "metric_definition_id"
  threshold_profiles ||--o{ threshold_rules : "profile_id"
  users {
    UUID id
    VARCHAR email
    VARCHAR password_hash
    BOOLEAN is_active
    BOOLEAN is_admin
    TIMESTAMP created_at
    TIMESTAMP updated_at
  }
```

## Clases de servicios y sus dependencias

```mermaid
classDiagram
  class AlertSignal
  class AlertLifecycleRepository
  AlertLifecycleRepository : +open_or_update()
  AlertLifecycleRepository : +resolve_absent()
  class AlertLifecycleService
  AlertLifecycleService : +synchronize()
  class AlertManagementService
  AlertManagementService ..> AlertRepository
  AlertManagementService : +list_for_owner()
  AlertManagementService : +acknowledge()
  class AuditLogService
  AuditLogService : +accounts()
  AuditLogService : +usage_summary()
  AuditLogService : +list_global()
  class AuthenticationService
  AuthenticationService ..> UserRepository
  AuthenticationService : +register()
  AuthenticationService : +authenticate()
  AuthenticationService : +authenticate_or_register_google()
  class DatabaseRegistryService
  DatabaseRegistryService ..> MonitoredDatabaseRepository
  DatabaseRegistryService : +register()
  DatabaseRegistryService : +update()
  DatabaseRegistryService : +delete()
  class GitHubIssueResult
  class GitHubIssueService
  GitHubIssueService : +repository()
  GitHubIssueService : +create_critical_alert_issue()
  class HealthRule
  class MonitoringHistoryEntry
  class MonitoringHistoryService
  MonitoringHistoryService ..> MonitoredDatabaseRepository
  MonitoringHistoryService ..> MonitoringHistoryRepository
  MonitoringHistoryService ..> ThresholdProfileRepository
  MonitoringHistoryService : +list_for_owner()
  class LegacyActivityService
  LegacyActivityService : +audit_start()
  LegacyActivityService : +events()
  LegacyActivityService : +accounts()
  class MetricDiagnostic
  class MonitoringRunResult
  class MonitoringService
  MonitoringService ..> MetricCatalogRepository
  MonitoringService ..> ThresholdProfileRepository
  MonitoringService ..> AlertRepository
  MonitoringService ..> AlertLifecycleService
  MonitoringService ..> TelegramNotificationService
  MonitoringService : +collect_once()
  class TelegramDeliveryResult
  class TelegramNotificationService
  TelegramNotificationService ..> CredentialsCipher
  TelegramNotificationService : +resolve_bot_token()
  TelegramNotificationService : +send_message()
  TelegramNotificationService : +send_test_notification()
  TelegramNotificationService : +notify_alert_event()
  class ReportExportService
  ReportExportService : +export_csv()
  ReportExportService : +export_json()
  class TelegramBotListener
  TelegramBotListener : +start_background()
  TelegramBotListener : +stop()
  TelegramBotListener : +poll_updates()
  class MultiBotTelegramManager
  MultiBotTelegramManager : +sync_once()
  MultiBotTelegramManager : +start_background()
  MultiBotTelegramManager : +stop()
  class ThresholdManagementService
  ThresholdManagementService ..> MonitoredDatabaseRepository
  ThresholdManagementService ..> ThresholdProfileRepository
  ThresholdManagementService : +get_for_owner()
  ThresholdManagementService : +update_rule()
```

## Componentes del backend

```mermaid
flowchart LR
  api --> core
  api --> domain
  api --> infrastructure
  api --> services
  core --> domain
  infrastructure --> core
  infrastructure --> domain
  main --> api
  main --> core
  main --> domain
  services --> core
  services --> domain
  services --> infrastructure
  workers --> core
  workers --> infrastructure
  workers --> services
```

</details>
<!-- inventory:end -->
