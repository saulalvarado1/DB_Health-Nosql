"""Pruebas unitarias para el aislamiento multiusuario del TelegramBotListener."""

from unittest.mock import MagicMock
from uuid import uuid4

from app.infrastructure.persistence.models import Alert, MonitoredDatabase
from app.services.telegram_bot import TelegramBotListener


def test_telegram_bot_help_reveals_user_chat_id() -> None:
    listener = TelegramBotListener(bot_token="test_token")
    mock_send = MagicMock()
    listener._send_response = mock_send  # type: ignore[method-assign]

    listener._cmd_help("123456789")

    mock_send.assert_called_once()
    called_chat_id = mock_send.call_args[0][0]
    called_text = mock_send.call_args[0][1]
    assert called_chat_id == "123456789"
    assert "123456789" in called_text
    assert "Tu Telegram Chat ID" in called_text


def test_telegram_bot_status_isolates_user_databases() -> None:
    listener = TelegramBotListener(bot_token="test_token")
    mock_send = MagicMock()
    listener._send_response = mock_send  # type: ignore[method-assign]

    db_user_1 = MagicMock(spec=MonitoredDatabase)
    db_user_1.id = uuid4()
    db_user_1.name = "MongoDB_User1"
    db_user_1.engine_id = "mongodb"
    db_user_1.telegram_notifications_enabled = True
    db_user_1.telegram_bot_token_encrypted = None
    db_user_1.telegram_chat_id = "111111"

    db_user_2 = MagicMock(spec=MonitoredDatabase)
    db_user_2.id = uuid4()
    db_user_2.name = "Redis_User2"
    db_user_2.engine_id = "redis"
    db_user_2.telegram_notifications_enabled = True
    db_user_2.telegram_bot_token_encrypted = None
    db_user_2.telegram_chat_id = "222222"

    mock_session = MagicMock()
    mock_session.query.return_value.filter.return_value.all.return_value = [
        db_user_1,
        db_user_2,
    ]
    mock_session.query.return_value.filter.return_value.order_by.return_value.first.return_value = (
        None
    )

    listener._session_factory = MagicMock(return_value=mock_session)
    mock_session.__enter__.return_value = mock_session

    # Usuario 1 consulta /status con chat_id 111111
    listener._cmd_status("111111")
    mock_send.assert_called_once()
    status_text_1 = mock_send.call_args[0][1]
    assert "MongoDB_User1" in status_text_1
    assert "Redis_User2" not in status_text_1  # NO debe ver la de User 2

    # Usuario desconocido consulta /status con chat_id 999999
    mock_send.reset_mock()
    listener._cmd_status("999999")
    mock_send.assert_called_once()
    status_text_unknown = mock_send.call_args[0][1]
    assert "MongoDB_User1" not in status_text_unknown
    assert "Redis_User2" not in status_text_unknown
    assert "No tienes bases de datos vinculadas" in status_text_unknown
    assert "999999" in status_text_unknown


def test_telegram_bot_alerts_isolates_user_alerts() -> None:
    listener = TelegramBotListener(bot_token="test_token")
    mock_send = MagicMock()
    listener._send_response = mock_send  # type: ignore[method-assign]

    db_user_1 = MagicMock(spec=MonitoredDatabase)
    db_user_1.id = uuid4()
    db_user_1.name = "MongoDB_User1"
    db_user_1.telegram_notifications_enabled = True
    db_user_1.telegram_bot_token_encrypted = None
    db_user_1.telegram_chat_id = "111111"

    alert_1 = MagicMock(spec=Alert)
    alert_1.severity = "critical"
    alert_1.message = "Alerta crítica de User 1"
    alert_1.monitored_database = db_user_1

    mock_session = MagicMock()
    # Primera query para dbs (filter().all())
    mock_session.query.return_value.filter.return_value.all.return_value = [db_user_1]
    # Segunda query para alerts (filter().order_by().limit().all())
    mock_session.query.return_value.filter.return_value.order_by.return_value.limit.return_value.all.return_value = [
        alert_1
    ]

    listener._session_factory = MagicMock(return_value=mock_session)
    mock_session.__enter__.return_value = mock_session

    listener._cmd_alerts("111111")
    mock_send.assert_called_once()
    alert_text = mock_send.call_args[0][1]
    assert "MongoDB_User1" in alert_text
    assert "Alerta crítica de User 1" in alert_text


