"""Servicio interactivo de Telegram Bot para comandos /status, /alerts, /ping y botones."""

from __future__ import annotations

import hmac
import html
import logging
import threading
import time
from typing import Any
from uuid import UUID

import httpx
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.core.secrets import CredentialsCipher
from app.core.time import format_peru_time
from app.infrastructure.persistence.models import (
    Alert,
    HealthAssessment,
    MetricSample,
    MonitoredDatabase,
)
from app.services.audit import record_audit

logger = logging.getLogger(__name__)
TELEGRAM_API_BASE = "https://api.telegram.org"


class TelegramBotListener:
    """Escucha comandos de usuarios en Telegram y responde en tiempo real."""

    def __init__(
        self,
        bot_token: str,
        session_factory=SessionLocal,
        *,
        is_global_bot: bool = True,
        cipher: CredentialsCipher | None = None,
    ) -> None:
        self._bot_token = bot_token.strip()
        self._session_factory = session_factory
        self._is_global_bot = is_global_bot
        self._cipher = cipher
        self._last_update_id = 0
        self._is_running = False
        self._thread: threading.Thread | None = None

    def _get_cipher(self) -> CredentialsCipher:
        if self._cipher is None:
            self._cipher = CredentialsCipher()
        return self._cipher

    def _is_database_authorized_for_chat(
        self, db: MonitoredDatabase | None, str_chat_id: str
    ) -> bool:
        if db is None:
            return False
        if not bool(db.telegram_notifications_enabled):
            return False
        if not db.telegram_chat_id or str(db.telegram_chat_id).strip() != str_chat_id:
            return False

        encrypted_token = db.telegram_bot_token_encrypted
        if isinstance(encrypted_token, str) and encrypted_token.strip():
            try:
                decrypted = self._get_cipher().decrypt(encrypted_token).strip()
            except (ValueError, TypeError):
                return False
            return bool(decrypted) and hmac.compare_digest(decrypted, self._bot_token)

        return self._is_global_bot

    def _get_authorized_databases_for_chat(
        self, session: Session, str_chat_id: str
    ) -> list[MonitoredDatabase]:
        """Devuelve las instancias vinculadas al chat y, en el bot global, las del mismo dueño."""
        all_dbs = (
            session.query(MonitoredDatabase)
            .filter(MonitoredDatabase.id.isnot(None))
            .all()
        )
        directly_authorized = [
            d for d in all_dbs if self._is_database_authorized_for_chat(d, str_chat_id)
        ]
        if not directly_authorized:
            return directly_authorized

        authorized_owner_ids = {
            d.owner_id for d in directly_authorized if getattr(d, "owner_id", None) is not None
        }
        if not authorized_owner_ids:
            return directly_authorized

        directly_authorized_ids = {d.id for d in directly_authorized}
        result = list(directly_authorized)
        for db in all_dbs:
            if db.id in directly_authorized_ids:
                continue
            if getattr(db, "owner_id", None) not in authorized_owner_ids:
                continue
            has_other_chat = bool(
                db.telegram_chat_id and str(db.telegram_chat_id).strip() != str_chat_id
            )
            has_custom_token = isinstance(db.telegram_bot_token_encrypted, str) and bool(
                db.telegram_bot_token_encrypted.strip()
            )
            if not has_other_chat and not has_custom_token:
                result.append(db)
        return result

    def start_background(self) -> None:
        """Inicia el escucha interactivo en un hilo en segundo plano."""
        if not self._bot_token:
            logger.info("Telegram Bot Listener omitido: token no configurado.")
            return

        if self._is_running:
            return

        self._is_running = True
        self._thread = threading.Thread(
            target=self._run_loop, daemon=True, name="TelegramBotListener"
        )
        self._thread.start()
        logger.info("Telegram Bot Listener interactivo iniciado en segundo plano.")

    def stop(self) -> None:
        self._is_running = False

    def _run_loop(self) -> None:
        while self._is_running:
            try:
                self.poll_updates()
            except Exception as error:  # noqa: BLE001
                logger.debug("Error transitorio en Telegram polling: %s", error)
            time.sleep(2.0)

    def poll_updates(self) -> None:
        """Obtiene y procesa nuevos mensajes y clics de botones en Telegram."""
        url = f"{TELEGRAM_API_BASE}/bot{self._bot_token}/getUpdates"
        params = {"offset": self._last_update_id + 1, "timeout": 2}

        try:
            with httpx.Client(timeout=5.0) as client:
                res = client.get(url, params=params)
                if res.status_code != 200:
                    return
                data = res.json()
        except Exception:  # noqa: BLE001
            return

        updates = data.get("result", [])
        for update in updates:
            self._last_update_id = max(self._last_update_id, update.get("update_id", 0))

            if "message" in update:
                self._handle_message(update["message"])
            elif "callback_query" in update:
                self._handle_callback_query(update["callback_query"])

    def _send_response(
        self,
        chat_id: int | str,
        text: str,
        reply_markup: dict[str, Any] | None = None,
    ) -> None:
        url = f"{TELEGRAM_API_BASE}/bot{self._bot_token}/sendMessage"
        payload: dict[str, Any] = {
            "chat_id": chat_id,
            "text": text,
            "parse_mode": "HTML",
            "disable_web_page_preview": True,
        }
        if reply_markup is not None:
            payload["reply_markup"] = reply_markup

        try:
            with httpx.Client(timeout=5.0) as client:
                client.post(url, json=payload)
        except Exception as err:  # noqa: BLE001
            logger.warning("Fallo al responder mensaje en Telegram: %s", err)

    def _answer_callback_query(self, callback_query_id: str, text: str) -> None:
        url = f"{TELEGRAM_API_BASE}/bot{self._bot_token}/answerCallbackQuery"
        try:
            with httpx.Client(timeout=5.0) as client:
                client.post(url, json={"callback_query_id": callback_query_id, "text": text})
        except Exception as err:  # noqa: BLE001
            logger.warning("Fallo al responder callback query en Telegram: %s", err)

    def _resolve_actor_user_id(self, session: Session, chat_id: int | str | None) -> UUID | None:
        if chat_id is None:
            return None
        try:
            authorized = self._get_authorized_databases_for_chat(session, str(chat_id).strip())
        except Exception:  # noqa: BLE001
            return None
        owner_ids = {
            db.owner_id for db in authorized if isinstance(getattr(db, "owner_id", None), UUID)
        }
        return next(iter(owner_ids)) if len(owner_ids) == 1 else None

    def _record_command(self, name: str, chat_id: int | str | None = None) -> None:
        with self._session_factory() as session:
            session.info["audit_origin"] = {"channel": "telegram"}
            try:
                actor_user_id = self._resolve_actor_user_id(session, chat_id)
                record_audit(
                    session,
                    actor_user_id=actor_user_id,
                    action="telegram.command",
                    resource_type="command",
                    resource_id=name,
                    result="received",
                )
                session.commit()
            except SQLAlchemyError:
                logger.warning("No se pudo registrar el comando de Telegram.")

    def _handle_message(self, message: dict[str, Any]) -> None:
        text = message.get("text", "").strip()
        chat = message.get("chat", {})
        chat_id = chat.get("id")
        if not chat_id or not text:
            return

        command = text.split()[0].lower()

        if command in {"/start", "/help", "ayuda"}:
            self._record_command("help", chat_id)
            self._cmd_help(chat_id)
        elif command in {"/status", "/estado", "estado"}:
            self._record_command("status", chat_id)
            self._cmd_status(chat_id)
        elif command in {"/alerts", "/alertas", "alertas"}:
            self._record_command("alerts", chat_id)
            self._cmd_alerts(chat_id)
        elif command in {"/ping", "ping"}:
            self._record_command("ping", chat_id)
            self._cmd_ping(chat_id)
        else:
            self._send_response(
                chat_id,
                "🤖 Comando no reconocido. Escribe <b>/status</b> para ver la salud de tus bases de datos o <b>/help</b> para ver comandos disponibles.",
            )

    def _cmd_help(self, chat_id: int | str) -> None:
        help_text = (
            "🤖 <b>DB Health Monitor — Asistente de Operaciones</b>\n\n"
            f"🔑 <b>Tu Telegram Chat ID:</b> <code>{chat_id}</code>\n\n"
            "Comandos disponibles en tiempo real:\n"
            "• <b>/status</b> — Consulta la salud, puntaje y estado de tus bases de datos vinculadas.\n"
            "• <b>/alerts</b> — Lista las alertas críticas o incidentes activos de tus bases de datos.\n"
            "• <b>/ping</b> — Comprueba la latencia del servidor de monitoreo.\n"
            "• <b>/help</b> — Muestra este menú de ayuda.\n\n"
            "<i>💡 Para vincular una base de datos a este chat, abre la plataforma web, ve a 'Configurar Telegram' en tu base de datos y pega tu Chat ID.</i>"
        )
        markup = {
            "inline_keyboard": [
                [
                    {"text": "📊 Ver Mi Estado (/status)", "callback_data": "cmd:status"},
                    {"text": "🚨 Ver Mis Alertas (/alerts)", "callback_data": "cmd:alerts"},
                ],
                [
                    {
                        "text": "🌐 Abrir Dashboard Web",
                        "url": "https://dbhealth.alvarado1.tech",
                    },
                ],
            ]
        }
        self._send_response(chat_id, help_text, reply_markup=markup)

    def _cmd_ping(self, chat_id: int | str) -> None:
        self._send_response(
            chat_id,
            "🏓 <b>PONG!</b>\n\nEl sistema <b>DB Health Monitor</b> está en línea y operando normalmente.",
        )

    def _cmd_status(self, chat_id: int | str) -> None:
        with self._session_factory() as session:
            str_chat_id = str(chat_id).strip()
            user_dbs = self._get_authorized_databases_for_chat(session, str_chat_id)

            if not user_dbs:
                self._send_response(
                    chat_id,
                    "ℹ️ <b>No tienes bases de datos vinculadas a este chat de Telegram.</b>\n\n"
                    f"🔑 Tu Telegram Chat ID es: <code>{chat_id}</code>\n\n"
                    "<b>Para vincular tus bases de datos:</b>\n"
                    "1. Ingresa a la plataforma web con tu cuenta.\n"
                    "2. Entra al detalle de tu base de datos y configura <b>Alertas de Telegram</b>.\n"
                    f"3. Pega tu Chat ID: <code>{chat_id}</code> y activa las notificaciones.\n\n"
                    "Una vez guardado, escribe <b>/status</b> para monitorearlas desde aquí.",
                )
                return

            lines = ["📊 <b>ESTADO DE TUS BASES DE DATOS VINCULADAS:</b>\n"]
            for db in user_dbs:
                last_sample = (
                    session.query(MetricSample)
                    .filter(MetricSample.monitored_database_id == db.id)
                    .order_by(MetricSample.collected_at.desc())
                    .first()
                )

                score = 0
                status_icon = "⚪"
                status_label = "Sin evaluar"

                if last_sample:
                    assessment = (
                        session.query(HealthAssessment)
                        .filter(HealthAssessment.sample_id == last_sample.id)
                        .first()
                    )
                    if assessment:
                        score = assessment.score
                        if assessment.status == "critical":
                            status_icon = "🔴"
                            status_label = "Crítico"
                        elif assessment.status == "warning":
                            status_icon = "🟡"
                            status_label = "Advertencia"
                        elif assessment.status == "healthy":
                            status_icon = "🟢"
                            status_label = "Saludable"

                engine_icon = "🍃" if db.engine_id == "mongodb" else "⚡"
                if not db.is_enabled:
                    status_icon = "⏸️"
                    status_label = "Pausada"
                lines.append(
                    f"{engine_icon} <b>{html.escape(db.name)}</b> ({db.engine_id.upper()})\n"
                    f"   Estado: {status_icon} <b>{score}/100</b> — {status_label}\n"
                )

            lines.append("<i>Actualizado en tiempo real por DB Health Monitor Engine.</i>")
            markup = {
                "inline_keyboard": [
                    [
                        {"text": "🔄 Actualizar", "callback_data": "cmd:status"},
                        {"text": "🚨 Ver Alertas", "callback_data": "cmd:alerts"},
                    ]
                ]
            }
            self._send_response(chat_id, "\n".join(lines), reply_markup=markup)

    def _cmd_alerts(self, chat_id: int | str) -> None:
        with self._session_factory() as session:
            str_chat_id = str(chat_id).strip()
            user_dbs = self._get_authorized_databases_for_chat(session, str_chat_id)

            if not user_dbs:
                self._send_response(
                    chat_id,
                    "ℹ️ <b>No tienes bases de datos vinculadas a este chat.</b>\n\n"
                    f"Tu Chat ID es: <code>{chat_id}</code>. Vincúlalo en la plataforma web para recibir y consultar alertas.",
                )
                return

            user_db_ids = [d.id for d in user_dbs]
            open_alerts = (
                session.query(Alert)
                .filter(Alert.status == "open", Alert.monitored_database_id.in_(user_db_ids))
                .order_by(Alert.created_at.desc())
                .limit(5)
                .all()
            )

            if not open_alerts:
                self._send_response(
                    chat_id,
                    "✅ <b>¡Sin incidentes activos!</b>\n\n"
                    "Todas tus bases de datos vinculadas están funcionando dentro de sus umbrales operativos normales.",
                )
                return

            lines = [f"🚨 <b>ALERTAS ABIERTAS DE TUS BASES DE DATOS ({len(open_alerts)}):</b>\n"]
            for alert in open_alerts:
                severity_icon = "🔴" if alert.severity == "critical" else "🟡"
                db_name = (
                    alert.monitored_database.name if alert.monitored_database else "BD Desconocida"
                )
                lines.append(
                    f"{severity_icon} <b>{html.escape(db_name)}</b>\n"
                    f"   Detalle: {html.escape(alert.message)}\n"
                    f"   Severidad: <code>{alert.severity.upper()}</code>\n"
                )

            lines.append(
                "<i>Puedes reconocerlas desde el panel web o respondiendo con los botones de acción.</i>"
            )
            self._send_response(chat_id, "\n".join(lines))

    def _cmd_database_status(self, chat_id: int | str, db_uuid: UUID) -> None:
        with self._session_factory() as session:
            db = session.query(MonitoredDatabase).filter(MonitoredDatabase.id == db_uuid).first()
            if not self._is_database_authorized_for_chat(db, str(chat_id).strip()):
                self._send_response(
                    chat_id,
                    "🔒 No tienes permiso para consultar esta base de datos o no está vinculada a este chat.",
                )
                return

            last_sample = (
                session.query(MetricSample)
                .filter(MetricSample.monitored_database_id == db.id)
                .order_by(MetricSample.collected_at.desc())
                .first()
            )

            engine_icon = "🍃" if db.engine_id == "mongodb" else "⚡"
            if not last_sample:
                self._send_response(
                    chat_id,
                    f"{engine_icon} <b>{html.escape(db.name)}</b> ({db.engine_id.upper()})\n\n"
                    "ℹ️ Aún no existen muestras recolectadas para esta instancia.",
                )
                return

            assessment = (
                session.query(HealthAssessment)
                .filter(HealthAssessment.sample_id == last_sample.id)
                .first()
            )
            score = assessment.score if assessment else 0
            status_val = assessment.status if assessment else "unknown"
            if status_val == "healthy":
                status_icon, status_label = "🟢", "Saludable"
            elif status_val == "warning":
                status_icon, status_label = "🟡", "Advertencia"
            elif status_val == "critical":
                status_icon, status_label = "🔴", "Crítico"
            else:
                status_icon, status_label = "⚪", "Sin evaluar"

            collected_str = format_peru_time(last_sample.collected_at)
            detail_line = (
                f"\n<b>Motivo:</b> {html.escape(last_sample.error_message)}"
                if not last_sample.collection_succeeded and last_sample.error_message
                else ""
            )
            text = (
                f"{engine_icon} <b>{html.escape(db.name)}</b> ({db.engine_id.upper()})\n\n"
                f"<b>Estado:</b> {status_icon} {status_label}\n"
                f"<b>Puntaje de salud:</b> <b>{score}/100</b>\n"
                f"<b>Última recolección:</b> <code>{collected_str}</code>"
                f"{detail_line}"
            )
            markup = {
                "inline_keyboard": [
                    [
                        {
                            "text": "🌐 Ver Detalle en Web",
                            "url": f"https://dbhealth.alvarado1.tech/databases/{db.id}",
                        },
                        {"text": "🔄 Actualizar", "callback_data": f"status:{db.id}"},
                    ]
                ]
            }
            self._send_response(chat_id, text, reply_markup=markup)

    def _handle_callback_query(self, query: dict[str, Any]) -> None:
        query_id = query.get("id")
        data = query.get("data", "")
        chat = query.get("message", {}).get("chat", {})
        chat_id = chat.get("id")

        if not query_id or not chat_id:
            return

        if data in {"cmd:status", "cmd:alerts"}:
            self._record_command(data[4:], chat_id)
        elif data.startswith(("status:", "ack:")):
            self._record_command(data.split(":", 1)[0], chat_id)
        if data == "cmd:status":
            self._answer_callback_query(query_id, "Consultando estado...")
            self._cmd_status(chat_id)
        elif data.startswith("status:"):
            db_id_str = data[7:]
            try:
                db_uuid = UUID(db_id_str)
            except ValueError:
                self._answer_callback_query(query_id, "Identificador de instancia inválido.")
                return
            self._answer_callback_query(query_id, "Consultando estado...")
            self._cmd_database_status(chat_id, db_uuid)
        elif data == "cmd:alerts":
            self._answer_callback_query(query_id, "Buscando alertas...")
            self._cmd_alerts(chat_id)
        elif data.startswith("ack:"):
            db_id_str = data[4:]
            try:
                db_uuid = UUID(db_id_str)
                with self._session_factory() as session:
                    db = session.query(MonitoredDatabase).filter(MonitoredDatabase.id == db_uuid).first()
                    if not self._is_database_authorized_for_chat(db, str(chat_id).strip()):
                        self._answer_callback_query(
                            query_id,
                            "No tienes permiso para gestionar esta base de datos.",
                        )
                        return

                    alerts = (
                        session.query(Alert)
                        .filter(Alert.monitored_database_id == db_uuid, Alert.status == "open")
                        .all()
                    )
                    count = len(alerts)
                    for a in alerts:
                        a.status = "acknowledged"
                    session.commit()

                self._answer_callback_query(
                    query_id,
                    f"¡{count} alerta(s) reconocida(s) con éxito!",
                )
                self._send_response(
                    chat_id,
                    "✅ <b>Incidente reconocido desde Telegram</b>\n\n"
                    "El DBA ha tomado conocimiento del incidente. Las alertas fueron marcadas como <code>acknowledged</code>.",
                )
            except Exception as err:  # noqa: BLE001
                logger.warning("Fallo al reconocer alertas desde Telegram para %s: %s", db_id_str, err)
                self._answer_callback_query(
                    query_id,
                    "No fue posible reconocer las alertas en este momento.",
                )


