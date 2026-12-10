"""Servicio de notificaciones en tiempo real a Telegram para alertas de bases de datos."""

import html
import logging
import re
from dataclasses import dataclass
from typing import Any

import httpx

from app.core.config import settings
from app.core.secrets import CredentialsCipher
from app.core.time import format_peru_time
from app.domain.errors import ConfigurationError
from app.infrastructure.persistence.models import MonitoredDatabase

logger = logging.getLogger(__name__)

TELEGRAM_API_BASE = "https://api.telegram.org"
TELEGRAM_CHAT_ID_PATTERN = re.compile(r"^(?:-?\d{1,32}|@[A-Za-z0-9_]{5,64})$")


def _is_valid_telegram_chat_id(chat_id: str) -> bool:
    return bool(TELEGRAM_CHAT_ID_PATTERN.fullmatch(chat_id.strip()))


def _database_allows_global_telegram(database: MonitoredDatabase | None) -> bool:
    if settings.allow_shared_telegram_bot:
        return True
    if database is None:
        return False
    owner = database.__dict__.get("owner")
    return bool(getattr(owner, "is_admin", False))


@dataclass(frozen=True, slots=True)
class TelegramDeliveryResult:
    delivered: bool
    status_code: int | None = None
    error_message: str | None = None


class TelegramNotificationService:
    """Envía notificaciones de alerta y salud a través de la API de Telegram."""

    def __init__(
        self,
        cipher: CredentialsCipher | None = None,
        http_client: httpx.Client | None = None,
    ) -> None:
        self._cipher = cipher or CredentialsCipher()
        self._http_client = http_client

    def resolve_bot_token(
        self,
        database: MonitoredDatabase | None = None,
        *,
        allow_global_token: bool | None = None,
    ) -> str | None:
        """Obtiene el bot token específico de la base de datos o, si está autorizado, el global."""
        if database is not None and database.telegram_bot_token_encrypted:
            try:
                return self._cipher.decrypt(database.telegram_bot_token_encrypted)
            except (ValueError, TypeError):
                logger.warning("No fue posible descifrar el token de Telegram personalizado.")
                return None

        can_use_global = (
            _database_allows_global_telegram(database)
            if allow_global_token is None
            else allow_global_token
        )
        if can_use_global and settings.telegram_bot_token is not None:
            return settings.telegram_bot_token.get_secret_value()

        return None

    def send_message(
        self,
        bot_token: str,
        chat_id: str,
        text: str,
        parse_mode: str = "HTML",
        reply_markup: dict[str, Any] | None = None,
    ) -> TelegramDeliveryResult:
        """Envía un mensaje directo a Telegram via HTTP POST."""
        clean_token = bot_token.strip()
        clean_chat_id = chat_id.strip()
        if not clean_token:
            return TelegramDeliveryResult(
                delivered=False, error_message="Token de bot no configurado."
            )
        if not clean_chat_id:
            return TelegramDeliveryResult(delivered=False, error_message="Chat ID no configurado.")
        if not _is_valid_telegram_chat_id(clean_chat_id):
            return TelegramDeliveryResult(
                delivered=False,
                error_message="El Chat ID de Telegram no tiene un formato válido.",
            )

        url = f"{TELEGRAM_API_BASE}/bot{clean_token}/sendMessage"
        payload: dict[str, Any] = {
            "chat_id": clean_chat_id,
            "text": text,
            "parse_mode": parse_mode,
            "disable_web_page_preview": True,
        }
        if reply_markup is not None:
            payload["reply_markup"] = reply_markup

        try:
            if self._http_client is not None:
                response = self._http_client.post(url, json=payload, timeout=10.0)
            else:
                with httpx.Client(timeout=10.0) as client:
                    response = client.post(url, json=payload)

            if response.status_code == 200:
                return TelegramDeliveryResult(delivered=True, status_code=200)

            try:
                data = response.json()
                description = data.get("description", response.text)
            except (ValueError, KeyError):
                description = response.text

            logger.warning(
                "Error en Telegram API al enviar notificación. Código %s: %s",
                response.status_code,
                description,
            )
            return TelegramDeliveryResult(
                delivered=False,
                status_code=response.status_code,
                error_message=f"Telegram API respondió con error ({response.status_code}): {description}",
            )
        except Exception as error:  # noqa: BLE001 - Notification delivery failure must not crash monitoring.
            logger.warning("Excepción de red al enviar mensaje a Telegram: %s", error)
            return TelegramDeliveryResult(
                delivered=False,
                error_message=f"No se pudo conectar con los servidores de Telegram: {error}",
            )

    def send_test_notification(
        self,
        database: MonitoredDatabase,
        custom_chat_id: str | None = None,
        custom_bot_token: str | None = None,
        *,
        allow_global_token: bool | None = None,
    ) -> TelegramDeliveryResult:
        """Envía un mensaje de prueba para validar que el bot y chat_id funcionen."""
        token = custom_bot_token or self.resolve_bot_token(
            database, allow_global_token=allow_global_token
        )
        chat_id = custom_chat_id or database.telegram_chat_id

        if not token:
            raise ConfigurationError(
                "No hay un Bot Token de Telegram configurado para esta instancia. "
                "Ingresa tu propio Bot Token o habilita el bot compartido del sistema."
            )
        if not chat_id:
            raise ConfigurationError(
                "Debes ingresar un Chat ID de Telegram para realizar la prueba."
            )
        if not _is_valid_telegram_chat_id(chat_id):
            raise ConfigurationError(
                "El Chat ID de Telegram no tiene un formato válido (usa un ID numérico o @canal)."
            )

        now_str = format_peru_time()
        message = (
            "🤖 <b>DB Health Monitor — Notificación de Prueba</b>\n\n"
            f"✅ ¡Conexión con Telegram verificada exitosamente!\n\n"
            f"<b>Base de Datos:</b> <code>{html.escape(database.name)}</code>\n"
            f"<b>Motor:</b> {html.escape(database.engine_id.upper())}\n"
            f"<b>Fecha:</b> {now_str}\n\n"
            "<i>Recibirás alertas en este chat cuando el estado de tu base de datos cambie según las reglas configuradas.</i>"
        )
        reply_markup = {
            "inline_keyboard": [
                [
                    {
                        "text": "🌐 Abrir Dashboard",
                        "url": f"https://dbhealth.alvarado1.tech/databases/{database.id}",
                    },
                    {"text": "📊 Ver Estado", "callback_data": f"status:{database.id}"},
                ]
            ]
        }
        return self.send_message(
            bot_token=token, chat_id=chat_id, text=message, reply_markup=reply_markup
        )

    def notify_alert_event(
        self,
        database: MonitoredDatabase,
        *,
        event_type: str,  # 'warning', 'critical', 'recovery'
        message: str,
        health_score: int,
        health_status: str,
    ) -> TelegramDeliveryResult | None:
        """Evalúa si la base de datos tiene habilitada la notificación y envía el aviso."""
        if not database.telegram_notifications_enabled or not database.telegram_chat_id:
            return None

        if event_type == "warning" and not database.notify_on_warning:
            return None
        if event_type == "critical" and not database.notify_on_critical:
            return None
        if event_type == "recovery" and not database.notify_on_recovery:
            return None

        bot_token = self.resolve_bot_token(database)
        if not bot_token:
            logger.warning(
                "Notificaciones activadas para %s pero no se encontró un bot token válido.",
                database.id,
            )
            return None

        now_str = format_peru_time()
        escaped_name = html.escape(database.name)
        escaped_engine = html.escape(database.engine_id.upper())
        escaped_msg = html.escape(message)

        if event_type == "critical":
            header = "🚨 <b>ALERTA CRÍTICA: DB Health Monitor</b>"
            status_text = "🔴 CRÍTICO"
        elif event_type == "warning":
            header = "⚠️ <b>ADVERTENCIA: DB Health Monitor</b>"
            status_text = "🟡 ADVERTENCIA"
        else:
            header = "✅ <b>RECUPERACIÓN: DB Health Monitor</b>"
            status_text = "🟢 SALUDABLE"

        text = (
            f"{header}\n\n"
            f"<b>Base de Datos:</b> <code>{escaped_name}</code> ({escaped_engine})\n"
            f"<b>Estado:</b> {status_text} (Score: <b>{health_score}/100</b>)\n"
            f"<b>Detalle:</b> {escaped_msg}\n"
            f"<b>Fecha:</b> {now_str}"
        )

        buttons = [
            [
                {
                    "text": "🌐 Ver en Dashboard",
                    "url": f"https://dbhealth.alvarado1.tech/databases/{database.id}",
                }
            ]
        ]
        if event_type in {"warning", "critical"}:
            buttons[0].append(
                {"text": "👁️ Reconocer Incidente", "callback_data": f"ack:{database.id}"}
            )

        reply_markup = {"inline_keyboard": buttons}
        return self.send_message(
            bot_token=bot_token,
            chat_id=database.telegram_chat_id,
            text=text,
            reply_markup=reply_markup,
        )
