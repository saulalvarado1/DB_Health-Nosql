"""Collect bounded request metadata for the administrative activity log."""

import logging
from contextlib import contextmanager
from ipaddress import ip_address

from fastapi import Request
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.services.audit import record_audit

logger = logging.getLogger(__name__)

# Successful mutations already record their own domain-specific events.
ACTIONS = {
    "login": "auth.login",
    "login_with_google": "auth.google_login",
    "register": "auth.register",
    "test_database_connection": "database.test_connection",
    "create_monitored_database": "database.create",
    "update_monitored_database": "database.update",
    "delete_monitored_database": "database.delete",
    "test_telegram_notification": "telegram.test",
    "test_github_issue": "github.issue_test",
    "update_threshold_rule": "threshold.update",
    "acknowledge_alert": "alert.acknowledge",
    "collect_metrics_now": "database.collect",
    "list_monitored_databases": "database.list",
    "get_monitored_database": "database.read",
    "list_monitoring_history": "database.history",
    "get_threshold_profile": "threshold.read",
    "list_alerts": "alert.list",
    "export_health_report": "database.export",
    "list_audit_logs": "admin.events",
    "account_activity": "admin.accounts",
    "legacy_activity": "admin.legacy",
}
READS = {"database.list", "database.read", "database.history", "threshold.read", "alert.list"}


def request_origin(request: Request) -> dict[str, str | None]:
    agent = request.headers.get("user-agent", "").lower()[:1024]
    channel = "api"
    if agent.startswith("vscode-dbhealthmonitor/"):
        channel = "vscode"
    elif request.headers.get("x-monitor-client") == "web":
        channel = "web"
    browser = next(
        (
            name
            for token, name in (
                ("edg", "Edge"),
                ("opr/", "Opera"),
                ("firefox/", "Firefox"),
                ("fxios/", "Firefox"),
                ("chrome/", "Chrome"),
                ("crios/", "Chrome"),
                ("safari/", "Safari"),
            )
            if token in agent
        ),
        None,
    )
    device = None
    if "ipad" in agent or "tablet" in agent or ("android" in agent and "mobile" not in agent):
        device = "Tablet"
    elif "mobile" in agent or "iphone" in agent:
        device = "Móvil"
    elif any(token in agent for token in ("windows nt", "macintosh", "x11", "cros")):
        device = "Computadora"
    try:
        address = str(ip_address(request.client.host)) if request.client else None
    except ValueError:
        address = None
    return {"client_ip": address, "browser": browser, "device": device, "channel": channel}


def save_request_event(session: Session, action: str, result: str) -> None:
    try:
        record_audit(
            session,
            actor_user_id=session.info.get("audit_actor"),
            action=action,
            resource_type=action.split(".")[0],
            result=result,
        )
        session.commit()
    except SQLAlchemyError:
        session.rollback()
        logger.warning("No se pudo persistir el evento de acceso.")


@contextmanager
def audit_request(request: Request, session: Session):
    origin = request_origin(request)
    session.info["audit_origin"] = origin
    action = ACTIONS.get(request.scope["route"].name)
    try:
        yield
    except Exception:
        if action:
            session.rollback()
            save_request_event(session, action, "failure")
        raise
    else:
        if action == "database.export" or (action in READS and origin["channel"] != "web"):
            save_request_event(session, action, "success")
