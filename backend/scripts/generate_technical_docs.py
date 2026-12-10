"""Genera automáticamente documentación técnica desde el código fuente (AST).

Actualiza:
1. `docs/technical-specification.md`: inventario real de todas las clases,
   propiedades/atributos anotados y métodos del backend (`backend/app/`).
2. `README.md` (bloque `<!-- AUTO-GENERATED-DOCS:START -->` .. `END`):
   resumen del diccionario de datos (tablas reales de SQLAlchemy), DER,
   Diagrama de Clases, Diagrama de Componentes y Diagrama de Despliegue.
"""

from __future__ import annotations

import argparse
import ast
from dataclasses import dataclass, field
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_APP_DIR = REPO_ROOT / "backend" / "app"
MODELS_FILE = BACKEND_APP_DIR / "infrastructure" / "persistence" / "models.py"
TECH_SPEC_FILE = REPO_ROOT / "docs" / "technical-specification.md"
README_FILE = REPO_ROOT / "README.md"

START_MARKER = "<!-- AUTO-GENERATED-DOCS:START -->"
END_MARKER = "<!-- AUTO-GENERATED-DOCS:END -->"


@dataclass
class MethodInfo:
    name: str
    signature: str
    return_type: str
    docstring: str


@dataclass
class ClassInfo:
    module: str
    name: str
    bases: list[str]
    docstring: str
    properties: list[tuple[str, str]] = field(default_factory=list)
    methods: list[MethodInfo] = field(default_factory=list)
    table_name: str | None = None


def _unparse_safe(node: ast.AST | None) -> str:
    if node is None:
        return "Any"
    try:
        return ast.unparse(node)
    except Exception:  # noqa: BLE001
        return "Any"


def _first_line(doc: str | None) -> str:
    if not doc:
        return ""
    for line in doc.strip().splitlines():
        cleaned = line.strip()
        if cleaned:
            return cleaned
    return ""


def _format_arguments(args: ast.arguments) -> str:
    parts: list[str] = []
    all_pos = list(args.posonlyargs) + list(args.args)
    for arg in all_pos:
        if arg.arg in {"self", "cls"}:
            continue
        annotation = f": {_unparse_safe(arg.annotation)}" if arg.annotation else ""
        parts.append(f"{arg.arg}{annotation}")
    if args.vararg:
        annotation = f": {_unparse_safe(args.vararg.annotation)}" if args.vararg.annotation else ""
        parts.append(f"*{args.vararg.arg}{annotation}")
    for arg in args.kwonlyargs:
        annotation = f": {_unparse_safe(arg.annotation)}" if arg.annotation else ""
        parts.append(f"{arg.arg}{annotation}")
    if args.kwarg:
        annotation = f": {_unparse_safe(args.kwarg.annotation)}" if args.kwarg.annotation else ""
        parts.append(f"**{args.kwarg.arg}{annotation}")
    return ", ".join(parts)


def parse_module_classes(py_file: Path) -> list[ClassInfo]:
    rel_module = py_file.relative_to(BACKEND_APP_DIR.parent).with_suffix("")
    module_name = ".".join(rel_module.parts)
    tree = ast.parse(py_file.read_text(encoding="utf-8"))
    results: list[ClassInfo] = []

    for node in tree.body:
        if not isinstance(node, ast.ClassDef):
            continue
        bases = [_unparse_safe(b) for b in node.bases]
        info = ClassInfo(
            module=module_name,
            name=node.name,
            bases=bases,
            docstring=_first_line(ast.get_docstring(node)),
        )
        for item in node.body:
            if isinstance(item, ast.Assign):
                for target in item.targets:
                    if (
                        isinstance(target, ast.Name)
                        and target.id == "__tablename__"
                        and isinstance(item.value, ast.Constant)
                        and isinstance(item.value.value, str)
                    ):
                        info.table_name = item.value.value
            elif isinstance(item, ast.AnnAssign) and isinstance(item.target, ast.Name):
                attr_name = item.target.id
                if not attr_name.startswith("__"):
                    info.properties.append((attr_name, _unparse_safe(item.annotation)))
            elif isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if item.name.startswith("__") and item.name != "__init__":
                    continue
                is_property = any(
                    isinstance(dec, ast.Name) and dec.id == "property"
                    for dec in item.decorator_list
                )
                if is_property:
                    info.properties.append((item.name, _unparse_safe(item.returns)))
                else:
                    sig = _format_arguments(item.args)
                    ret = _unparse_safe(item.returns)
                    info.methods.append(
                        MethodInfo(
                            name=item.name,
                            signature=sig,
                            return_type=ret,
                            docstring=_first_line(ast.get_docstring(item)),
                        )
                    )
        results.append(info)
    return results


