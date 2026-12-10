from typing import Any

import pytest

from app.infrastructure.connectors import mongodb as mongodb_connector
from app.infrastructure.connectors import redis as redis_connector


class FakeMongoAdmin:
    def command(self, command: str) -> dict[str, Any]:
        if command == "ping":
            return {"ok": 1.0}
        return {
            "connections": {"current": 20, "available": 80, "active": 7},
            "globalLock": {
                "currentQueue": {"total": 2},
                "activeClients": {"total": 9},
            },
            "mem": {"resident": 256},
            "metrics": {
                "document": {"returned": 100, "inserted": 3, "updated": 4, "deleted": 5},
                "cursor": {"open": {"total": 6}},
                "queryExecutor": {"scanned": 70, "scannedObjects": 80},
            },
            "network": {"bytesIn": 1_024, "bytesOut": 2_048, "numRequests": 12},
            "opcounters": {
                "insert": 1,
                "query": 2,
                "update": 3,
                "delete": 4,
                "getmore": 5,
                "command": 6,
            },
            "uptime": 3_600,
            "wiredTiger": {
                "cache": {
                    "bytes currently in the cache": 750,
                    "maximum bytes configured": 1_000,
                    "tracked dirty bytes in the cache": 100,
                }
            },
        }


class FakeMongoClient:
    last_instance: "FakeMongoClient | None" = None

    def __init__(self, *_args: object, **_kwargs: object) -> None:
        self.admin = FakeMongoAdmin()
        self.closed = False
        FakeMongoClient.last_instance = self

    def close(self) -> None:
        self.closed = True


class FakeRedisClient:
    def __init__(self) -> None:
        self.closed = False

    def ping(self) -> bool:
        return True

    def info(self) -> dict[str, Any]:
        return {
            "used_memory": 25,
            "maxmemory": 100,
            "blocked_clients": 2,
            "connected_clients": 3,
            "connected_slaves": 1,
            "evicted_keys": 4,
            "expired_keys": 5,
            "instantaneous_input_kbps": 1.5,
            "instantaneous_output_kbps": 2.5,
            "keyspace_hits": 80,
            "keyspace_misses": 20,
            "latest_fork_usec": 250,
            "loading": 0,
            "mem_fragmentation_ratio": 1.25,
            "instantaneous_ops_per_sec": 6,
            "total_net_input_bytes": 1_024,
            "total_net_output_bytes": 2_048,
            "rdb_last_bgsave_status": "ok",
            "pubsub_channels": 2,
            "rejected_connections": 7,
            "total_commands_processed": 200,
            "total_connections_received": 50,
            "uptime_in_seconds": 3_600,
            "db0": {"keys": 8, "expires": 3},
            "db2": {"keys": 2, "expires": 1},
        }

    def close(self) -> None:
        self.closed = True


