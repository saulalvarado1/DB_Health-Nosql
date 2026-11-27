from datetime import UTC, datetime
from typing import Any

from pymongo import MongoClient
from pymongo.errors import (
    ConfigurationError as MongoConfigurationError,
)
from pymongo.errors import (
    InvalidURI as MongoInvalidURI,
)
from pymongo.errors import (
    OperationFailure as MongoOperationFailure,
)
from pymongo.errors import (
    PyMongoError,
)
from pymongo.errors import (
    ServerSelectionTimeoutError as MongoTimeoutError,
)

from app.domain.errors import ConnectorUnavailableError
from app.domain.models import DatabaseEngine
from app.domain.ports import DatabaseConnector, ForensicIncident


def numeric_value(source: dict[str, Any], key: str) -> float:
    value = source.get(key, 0)
    return float(value) if isinstance(value, int | float) else 0.0


def object_value(source: dict[str, Any], key: str) -> dict[str, Any]:
    value = source.get(key, {})
    return value if isinstance(value, dict) else {}


def _translate_mongodb_error(error: Exception) -> str:
    """Devuelve un diagnóstico seguro en español sin exponer credenciales ni la URI."""
    if isinstance(error, (MongoInvalidURI, MongoConfigurationError, ValueError)):
        return "La URI de MongoDB no tiene un formato válido. Verifica el esquema, host y parámetros."
    if isinstance(error, MongoOperationFailure):
        return (
            "Autenticación o permisos fallidos en MongoDB. "
            "Verifica el usuario, contraseña y authSource."
        )
    if isinstance(error, MongoTimeoutError):
        return (
            "Tiempo de espera agotado al conectar con MongoDB. "
            "Verifica el host, puerto y acceso de red/IP."
        )
    return (
        "No fue posible conectar con MongoDB. "
        "Verifica que la instancia esté accesible y la URI sea correcta."
    )


