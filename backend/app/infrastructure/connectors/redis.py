from datetime import UTC, datetime
from typing import Any

import redis
from redis.exceptions import (
    AuthenticationError as RedisAuthenticationError,
)
from redis.exceptions import (
    ConnectionError as RedisConnectionError,
)
from redis.exceptions import (
    RedisError,
)
from redis.exceptions import (
    TimeoutError as RedisTimeoutError,
)

from app.domain.errors import ConnectorUnavailableError
from app.domain.models import DatabaseEngine
from app.domain.ports import DatabaseConnector, ForensicIncident
from app.infrastructure.connectors.network_safety import validate_connection_uri


def as_float(value: Any) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def _translate_redis_error(error: Exception) -> str:
    """Devuelve un diagnóstico seguro en español sin exponer credenciales ni la URI."""
    if isinstance(error, ValueError):
        return "La URI de Redis no tiene un formato válido. Verifica el esquema, host y puerto."
    if isinstance(error, RedisAuthenticationError):
        return "Autenticación fallida en Redis. Verifica el usuario y la contraseña."
    if isinstance(error, RedisTimeoutError):
        return "Tiempo de espera agotado al conectar con Redis. Verifica el host, puerto y firewall."
    if isinstance(error, RedisConnectionError):
        return (
            "Conexión rechazada o sin respuesta de Redis. "
            "El servicio podría estar detenido o el puerto cerrado."
        )
    return (
        "No fue posible conectar con Redis. "
        "Verifica que la instancia esté accesible y la URI sea correcta."
    )


def _sanitize_redis_command(raw_cmd: Any) -> str:
    """Conserva solo el verbo del comando Redis y oculta claves/valores para evitar fugas de datos."""
    tokens: list[str] = []
    if isinstance(raw_cmd, bytes):
        tokens = raw_cmd.decode("utf-8", errors="replace").split()
    elif isinstance(raw_cmd, list):
        for item in raw_cmd:
            part = item.decode("utf-8", errors="replace") if isinstance(item, bytes) else str(item)
            if part.strip():
                tokens.append(part.strip())
    elif raw_cmd:
        tokens = str(raw_cmd).split()

    if not tokens:
        return "UNKNOWN"

    verb = tokens[0].upper()[:40]
    arg_count = len(tokens) - 1
    if arg_count <= 0:
        return verb
    suffix = "arg redactado" if arg_count == 1 else "args redactados"
    return f"{verb} [{arg_count} {suffix}]"


