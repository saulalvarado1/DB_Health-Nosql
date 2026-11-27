from abc import ABC, abstractmethod
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime

from app.domain.models import DatabaseEngine


@dataclass(frozen=True, slots=True)
class ForensicIncident:
    """Evidencia forense de una consulta u operación anómala que desestabilizó el motor."""

    operation: str
    duration_seconds: float
    client_address: str | None
    namespace: str | None
    detected_at: datetime
    summary: str


class DatabaseConnector(ABC):
    """Contrato que todo motor NoSQL debe implementar."""

    engine: DatabaseEngine

    @abstractmethod
    def test_connection(self, connection_uri: str) -> None:
        """Verifica que la URI sea válida y la instancia responda sin modificar datos."""

    @abstractmethod
    def collect_metrics(self, connection_uri: str) -> Mapping[str, float]:
        """Comprueba la conexión y devuelve métricas normalizadas."""

    def inspect_incident(self, connection_uri: str) -> ForensicIncident | None:
        """Inspecciona operaciones bloqueantes o comandos lentos sin bloquear el motor."""
        return None