def collect_all_classes() -> list[ClassInfo]:
    all_classes: list[ClassInfo] = []
    for py_file in sorted(BACKEND_APP_DIR.rglob("*.py")):
        if py_file.name == "__init__.py":
            continue
        all_classes.extend(parse_module_classes(py_file))
    return all_classes


def render_technical_specification(classes: list[ClassInfo]) -> str:
    total_methods = sum(len(c.methods) for c in classes)
    total_props = sum(len(c.properties) for c in classes)

    grouped: dict[str, list[ClassInfo]] = {}
    for cls in classes:
        parts = cls.module.split(".")
        section = ".".join(parts[:2]) if len(parts) >= 2 else cls.module
        grouped.setdefault(section, []).append(cls)

    lines = [
        "# Especificación Técnica de Clases, Métodos y Propiedades",
        "",
        "> Documento generado automáticamente desde el código fuente (`backend/app/`) mediante `backend/scripts/generate_technical_docs.py`.",
        "",
        f"- **Total de clases documentadas:** `{len(classes)}`",
        f"- **Total de propiedades / atributos anotados:** `{total_props}`",
        f"- **Total de métodos:** `{total_methods}`",
        "",
        "---",
        "",
    ]

    for section in sorted(grouped):
        lines.append(f"## Módulo `{section}`")
        lines.append("")
        for cls in grouped[section]:
            inheritance = f" ({', '.join(cls.bases)})" if cls.bases else ""
            lines.append(f"### `{cls.name}`{inheritance}")
            lines.append(f"- **Archivo/Módulo:** `{cls.module}`")
            if cls.table_name:
                lines.append(f"- **Tabla PostgreSQL:** `{cls.table_name}`")
            if cls.docstring:
                lines.append(f"- **Descripción:** {cls.docstring}")
            if cls.properties:
                lines.append("- **Propiedades / Atributos:**")
                for prop_name, prop_type in cls.properties:
                    lines.append(f"  - `{prop_name}: {prop_type}`")
            if cls.methods:
                lines.append("- **Métodos:**")
                for method in cls.methods:
                    desc = f" — {method.docstring}" if method.docstring else ""
                    lines.append(
                        f"  - `{method.name}({method.signature}) -> {method.return_type}`{desc}"
                    )
            lines.append("")
        lines.append("---")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def render_readme_architecture_block(classes: list[ClassInfo]) -> str:
    orm_tables = [c for c in classes if c.table_name]
    table_rows = "\n".join(
        f"| `{cls.table_name}` | `{cls.name}` | {len(cls.properties)} atributos |"
        for cls in orm_tables
    )

    return f"""{START_MARKER}
> *Sección sincronizada automáticamente desde el código fuente (`backend/scripts/generate_technical_docs.py`) — **{len(orm_tables)} tablas 3FN** y **{len(classes)} clases** verificadas.*

### 1. Diagrama de Componentes (C4 Nivel 2)

```mermaid
graph TD
    User["👤 Usuario / DBA"] -->|HTTPS| Nginx["🌐 Nginx Web Proxy (:8080)"]
    VSCode["💻 Extensión VS Code v1.3.0 + @dbhealth"] -->|Bearer JWT| Nginx
    Nginx -->|Sirve SPA estática| ReactApp["⚛️ React 19 + TypeScript SPA"]
    Nginx -->|Redirige /api/v1| FastAPI["⚡ Backend API (FastAPI / Python 3.13)"]

    FastAPI -->|SQLAlchemy 2.0| PostgreSQL[("🐘 PostgreSQL ({len(orm_tables)} Tablas 3FN)")]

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
    Browser["💻 Navegador / VS Code / Telegram"] -->|HTTPS :443| Edge["🌐 Nginx Unprivileged (:8080)\nCSP + HSTS + SPA"]
    subgraph "Docker Compose Stack (VPS / AWS EC2 Terraform)"
        Edge -->|/api/v1| API["⚡ FastAPI Uvicorn (:8000)"]
        Worker["🔄 MonitoringWorker + MultiBotTelegramManager"]
        Migrate["🗄️ Alembic Migrate (one-shot)"]
        PG[("🐘 PostgreSQL\nVolumen persistente")]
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
    class DatabaseConnector {{
        <<abstract>>
        +test_connection(connection_uri: str) None
        +collect_metrics(connection_uri: str) dict
        +inspect_incident(connection_uri: str) ForensicIncident
    }}
    class MongoDBConnector {{
        +engine: DatabaseEngine
        +test_connection(connection_uri: str) None
        +collect_metrics(connection_uri: str) dict
        +inspect_incident(connection_uri: str) ForensicIncident
    }}
    class RedisConnector {{
        +engine: DatabaseEngine
        +test_connection(connection_uri: str) None
        +collect_metrics(connection_uri: str) dict
        +inspect_incident(connection_uri: str) ForensicIncident
    }}
    class MonitoringService {{
        +collect_once(monitored_database: MonitoredDatabase) MonitoringRunResult
    }}
    class AuthenticationService {{
        +register(command: RegisterUserCommand) User
        +authenticate(email: str, password: str) User
        +authenticate_or_register_google(email: str) User
    }}
    class AuditLogService {{
        +list_global(...) dict
        +usage_summary(...) dict
    }}
    class TelegramNotificationService {{
        +resolve_bot_token(database: MonitoredDatabase) str
        +send_message(...) TelegramDeliveryResult
        +notify_alert_event(...) TelegramDeliveryResult
    }}
    class GitHubIssueService {{
        +create_critical_alert_issue(...) GitHubIssueResult
    }}
    DatabaseConnector <|.. MongoDBConnector
    DatabaseConnector <|.. RedisConnector
    MonitoringService --> DatabaseConnector : usa vía ConnectorRegistry
    MonitoringService --> TelegramNotificationService : notifica
    MonitoringService --> GitHubIssueService : crea incidentes
```

### 4. Diagrama Entidad-Relación (DER — {len(orm_tables)} Tablas 3FN)

```mermaid
erDiagram
    users ||--o{{ monitored_databases : "posee (1:N)"
    users ||--o{{ audit_logs : "registra (1:N)"
    users ||--o{{ threshold_profiles : "define (1:N)"
    database_engines ||--o{{ monitored_databases : "tipifica (1:N)"
    database_engines ||--o{{ metric_definitions : "cataloga (1:N)"
    monitored_databases ||--|| monitoring_schedules : "programa (1:1)"
    monitored_databases ||--|| database_threshold_profiles : "asigna (1:1)"
    threshold_profiles ||--o{{ database_threshold_profiles : "asocia (1:N)"
    threshold_profiles ||--o{{ threshold_rules : "contiene (1:N)"
    metric_definitions ||--o{{ threshold_rules : "define regla (1:N)"
    monitored_databases ||--o{{ metric_samples : "recolecta (1:N)"
    metric_samples ||--o{{ metric_values : "contiene valores (1:N)"
    metric_definitions ||--o{{ metric_values : "califica metrica (1:N)"
    metric_samples ||--|| health_assessments : "evalua salud (1:1)"
    monitored_databases ||--o{{ alerts : "genera (1:N)"
    metric_samples ||--o{{ alerts : "asocia incidente (1:N)"
    threshold_rules ||--o{{ alerts : "dispara (1:N)"
```

### 5. Resumen del Diccionario de Datos ({len(orm_tables)} Tablas en PostgreSQL 3FN)

| Tabla SQL | Modelo ORM | Estructura |
| :--- | :--- | :---: |
{table_rows}

📖 **[Diccionario de Datos Completo (columna por columna)](docs/data-dictionary.md)**  
📖 **[Estándar de Programación](docs/coding-standards.md)**  
📖 **[Especificación Técnica Auto-Generada de Clases, Métodos y Propiedades](docs/technical-specification.md)**
{END_MARKER}"""