class MultiBotTelegramManager:
    """Administra listeners de Telegram para el bot global y bots personalizados guardados en BD."""

    def __init__(
        self,
        global_token: str | None = None,
        session_factory=SessionLocal,
        sync_interval_seconds: float = 10.0,
    ) -> None:
        self._global_token = (global_token or "").strip() or None
        self._session_factory = session_factory
        self._sync_interval_seconds = sync_interval_seconds
        self._listeners: dict[str, TelegramBotListener] = {}
        self._is_running = False
        self._thread: threading.Thread | None = None

    def sync_once(self) -> None:
        from app.core.secrets import CredentialsCipher

        active_tokens: set[str] = set()
        if self._global_token:
            active_tokens.add(self._global_token)

        try:
            cipher = CredentialsCipher()
            with self._session_factory() as session:
                dbs = (
                    session.query(MonitoredDatabase)
                    .filter(
                        MonitoredDatabase.telegram_notifications_enabled.is_(True),
                        MonitoredDatabase.telegram_bot_token_encrypted.isnot(None),
                    )
                    .all()
                )
                for db in dbs:
                    if not db.telegram_bot_token_encrypted:
                        continue
                    try:
                        decrypted = cipher.decrypt(db.telegram_bot_token_encrypted).strip()
                        if decrypted:
                            active_tokens.add(decrypted)
                    except (ValueError, TypeError):
                        continue
        except Exception as err:  # noqa: BLE001
            logger.debug("No fue posible sincronizar tokens personalizados de Telegram: %s", err)

        for token in active_tokens:
            if token not in self._listeners:
                listener = TelegramBotListener(
                    bot_token=token,
                    session_factory=self._session_factory,
                    is_global_bot=(self._global_token is not None and hmac.compare_digest(token, self._global_token)),
                )
                listener.start_background()
                self._listeners[token] = listener

        for removed_token in list(self._listeners.keys()):
            if removed_token not in active_tokens:
                self._listeners.pop(removed_token).stop()

    def start_background(self) -> None:
        if self._is_running:
            return
        self._is_running = True
        self._thread = threading.Thread(
            target=self._run_loop, daemon=True, name="MultiBotTelegramManager"
        )
        self._thread.start()
        logger.info("MultiBotTelegramManager iniciado en segundo plano.")

    def stop(self) -> None:
        self._is_running = False
        for listener in self._listeners.values():
            listener.stop()
        self._listeners.clear()

    def _run_loop(self) -> None:
        while self._is_running:
            self.sync_once()
            time.sleep(self._sync_interval_seconds)