def test_telegram_bot_handles_status_callback_query_for_owned_database() -> None:
    from datetime import UTC, datetime

    listener = TelegramBotListener(bot_token="test_token")
    mock_send = MagicMock()
    mock_answer = MagicMock()
    listener._send_response = mock_send  # type: ignore[method-assign]
    listener._answer_callback_query = mock_answer  # type: ignore[method-assign]

    db_id = uuid4()
    db_obj = MagicMock(spec=MonitoredDatabase)
    db_obj.id = db_id
    db_obj.name = "ejemplo redis"
    db_obj.engine_id = "redis"
    db_obj.telegram_notifications_enabled = True
    db_obj.telegram_bot_token_encrypted = None
    db_obj.telegram_chat_id = "1883088968"

    sample_obj = MagicMock()
    sample_obj.id = uuid4()
    sample_obj.collected_at = datetime(2026, 11, 20, 16, 40, tzinfo=UTC)
    sample_obj.collection_succeeded = True
    sample_obj.error_message = None

    assessment_obj = MagicMock()
    assessment_obj.score = 100
    assessment_obj.status = "healthy"

    mock_session = MagicMock()
    mock_session.query.return_value.filter.return_value.first.side_effect = [
        db_obj,
        assessment_obj,
    ]
    mock_session.query.return_value.filter.return_value.order_by.return_value.first.return_value = (
        sample_obj
    )
    listener._session_factory = MagicMock(return_value=mock_session)
    mock_session.__enter__.return_value = mock_session

    listener._handle_callback_query(
        {
            "id": "cb-123",
            "data": f"status:{db_id}",
            "message": {"chat": {"id": 1883088968}},
        }
    )

    mock_answer.assert_called_once_with("cb-123", "Consultando estado...")
    mock_send.assert_called_once()
    reply_text = mock_send.call_args[0][1]
    assert "ejemplo redis" in reply_text
    assert "100/100" in reply_text
    assert "Saludable" in reply_text


def test_telegram_bot_denies_disabled_notifications_and_enforces_bot_token_isolation() -> None:
    from app.core.secrets import CredentialsCipher

    cipher = CredentialsCipher("MDEyMzQ1Njc4OTAxMjM0NTY3ODkwMTIzNDU2Nzg5MDE=")

    db_global = MagicMock(spec=MonitoredDatabase)
    db_global.id = uuid4()
    db_global.name = "GlobalDB"
    db_global.engine_id = "redis"
    db_global.telegram_notifications_enabled = True
    db_global.telegram_bot_token_encrypted = None
    db_global.telegram_chat_id = "111111"

    db_disabled = MagicMock(spec=MonitoredDatabase)
    db_disabled.id = uuid4()
    db_disabled.name = "DisabledDB"
    db_disabled.engine_id = "mongodb"
    db_disabled.telegram_notifications_enabled = False
    db_disabled.telegram_bot_token_encrypted = None
    db_disabled.telegram_chat_id = "111111"

    db_custom_bot = MagicMock(spec=MonitoredDatabase)
    db_custom_bot.id = uuid4()
    db_custom_bot.name = "CustomBotDB"
    db_custom_bot.engine_id = "mongodb"
    db_custom_bot.telegram_notifications_enabled = True
    db_custom_bot.telegram_bot_token_encrypted = cipher.encrypt("custom-bot-token-A")
    db_custom_bot.telegram_chat_id = "111111"

    # Listener de bot personalizado NO debe ver GlobalDB ni DisabledDB
    custom_listener = TelegramBotListener(
        bot_token="custom-bot-token-A",
        is_global_bot=False,
        cipher=cipher,
    )
    assert custom_listener._is_database_authorized_for_chat(db_custom_bot, "111111") is True
    assert custom_listener._is_database_authorized_for_chat(db_global, "111111") is False
    assert custom_listener._is_database_authorized_for_chat(db_disabled, "111111") is False

    # Listener de otro bot personalizado NO debe ver CustomBotDB
    other_listener = TelegramBotListener(
        bot_token="custom-bot-token-B",
        is_global_bot=False,
        cipher=cipher,
    )
    assert other_listener._is_database_authorized_for_chat(db_custom_bot, "111111") is False

    # Listener global solo ve GlobalDB (habilitada sin token propio), no CustomBotDB ni DisabledDB
    global_listener = TelegramBotListener(
        bot_token="global-bot-token",
        is_global_bot=True,
        cipher=cipher,
    )
    assert global_listener._is_database_authorized_for_chat(db_global, "111111") is True
    assert global_listener._is_database_authorized_for_chat(db_custom_bot, "111111") is False
    assert global_listener._is_database_authorized_for_chat(db_disabled, "111111") is False