class MongoDBConnector(DatabaseConnector):
    engine = DatabaseEngine.MONGODB

    def test_connection(self, connection_uri: str) -> None:
        normalized = connection_uri.strip()
        if not normalized.startswith(("mongodb://", "mongodb+srv://")):
            raise ConnectorUnavailableError(
                "La URI de MongoDB no tiene un formato válido. Debe comenzar con mongodb:// o mongodb+srv://."
            )
        client: MongoClient[dict[str, Any]] | None = None
        try:
            client = MongoClient(
                normalized,
                serverSelectionTimeoutMS=5_000,
                connectTimeoutMS=5_000,
                socketTimeoutMS=5_000,
            )
            client.admin.command("ping")
        except (PyMongoError, ValueError, OSError) as error:
            raise ConnectorUnavailableError(_translate_mongodb_error(error)) from error
        finally:
            if client is not None:
                client.close()

    def collect_metrics(self, connection_uri: str) -> dict[str, float]:
        client: MongoClient[dict[str, Any]] | None = None
        server_status: dict[str, Any] = {}
        try:
            client = MongoClient(
                connection_uri,
                serverSelectionTimeoutMS=5_000,
                connectTimeoutMS=5_000,
                socketTimeoutMS=5_000,
            )
            client.admin.command("ping")
            try:
                server_status = client.admin.command("serverStatus")
            except MongoOperationFailure:
                # Planes compartidos gratuitos (ej. MongoDB Atlas Free M0) restringen serverStatus.
                # Como ping ya respondió correctamente, se registra disponibilidad activa sin fallar.
                server_status = {}
        except (PyMongoError, ValueError, OSError) as error:
            raise ConnectorUnavailableError(_translate_mongodb_error(error)) from error
        finally:
            if client is not None:
                client.close()

        connections = object_value(server_status, "connections")
        memory = object_value(server_status, "mem")
        network = object_value(server_status, "network")
        operations = object_value(server_status, "opcounters")
        global_lock = object_value(server_status, "globalLock")
        current_queue = object_value(global_lock, "currentQueue")
        active_clients = object_value(global_lock, "activeClients")
        metrics = object_value(server_status, "metrics")
        document_metrics = object_value(metrics, "document")
        cursor_metrics = object_value(object_value(metrics, "cursor"), "open")
        query_executor = object_value(metrics, "queryExecutor")
        wired_tiger_cache = object_value(object_value(server_status, "wiredTiger"), "cache")

        current_connections = numeric_value(connections, "current")
        available_connections = numeric_value(connections, "available")
        connection_capacity = current_connections + available_connections
        connections_usage_percent = (
            current_connections / connection_capacity * 100 if connection_capacity > 0 else 0.0
        )

        cache_bytes = numeric_value(wired_tiger_cache, "bytes currently in the cache")
        cache_maximum_bytes = numeric_value(wired_tiger_cache, "maximum bytes configured")
        wiredtiger_cache_usage_percent = (
            cache_bytes / cache_maximum_bytes * 100 if cache_maximum_bytes > 0 else 0.0
        )
        dirty_cache_bytes = numeric_value(wired_tiger_cache, "tracked dirty bytes in the cache")
        wiredtiger_cache_dirty_percent = (
            dirty_cache_bytes / cache_maximum_bytes * 100 if cache_maximum_bytes > 0 else 0.0
        )

        total_operations = sum(
            numeric_value(operations, operation)
            for operation in ("insert", "query", "update", "delete", "getmore", "command")
        )
        return {
            "availability": 1.0,
            "connections_active": numeric_value(connections, "active"),
            "connections_available": available_connections,
            "connections_current": current_connections,
            "connections_usage_percent": connections_usage_percent,
            "documents_read_total": numeric_value(document_metrics, "returned"),
            "documents_written_total": sum(
                numeric_value(document_metrics, operation)
                for operation in ("inserted", "updated", "deleted")
            ),
            "global_lock_active_clients": numeric_value(active_clients, "total"),
            "global_lock_queue_total": numeric_value(current_queue, "total"),
            "memory_resident_mb": numeric_value(memory, "resident"),
            "network_bytes_in": numeric_value(network, "bytesIn"),
            "network_bytes_out": numeric_value(network, "bytesOut"),
            "network_requests_total": numeric_value(network, "numRequests"),
            "open_cursors": numeric_value(cursor_metrics, "total"),
            "operations_total": total_operations,
            "query_scanned_documents_total": numeric_value(query_executor, "scannedObjects"),
            "query_scanned_keys_total": numeric_value(query_executor, "scanned"),
            "uptime_seconds": numeric_value(server_status, "uptime"),
            "wiredtiger_cache_dirty_percent": wiredtiger_cache_dirty_percent,
            "wiredtiger_cache_usage_percent": wiredtiger_cache_usage_percent,
        }

    def inspect_incident(self, connection_uri: str) -> ForensicIncident | None:
        """Extrae la operación en progreso más lenta o bloqueante mediante currentOp."""
        client: MongoClient[dict[str, Any]] | None = None
        try:
            client = MongoClient(
                connection_uri,
                serverSelectionTimeoutMS=4000,
                connectTimeoutMS=4000,
                socketTimeoutMS=4000,
            )
            # currentOp busca operaciones activas que lleven más de 1 segundo corriendo
            ops = client.admin.command("currentOp", {"$all": False, "active": True})
            inprog = ops.get("inprog", [])
            # Filtrar operaciones internas del sistema
            user_ops = [
                op
                for op in inprog
                if not str(op.get("ns", "")).startswith(("local.", "admin.", "config."))
                and op.get("op") in {"query", "command", "insert", "update", "remove", "getmore"}
            ]
            if not user_ops:
                # Si no hay exclusivas de usuario, evaluar cualquier operación con alta duración
                user_ops = [op for op in inprog if op.get("secs_running", 0) >= 1]
            if not user_ops:
                return None
            # Ordenar por la más lenta
            slowest = max(user_ops, key=lambda x: x.get("secs_running", 0))
            op_type = slowest.get("op", "operation")
            ns = slowest.get("ns", "desconocido")
            duration_s = float(slowest.get("secs_running", 0))
            client_addr = slowest.get("client")
            command_obj = slowest.get("command", {})
            cmd_preview = str(command_obj)[:80] if command_obj else op_type
            summary = (
                f"Operación '{op_type}' en {ns} activa durante {duration_s}s"
                + (f" (Origen: {client_addr})" if client_addr else "")
            )
            return ForensicIncident(
                operation=cmd_preview,
                duration_seconds=duration_s,
                client_address=str(client_addr) if client_addr else None,
                namespace=str(ns) if ns else None,
                detected_at=datetime.now(UTC),
                summary=summary,
            )
        except Exception:  # noqa: BLE001
            return None
        finally:
            if client is not None:
                client.close()
