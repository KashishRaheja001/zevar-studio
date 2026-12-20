"""Send plain-text email through any SMTP server (Gmail with an app password works). Never raises into a request."""
from __future__ import annotations

import logging
import smtplib
import threading
from email.message import EmailMessage

from .config import settings

log = logging.getLogger("mailer")


def enabled() -> bool:
    return bool(settings.smtp_host and settings.smtp_from)


def _deliver(to: str, subject: str, body: str) -> None:
    msg = EmailMessage()
    msg["From"] = f"{settings.brand_name} <{settings.smtp_from}>"
    msg["To"] = to
    msg["Subject"] = subject
    msg.set_content(body)
    try:
        if settings.smtp_port == 465:
            server = smtplib.SMTP_SSL(settings.smtp_host, settings.smtp_port, timeout=20)
        else:
            server = smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=20)
            server.starttls()
        with server:
            if settings.smtp_user:
                server.login(settings.smtp_user, settings.smtp_password)
            server.send_message(msg)
    except Exception as exc:  # noqa: BLE001 - mail trouble must not break sign-in flows
        log.warning("could not send email (%s)", type(exc).__name__)


def send(to: str, subject: str, body: str) -> bool:
    """Queue an email in the background. Returns False when SMTP is not configured."""
    if not enabled():
        return False
    threading.Thread(target=_deliver, args=(to, subject, body), daemon=True).start()
    return True