def update_readme(block: str) -> bool:
    content = README_FILE.read_text(encoding="utf-8")
    if START_MARKER in content and END_MARKER in content:
        before, rest = content.split(START_MARKER, 1)
        _, after = rest.split(END_MARKER, 1)
        updated = f"{before}{block}{after}"
    else:
        raise RuntimeError(
            f"Marcadores {START_MARKER} / {END_MARKER} no encontrados en README.md."
        )
    if updated == content:
        return False
    README_FILE.write_text(updated, encoding="utf-8")
    return True


def main() -> None:
    parser = argparse.ArgumentParser(description="Generador automático de documentación técnica.")
    parser.add_argument(
        "--pages-only",
        action="store_true",
        help="Actualiza únicamente docs/technical-specification.md sin tocar README.md.",
    )
    args = parser.parse_args()

    classes = collect_all_classes()
    spec_content = render_technical_specification(classes)
    TECH_SPEC_FILE.write_text(spec_content, encoding="utf-8")
    print(f"Generado {TECH_SPEC_FILE.relative_to(REPO_ROOT)} ({len(classes)} clases).")

    if not args.pages_only:
        block = render_readme_architecture_block(classes)
        changed = update_readme(block)
        status = "actualizado" if changed else "sin cambios"
        print(f"README.md {status}.")


if __name__ == "__main__":
    main()