class RedisConnector(DatabaseConnector):
    engine = DatabaseEngine.REDIS

    def test_connection(self, connection_uri: str) -> None:
        normalized = validate_connection_uri(
            connection_uri,
            allowed_schemes=("redis://", "rediss://"),
            engine_label="Redis",
        )
        client: redis.Redis | None = None
        try:
            client = redis.Redis.from_url(
                normalized,
                socket_connect_timeout=5,
                socket_timeout=5,
            )
            client.ping()
        except (ValueError, RedisError, OSError) as error:
            raise ConnectorUnavailableError(_translate_redis_error(error)) from error
        finally:
            if client is not None:
                client.close()

    def collect_metrics(self, connection_uri: str) -> dict[str, float]:
        normalized = validate_connection_uri(
            connection_uri,
            allowed_schemes=("redis://", "rediss://"),
            engine_label="Redis",
        )
        client: redis.Redis | None = None
        try:
            client = redis.Redis.from_url(
                normalized,
                socket_connect_timeout=5,
                socket_timeout=5,
            )
            client.ping()
            info = client.info()
        except (RedisError, ValueError, OSError) as error:
            raise ConnectorUnavailableError(_translate_redis_error(error)) from error
        finally:
            if client is not None:
                client.close()

        used_memory = as_float(info.get("used_memory"))
        max_memory = as_float(info.get("maxmemory"))
        memory_usage_percent = used_memory / max_memory * 100 if max_memory > 0 else 0.0
        keyspace_hits = as_float(info.get("keyspace_hits"))
        keyspace_misses = as_float(info.get("keyspace_misses"))
        keyspace_lookups = keyspace_hits + keyspace_misses
        keyspace_hit_rate_percent = (
            keyspace_hits / keyspace_lookups * 100 if keyspace_lookups > 0 else 0.0
        )
        keyspace_databases = [
            value
            for key, value in info.items()
            if key.startswith("db") and key[2:].isdigit() and isinstance(value, dict)
        ]
        keys_total = sum(as_float(database.get("keys")) for database in keyspace_databases)
        expiring_keys_total = sum(
            as_float(database.get("expires")) for database in keyspace_databases
        )
        return {
            "availability": 1.0,
            "blocked_clients": as_float(info.get("blocked_clients")),
            "connected_clients": as_float(info.get("connected_clients")),
            "connected_replicas": as_float(info.get("connected_slaves")),
            "evicted_keys": as_float(info.get("evicted_keys")),
            "expired_keys": as_float(info.get("expired_keys")),
            "expiring_keys_total": expiring_keys_total,
            "instantaneous_input_kbps": as_float(info.get("instantaneous_input_kbps")),
            "instantaneous_output_kbps": as_float(info.get("instantaneous_output_kbps")),
            "keys_total": keys_total,
            "keyspace_hit_rate_percent": keyspace_hit_rate_percent,
            "keyspace_hits_total": keyspace_hits,
            "keyspace_misses_total": keyspace_misses,
            "latest_fork_microseconds": as_float(info.get("latest_fork_usec")),
            "loading": as_float(info.get("loading")),
            "memory_fragmentation_ratio": as_float(info.get("mem_fragmentation_ratio")),
            "memory_usage_percent": memory_usage_percent,
            "network_input_bytes_total": as_float(info.get("total_net_input_bytes")),
            "network_output_bytes_total": as_float(info.get("total_net_output_bytes")),
            "operations_per_second": as_float(info.get("instantaneous_ops_per_sec")),
            "persistence_last_save_success": (
                1.0 if info.get("rdb_last_bgsave_status") == "ok" else 0.0
            ),
            "pubsub_channels": as_float(info.get("pubsub_channels")),
            "rejected_connections": as_float(info.get("rejected_connections")),
            "total_commands_processed": as_float(info.get("total_commands_processed")),
            "total_connections_received": as_float(info.get("total_connections_received")),
            "uptime_seconds": as_float(info.get("uptime_in_seconds")),
            "used_memory_bytes": used_memory,
        }

    def inspect_incident(
        self, connection_uri: str, *, max_age_seconds: int = 90
    ) -> ForensicIncident | None:
        """Extrae una consulta lenta reciente de SLOWLOG en Redis (sin exponer argumentos)."""
        normalized = validate_connection_uri(
            connection_uri,
            allowed_schemes=("redis://", "rediss://"),
            engine_label="Redis",
        )
        client: redis.Redis | None = None
        try:
            client = redis.Redis.from_url(
                normalized,
                socket_connect_timeout=3,
                socket_timeout=3,
            )
            entries = client.slowlog_get(5)
            if not entries:
                return None

            now_dt = datetime.now(UTC)
            now_ts = now_dt.timestamp()
            recent_entry: dict[str, Any] | None = None
            for candidate in entries:
                start_time = candidate.get("start_time")
                if start_time is not None:
                    try:
                        age_seconds = now_ts - float(start_time)
                    except (TypeError, ValueError):
                        continue
                    if age_seconds > max_age_seconds:
                        continue
                recent_entry = candidate
                break

            if recent_entry is None:
                return None

            safe_command = _sanitize_redis_command(recent_entry.get("command", b""))
            duration_us = recent_entry.get("duration", 0)
            duration_s = round(duration_us / 1_000_000.0, 3)
            client_addr = recent_entry.get("client_address")
            if isinstance(client_addr, bytes):
                client_addr = client_addr.decode("utf-8", errors="replace")
            summary = (
                f"Comando '{safe_command[:60]}' bloqueó el motor por {duration_s}s"
                + (f" (Origen: {client_addr})" if client_addr else "")
            )
            return ForensicIncident(
                operation=safe_command[:120],
                duration_seconds=duration_s,
                client_address=str(client_addr) if client_addr else None,
                namespace=None,
                detected_at=now_dt,
                summary=summary,
            )
        except Exception:  # noqa: BLE001
            return None
        finally:
            if client is not None:
                client.close()