def test_mongodb_connector_collects_the_expanded_metric_set(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(mongodb_connector, "MongoClient", FakeMongoClient)

    metrics = mongodb_connector.MongoDBConnector().collect_metrics("mongodb://example")

    assert metrics == {
        "availability": 1.0,
        "connections_active": 7.0,
        "connections_available": 80.0,
        "connections_current": 20.0,
        "connections_usage_percent": 20.0,
        "documents_read_total": 100.0,
        "documents_written_total": 12.0,
        "global_lock_active_clients": 9.0,
        "global_lock_queue_total": 2.0,
        "memory_resident_mb": 256.0,
        "network_bytes_in": 1_024.0,
        "network_bytes_out": 2_048.0,
        "network_requests_total": 12.0,
        "open_cursors": 6.0,
        "operations_total": 21.0,
        "query_scanned_documents_total": 80.0,
        "query_scanned_keys_total": 70.0,
        "uptime_seconds": 3_600.0,
        "wiredtiger_cache_dirty_percent": 10.0,
        "wiredtiger_cache_usage_percent": 75.0,
    }
    assert FakeMongoClient.last_instance is not None
    assert FakeMongoClient.last_instance.closed is True


def test_redis_connector_collects_the_expanded_metric_set(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = FakeRedisClient()
    monkeypatch.setattr(redis_connector.redis.Redis, "from_url", lambda *_args, **_kwargs: client)

    metrics = redis_connector.RedisConnector().collect_metrics("redis://example")

    assert metrics == {
        "availability": 1.0,
        "blocked_clients": 2.0,
        "connected_clients": 3.0,
        "connected_replicas": 1.0,
        "evicted_keys": 4.0,
        "expired_keys": 5.0,
        "expiring_keys_total": 4.0,
        "instantaneous_input_kbps": 1.5,
        "instantaneous_output_kbps": 2.5,
        "keys_total": 10.0,
        "keyspace_hit_rate_percent": 80.0,
        "keyspace_hits_total": 80.0,
        "keyspace_misses_total": 20.0,
        "latest_fork_microseconds": 250.0,
        "loading": 0.0,
        "memory_fragmentation_ratio": 1.25,
        "memory_usage_percent": 25.0,
        "network_input_bytes_total": 1_024.0,
        "network_output_bytes_total": 2_048.0,
        "operations_per_second": 6.0,
        "persistence_last_save_success": 1.0,
        "pubsub_channels": 2.0,
        "rejected_connections": 7.0,
        "total_commands_processed": 200.0,
        "total_connections_received": 50.0,
        "uptime_seconds": 3_600.0,
        "used_memory_bytes": 25.0,
    }
    assert client.closed is True


def test_derived_percentages_are_safe_when_denominators_are_zero(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = FakeRedisClient()
    monkeypatch.setattr(
        client,
        "info",
        lambda: {
            "used_memory": 25,
            "maxmemory": 0,
            "keyspace_hits": 0,
            "keyspace_misses": 0,
        },
    )
    monkeypatch.setattr(redis_connector.redis.Redis, "from_url", lambda *_args, **_kwargs: client)

    metrics = redis_connector.RedisConnector().collect_metrics("redis://example")

    assert metrics["memory_usage_percent"] == 0.0
    assert metrics["keyspace_hit_rate_percent"] == 0.0


def test_redis_test_connection_validates_scheme_and_pings(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.domain.errors import ConnectorUnavailableError

    connector = redis_connector.RedisConnector()
    with pytest.raises(ConnectorUnavailableError, match="redis://"):
        connector.test_connection("adawd")

    client = FakeRedisClient()
    monkeypatch.setattr(redis_connector.redis.Redis, "from_url", lambda *_args, **_kwargs: client)
    connector.test_connection("redis://user:secret@example:6379/0")
    assert client.closed is True


def test_redis_test_connection_hides_credentials_on_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from redis.exceptions import AuthenticationError

    from app.domain.errors import ConnectorUnavailableError

    class FailingRedisClient(FakeRedisClient):
        def ping(self) -> bool:
            raise AuthenticationError("WRONGPASS for super-secret-pass")

    client = FailingRedisClient()
    monkeypatch.setattr(redis_connector.redis.Redis, "from_url", lambda *_args, **_kwargs: client)

    with pytest.raises(ConnectorUnavailableError) as exc_info:
        redis_connector.RedisConnector().test_connection("redis://user:super-secret-pass@host:6379/0")

    assert "super-secret-pass" not in str(exc_info.value)
    assert "Autenticación" in str(exc_info.value)
    assert client.closed is True


def test_mongodb_test_connection_validates_scheme_and_pings(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.domain.errors import ConnectorUnavailableError

    connector = mongodb_connector.MongoDBConnector()
    with pytest.raises(ConnectorUnavailableError, match="mongodb://"):
        connector.test_connection("redis://wrong-engine:6379/0")

    monkeypatch.setattr(mongodb_connector, "MongoClient", FakeMongoClient)
    connector.test_connection("mongodb://user:secret@example:27017/?authSource=admin")
    assert FakeMongoClient.last_instance is not None
    assert FakeMongoClient.last_instance.closed is True


def test_mongodb_connector_falls_back_when_server_status_is_restricted(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from pymongo.errors import OperationFailure

    class RestrictedAtlasAdmin:
        def command(self, command: str) -> dict[str, Any]:
            if command == "ping":
                return {"ok": 1.0}
            raise OperationFailure("CMD_NOT_ALLOWED: serverStatus is not allowed in this atlas tier")

    class RestrictedAtlasClient(FakeMongoClient):
        def __init__(self, *_args: object, **_kwargs: object) -> None:
            super().__init__()
            self.admin = RestrictedAtlasAdmin()  # type: ignore[assignment]

    monkeypatch.setattr(mongodb_connector, "MongoClient", RestrictedAtlasClient)
    metrics = mongodb_connector.MongoDBConnector().collect_metrics(
        "mongodb+srv://user:secret@cluster0.example.mongodb.net/"
    )
    assert metrics == {"availability": 1.0}
    assert RestrictedAtlasClient.last_instance is not None
    assert RestrictedAtlasClient.last_instance.closed is True


def test_inspect_incident_forensics(monkeypatch: pytest.MonkeyPatch) -> None:
    # 1. Test Redis slowlog extraction (redacts sensitive arguments)
    class FakeSlowlogRedis(FakeRedisClient):
        def slowlog_get(self, *_args: object, **_kwargs: object) -> list[dict[str, Any]]:
            return [
                {
                    "id": 1,
                    "duration": 4_500_000,
                    "command": [b"SET", b"user:secret-key", b"super-sensitive-pii"],
                    "client_address": b"192.168.1.100:6379",
                }
            ]

    monkeypatch.setattr(redis_connector.redis.Redis, "from_url", lambda *_args, **_kwargs: FakeSlowlogRedis())
    redis_incident = redis_connector.RedisConnector().inspect_incident("redis://localhost:6379")
    assert redis_incident is not None
    assert redis_incident.operation == "SET [2 args redactados]"
    assert "secret-key" not in redis_incident.operation
    assert "super-sensitive-pii" not in redis_incident.summary
    assert redis_incident.duration_seconds == 4.5
    assert "192.168.1.100:6379" in (redis_incident.client_address or "")

    # 2. Test MongoDB currentOp extraction (redacts query filters/documents)
    class ForensicsMongoAdmin:
        def command(self, command: str, *args: object, **_kwargs: object) -> dict[str, Any]:
            if command == "currentOp":
                return {
                    "inprog": [
                        {
                            "op": "query",
                            "ns": "tienda.pedidos",
                            "secs_running": 8,
                            "client": "10.0.0.5:54321",
                            "command": {"find": "pedidos", "filter": {"email": "victim@corp.com"}},
                        }
                    ]
                }
            return {}

    class ForensicsMongoClient(FakeMongoClient):
        def __init__(self, *_args: object, **_kwargs: object) -> None:
            super().__init__()
            self.admin = ForensicsMongoAdmin()  # type: ignore[assignment]

    monkeypatch.setattr(mongodb_connector, "MongoClient", ForensicsMongoClient)
    mongo_incident = mongodb_connector.MongoDBConnector().inspect_incident(
        "mongodb+srv://user:secret@cluster0.example.mongodb.net/"
    )
    assert mongo_incident is not None
    assert mongo_incident.operation == "find (tienda.pedidos)"
    assert "victim@corp.com" not in mongo_incident.operation
    assert "victim@corp.com" not in mongo_incident.summary
    assert mongo_incident.namespace == "tienda.pedidos"
    assert mongo_incident.duration_seconds == 8.0
    assert mongo_incident.client_address == "10.0.0.5:54321"


def test_inspect_incident_ignores_stale_redis_slowlog_and_fast_mongo_queries(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import time

    # 1. Redis slowlog antiguo (> 90s) no debe disparar alerta fantasma
    class StaleSlowlogRedis(FakeRedisClient):
        def slowlog_get(self, *_args: object, **_kwargs: object) -> list[dict[str, Any]]:
            return [
                {
                    "id": 99,
                    "start_time": int(time.time()) - 3_600,
                    "duration": 5_000_000,
                    "command": [b"KEYS", b"*"],
                }
            ]

    monkeypatch.setattr(
        redis_connector.redis.Redis, "from_url", lambda *_args, **_kwargs: StaleSlowlogRedis()
    )
    assert redis_connector.RedisConnector().inspect_incident("redis://localhost:6379") is None

    # 2. MongoDB consulta activa normal (< 1s) no debe disparar incidente forense
    class FastOpMongoAdmin:
        def command(self, command: str, *args: object, **_kwargs: object) -> dict[str, Any]:
            if command == "currentOp":
                return {
                    "inprog": [
                        {
                            "op": "query",
                            "ns": "tienda.pedidos",
                            "secs_running": 0,
                            "command": {"find": "pedidos"},
                        }
                    ]
                }
            return {}

    class FastOpMongoClient(FakeMongoClient):
        def __init__(self, *_args: object, **_kwargs: object) -> None:
            super().__init__()
            self.admin = FastOpMongoAdmin()  # type: ignore[assignment]

    monkeypatch.setattr(mongodb_connector, "MongoClient", FastOpMongoClient)
    assert (
        mongodb_connector.MongoDBConnector().inspect_incident(
            "mongodb+srv://user:secret@cluster0.example.mongodb.net/"
        )
        is None
    )


@pytest.mark.parametrize(
    "uri",
    [
        "unix:///var/run/redis/redis.sock",
        "redis://169.254.169.254:6379/0",
        "redis://[::ffff:169.254.169.254]:6379/0",
        "redis://metadata.google.internal:6379/0",
        "redis://0.0.0.0:6379/0",
    ],
)
def test_redis_connector_always_blocks_unix_sockets_and_metadata(
    monkeypatch: pytest.MonkeyPatch, uri: str
) -> None:
    from app.core.config import settings
    from app.domain.errors import ConnectorUnavailableError

    monkeypatch.setattr(settings, "allow_private_db_hosts", True)
    with pytest.raises(ConnectorUnavailableError):
        redis_connector.RedisConnector().test_connection(uri)


@pytest.mark.parametrize(
    "uri",
    [
        "mongodb://%2Ftmp%2Fmongodb-27017.sock/",
        "mongodb://169.254.169.254:27017/admin",
        "mongodb://metadata.google.internal:27017/admin",
        "mongodb://public.example.com:27017,169.254.169.254:27017/admin",
    ],
)
def test_mongodb_connector_always_blocks_unix_sockets_and_metadata(
    monkeypatch: pytest.MonkeyPatch, uri: str
) -> None:
    from app.core.config import settings
    from app.domain.errors import ConnectorUnavailableError

    monkeypatch.setattr(settings, "allow_private_db_hosts", True)
    with pytest.raises(ConnectorUnavailableError):
        mongodb_connector.MongoDBConnector().test_connection(uri)


@pytest.mark.parametrize(
    "uri",
    [
        "redis://127.0.0.1:6379/0",
        "redis://localhost:6379/0",
        "redis://10.0.0.10:6379/0",
        "redis://192.168.1.50:6379/0",
        "redis://host.docker.internal:6379/0",
        "redis://postgres:5432/0",
    ],
)
def test_private_hosts_are_blocked_when_disallowed_and_allowed_when_enabled(
    monkeypatch: pytest.MonkeyPatch, uri: str
) -> None:
    from app.core.config import settings
    from app.domain.errors import ConnectorUnavailableError

    client = FakeRedisClient()
    monkeypatch.setattr(redis_connector.redis.Redis, "from_url", lambda *_args, **_kwargs: client)

    monkeypatch.setattr(settings, "allow_private_db_hosts", False)
    with pytest.raises(ConnectorUnavailableError, match="deshabilitadas"):
        redis_connector.RedisConnector().test_connection(uri)

    monkeypatch.setattr(settings, "allow_private_db_hosts", True)
    redis_connector.RedisConnector().test_connection(uri)


def test_dns_resolution_to_metadata_or_private_ip_is_blocked(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import socket

    from app.core.config import settings
    from app.domain.errors import ConnectorUnavailableError
    from app.infrastructure.connectors import network_safety

    monkeypatch.setattr(settings, "allow_private_db_hosts", True)
    monkeypatch.setattr(
        network_safety.socket,
        "getaddrinfo",
        lambda *_args, **_kwargs: [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("169.254.169.254", 0))],
    )
    with pytest.raises(ConnectorUnavailableError, match="bloqueado"):
        redis_connector.RedisConnector().test_connection("redis://rebind.example.com:6379/0")

    monkeypatch.setattr(settings, "allow_private_db_hosts", False)
    monkeypatch.setattr(
        network_safety.socket,
        "getaddrinfo",
        lambda *_args, **_kwargs: [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("10.1.2.3", 0))],
    )
    with pytest.raises(ConnectorUnavailableError, match="deshabilitadas"):
        mongodb_connector.MongoDBConnector().test_connection("mongodb://internal.example.com:27017/")