def test_telegram_bot_ack_callback_hides_internal_exception_details() -> None:
    listener = TelegramBotListener(bot_token="test_token")
    mock_answer = MagicMock()
    listener._answer_callback_query = mock_answer  # type: ignore[method-assign]
    listener._record_command = MagicMock()  # type: ignore[method-assign]

    mock_session = MagicMock()
    mock_session.__enter__.return_value = mock_session
    mock_session.query.side_effect = RuntimeError("internal sqlalchemy secret traceback")
    listener._session_factory = MagicMock(return_value=mock_session)

    listener._handle_callback_query(
        {
            "id": "cb-err",
            "data": f"ack:{uuid4()}",
            "message": {"chat": {"id": 111111}},
        }
    )

    mock_answer.assert_called_once()
    reply = mock_answer.call_args[0][1]
    assert "sqlalchemy" not in reply
    assert "No fue posible reconocer" in reply


def test_telegram_cmd_status_marks_unassessed_database_as_sin_evaluar() -> None:
    listener = TelegramBotListener(bot_token="global_token", is_global_bot=True)
    mock_send = MagicMock()
    listener._send_response = mock_send  # type: ignore[method-assign]

    db = MagicMock()
    db.id = uuid4()
    db.name = "Redis Nuevo"
    db.engine_id = "redis"
    db.is_enabled = True
    db.telegram_notifications_enabled = True
    db.telegram_chat_id = "111111"
    db.telegram_bot_token_encrypted = None

    mock_session = MagicMock()
    mock_session.__enter__.return_value = mock_session

    db_query = MagicMock()
    db_query.filter.return_value.all.return_value = [db]
    sample_query = MagicMock()
    sample_query.filter.return_value.order_by.return_value.first.return_value = None
    mock_session.query.side_effect = [db_query, sample_query]
    listener._session_factory = MagicMock(return_value=mock_session)

    listener._cmd_status(111111)

    mock_send.assert_called_once()
    message_text = mock_send.call_args[0][1]
    assert "Redis Nuevo" in message_text
    assert "Sin evaluar" in message_text
    assert "0/100" in message_text


def test_telegram_cmd_status_shows_paused_database_from_web() -> None:
    listener = TelegramBotListener(bot_token="global_token", is_global_bot=True)
    mock_send = MagicMock()
    listener._send_response = mock_send  # type: ignore[method-assign]

    db = MagicMock()
    db.id = uuid4()
    db.name = "Mongo Pausada"
    db.engine_id = "mongodb"
    db.is_enabled = False
    db.telegram_notifications_enabled = True
    db.telegram_chat_id = "111111"
    db.telegram_bot_token_encrypted = None

    mock_session = MagicMock()
    mock_session.__enter__.return_value = mock_session

    db_query = MagicMock()
    db_query.filter.return_value.all.return_value = [db]
    sample_query = MagicMock()
    sample_query.filter.return_value.order_by.return_value.first.return_value = None
    mock_session.query.side_effect = [db_query, sample_query]
    listener._session_factory = MagicMock(return_value=mock_session)

    listener._cmd_status(111111)

    mock_send.assert_called_once()
    message_text = mock_send.call_args[0][1]
    assert "Mongo Pausada" in message_text
    assert "Pausada" in message_text


