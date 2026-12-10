"""Validación de URIs y destinos de red para prevenir SSRF y acceso a sockets locales."""

from __future__ import annotations

import ipaddress
import socket
from urllib.parse import unquote

from app.core.config import settings
from app.domain.errors import ConnectorUnavailableError

BLOCKED_METADATA_HOSTS = frozenset(
    {
        "metadata",
        "metadata.google.internal",
        "metadata.goog",
        "instance-data",
        "metadata.azure.com",
    }
)
PRIVATE_HOSTNAME_EXACT = frozenset(
    {
        "localhost",
        "host.docker.internal",
        "gateway.docker.internal",
        "docker.for.mac.localhost",
        "docker.for.win.localhost",
    }
)
PRIVATE_HOSTNAME_SUFFIXES = (".localhost", ".local", ".localdomain", ".internal")
ALIBABA_METADATA_IP = ipaddress.IPv4Address("100.100.100.200")
CGNAT_NETWORK = ipaddress.IPv4Network("100.64.0.0/10")


def _normalize_ip(
    address: ipaddress.IPv4Address | ipaddress.IPv6Address,
) -> ipaddress.IPv4Address | ipaddress.IPv6Address:
    if isinstance(address, ipaddress.IPv6Address) and address.ipv4_mapped is not None:
        return address.ipv4_mapped
    return address


def _check_ip_allowed(
    raw_ip: ipaddress.IPv4Address | ipaddress.IPv6Address,
    *,
    allow_private_hosts: bool,
) -> None:
    ip = _normalize_ip(raw_ip)
    if (
        ip.is_link_local
        or ip.is_multicast
        or ip.is_unspecified
        or ip == ALIBABA_METADATA_IP
    ):
        raise ConnectorUnavailableError(
            "El destino especificado está bloqueado por política de seguridad (metadatos o dirección no permitida)."
        )

    if not allow_private_hosts:
        is_cgnat = isinstance(ip, ipaddress.IPv4Address) and ip in CGNAT_NETWORK
        if ip.is_private or ip.is_loopback or ip.is_reserved or is_cgnat:
            raise ConnectorUnavailableError(
                "Las conexiones a hosts locales o redes privadas están deshabilitadas en este entorno."
            )


def _extract_hosts(normalized_uri: str, *, allow_multiple_hosts: bool) -> list[str]:
    _, rest = normalized_uri.split("://", 1)
    authority_with_auth = rest.split("/", 1)[0].split("?", 1)[0].split("#", 1)[0]
    authority = authority_with_auth.rsplit("@", 1)[-1].strip()
    if not authority:
        raise ConnectorUnavailableError("La URI no especifica un host válido.")

    # Bloquea rutas de sockets Unix codificadas (ej. mongodb://%2Ftmp%2Fmongodb.sock)
    decoded_authority = unquote(authority)
    if "/" in decoded_authority or "\\" in decoded_authority:
        raise ConnectorUnavailableError(
            "No se permiten conexiones mediante sockets locales (Unix domain sockets)."
        )

    host_entries = authority.split(",") if allow_multiple_hosts else [authority]
    hosts: list[str] = []
    for raw_entry in host_entries:
        entry = raw_entry.strip()
        if not entry:
            raise ConnectorUnavailableError("La URI contiene un host vacío.")

        if entry.startswith("["):
            closing = entry.find("]")
            if closing == -1:
                raise ConnectorUnavailableError("La dirección IPv6 de la URI no es válida.")
            host = entry[1:closing]
        else:
            if entry.count(":") > 1:
                raise ConnectorUnavailableError("El host especificado en la URI no es válido.")
            host = entry.split(":", 1)[0]

        cleaned_host = host.strip().lower().rstrip(".")
        if not cleaned_host:
            raise ConnectorUnavailableError("La URI no especifica un host válido.")
        hosts.append(cleaned_host)

    return hosts


def _validate_host(host: str, *, allow_private_hosts: bool) -> None:
    if host in BLOCKED_METADATA_HOSTS:
        raise ConnectorUnavailableError(
            "El destino especificado está bloqueado por política de seguridad (metadatos cloud)."
        )

    try:
        literal_ip = ipaddress.ip_address(host)
    except ValueError:
        literal_ip = None

    if literal_ip is not None:
        _check_ip_allowed(literal_ip, allow_private_hosts=allow_private_hosts)
        return

    if not allow_private_hosts and (
        host in PRIVATE_HOSTNAME_EXACT
        or host.endswith(PRIVATE_HOSTNAME_SUFFIXES)
        or "." not in host
    ):
        raise ConnectorUnavailableError(
            "Las conexiones a hosts locales o internos están deshabilitadas en este entorno."
        )

    try:
        resolved = socket.getaddrinfo(host, None, type=socket.SOCK_STREAM)
    except OSError:
        return

    for _family, _socktype, _proto, _canonname, sockaddr in resolved:
        ip_str = sockaddr[0].split("%", 1)[0]
        try:
            resolved_ip = ipaddress.ip_address(ip_str)
        except ValueError:
            continue
        _check_ip_allowed(resolved_ip, allow_private_hosts=allow_private_hosts)


def validate_connection_uri(
    connection_uri: str,
    *,
    allowed_schemes: tuple[str, ...],
    engine_label: str,
    allow_multiple_hosts: bool = False,
    allow_private_hosts: bool | None = None,
) -> str:
    """Valida esquema y destino de red para prevenir SSRF y sockets Unix locales."""
    normalized = connection_uri.strip()
    if normalized.lower().startswith("unix://"):
        raise ConnectorUnavailableError(
            "No se permiten conexiones mediante sockets locales (unix://)."
        )
    if not normalized.startswith(allowed_schemes):
        expected = " o ".join(allowed_schemes)
        raise ConnectorUnavailableError(
            f"La URI de {engine_label} no tiene un formato válido. Debe comenzar con {expected}."
        )

    effective_allow_private = (
        settings.allows_private_db_hosts
        if allow_private_hosts is None
        else allow_private_hosts
    )
    hosts = _extract_hosts(normalized, allow_multiple_hosts=allow_multiple_hosts)
    for host in hosts:
        _validate_host(host, allow_private_hosts=effective_allow_private)

    return normalized