def test_telegram_cmd_status_shows_all_databases_of_linked_owner_only() -> None:
    listener = TelegramBotListener(bot_token="global_token", is_global_bot=True)
    mock_send = MagicMock()
    listener._send_response = mock_send  # type: ignore[method-assign]

    owner_a = uuid4()
    owner_b = uuid4()

    db_linked = MagicMock(spec=MonitoredDatabase)
    db_linked.id = uuid4()
    db_linked.owner_id = owner_a
    db_linked.name = "ejemplo redis"
    db_linked.engine_id = "redis"
    db_linked.is_enabled = True
    db_linked.telegram_notifications_enabled = True
    db_linked.telegram_chat_id = "1883088968"
    db_linked.telegram_bot_token_encrypted = None

    db_unlinked_same_owner = MagicMock(spec=MonitoredDatabase)
    db_unlinked_same_owner.id = uuid4()
    db_unlinked_same_owner.owner_id = owner_a
    db_unlinked_same_owner.name = "prueba mongo"
    db_unlinked_same_owner.engine_id = "mongodb"
    db_unlinked_same_owner.is_enabled = True
    db_unlinked_same_owner.telegram_notifications_enabled = False
    db_unlinked_same_owner.telegram_chat_id = None
    db_unlinked_same_owner.telegram_bot_token_encrypted = None

    db_other_owner = MagicMock(spec=MonitoredDatabase)
    db_other_owner.id = uuid4()
    db_other_owner.owner_id = owner_b
    db_other_owner.name = "mongo ajeno"
    db_other_owner.engine_id = "mongodb"
    db_other_owner.is_enabled = True
    db_other_owner.telegram_notifications_enabled = False
    db_other_owner.telegram_chat_id = None
    db_other_owner.telegram_bot_token_encrypted = None

    mock_session = MagicMock()
    mock_session.__enter__.return_value = mock_session

    db_query = MagicMock()
    db_query.filter.return_value.all.return_value = [
        db_linked,
        db_unlinked_same_owner,
        db_other_owner,
    ]
    sample_query = MagicMock()
    sample_query.filter.return_value.order_by.return_value.first.return_value = None
    mock_session.query.side_effect = [db_query, sample_query, sample_query]
    listener._session_factory = MagicMock(return_value=mock_session)

    listener._cmd_status(1883088968)

    mock_send.assert_called_once()
    message_text = mock_send.call_args[0][1]
    assert "ejemplo redis" in message_text
    assert "prueba mongo" in message_text
    assert "mongo ajeno" not in message_text


def test_telegram_cmd_status_shows_all_owned_dbs_even_when_token_stored_on_one_db() -> None:
    from app.core.secrets import CredentialsCipher

    cipher = CredentialsCipher("MDEyMzQ1Njc4OTAxMjM0NTY3ODkwMTIzNDU2Nzg5MDE=")
    listener = TelegramBotListener(
        bot_token="custom-or-db-token", is_global_bot=False, cipher=cipher
    )
    mock_send = MagicMock()
    listener._send_response = mock_send  # type: ignore[method-assign]

    owner_a = uuid4()

    db_linked = MagicMock(spec=MonitoredDatabase)
    db_linked.id = uuid4()
    db_linked.owner_id = owner_a
    db_linked.name = "ejemplo redis"
    db_linked.engine_id = "redis"
    db_linked.is_enabled = True
    db_linked.telegram_notifications_enabled = True
    db_linked.telegram_chat_id = "1883088968"
    db_linked.telegram_bot_token_encrypted = cipher.encrypt("custom-or-db-token")

    db_other_owned = MagicMock(spec=MonitoredDatabase)
    db_other_owned.id = uuid4()
    db_other_owned.owner_id = owner_a
    db_other_owned.name = "prueba mongo"
    db_other_owned.engine_id = "mongodb"
    db_other_owned.is_enabled = True
    db_other_owned.telegram_notifications_enabled = False
    db_other_owned.telegram_chat_id = None
    db_other_owned.telegram_bot_token_encrypted = None

    mock_session = MagicMock()
    mock_session.__enter__.return_value = mock_session

    db_query = MagicMock()
    db_query.filter.return_value.all.return_value = [db_linked, db_other_owned]
    sample_query = MagicMock()
    sample_query.filter.return_value.order_by.return_value.first.return_value = None
    mock_session.query.side_effect = [db_query, sample_query, sample_query]
    listener._session_factory = MagicMock(return_value=mock_session)

    listener._cmd_status(1883088968)

    mock_send.assert_called_once()
    message_text = mock_send.call_args[0][1]
    assert "ejemplo redis" in message_text
    assert "prueba mongo" in message_text


def test_telegram_record_command_resolves_linked_owner_user_id() -> None:
    listener = TelegramBotListener(bot_token="global_token", is_global_bot=True)
    owner_id = uuid4()

    db = MagicMock(spec=MonitoredDatabase)
    db.id = uuid4()
    db.owner_id = owner_id
    db.telegram_notifications_enabled = True
    db.telegram_chat_id = "1883088968"
    db.telegram_bot_token_encrypted = None

    mock_session = MagicMock()
    mock_session.__enter__.return_value = mock_session
    mock_session.query.return_value.filter.return_value.all.return_value = [db]
    listener._session_factory = MagicMock(return_value=mock_session)

    listener._record_command("status", 1883088968)

    mock_session.add.assert_called_once()
    audit_entry = mock_session.add.call_args[0][0]
    assert audit_entry.actor_user_id == owner_id
    assert audit_entry.action == "telegram.command"
    assert audit_entry.resource_id == "status"
