# ===== Yeh file kya karti hai =====
# Email bhejna (abhi sirf password reset link ke liye).
# EMAIL_PROVIDER se decide hota hai kaise:
#   console = link log me print hota hai (development, koi mail server nahi chahiye; production me band)
#   memory  = tests ke liye: email `outbox` list me jaata hai
#   smtp    = SMTP server (Gmail app password, Brevo SMTP, SES SMTP ...)
#   brevo / resend = HTTP API (Render free plan pe SMTP ports band hain, isliye yeh better)
#   none    = email band (admin console se reset link banta hai)

"""Outgoing email: password reset links."""

import logging
import smtplib
from email.message import EmailMessage
from email.utils import parseaddr

import httpx

from app.core.config import settings

logger = logging.getLogger("prepforge.email")

# Tests read sent emails from here (EMAIL_PROVIDER=memory).
outbox: list[dict] = []


class EmailUnavailable(RuntimeError):
    """Email is not configured, or the provider refused the message."""


def _send_smtp(to: str, subject: str, text: str) -> None:
    msg = EmailMessage()
    msg["From"] = settings.email_from
    msg["To"] = to
    msg["Subject"] = subject
    msg.set_content(text)
    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=15) as smtp:
        smtp.starttls()
        if settings.smtp_user:
            smtp.login(settings.smtp_user, settings.smtp_password)
        smtp.send_message(msg)


def _send_brevo(to: str, subject: str, text: str) -> None:
    name, address = parseaddr(settings.email_from)
    r = httpx.post(
        "https://api.brevo.com/v3/smtp/email",
        headers={"api-key": settings.email_api_key, "accept": "application/json"},
        json={
            "sender": {"email": address, **({"name": name} if name else {})},
            "to": [{"email": to}],
            "subject": subject,
            "textContent": text,
        },
        timeout=15,
    )
    r.raise_for_status()


def _send_resend(to: str, subject: str, text: str) -> None:
    r = httpx.post(
        "https://api.resend.com/emails",
        headers={"Authorization": f"Bearer {settings.email_api_key}"},
        json={"from": settings.email_from, "to": [to], "subject": subject, "text": text},
        timeout=15,
    )
    r.raise_for_status()


_SENDERS = {"smtp": _send_smtp, "brevo": _send_brevo, "resend": _send_resend}


def email_enabled() -> bool:
    """True when this server can actually deliver a reset link to the user."""
    provider = settings.email_provider
    if provider in ("memory",):
        return True
    if provider == "console":
        return not settings.is_production  # dev: the link is printed in the API log
    if provider in ("brevo", "resend"):
        return bool(settings.email_api_key and settings.email_from)
    if provider == "smtp":
        return bool(settings.smtp_host and settings.email_from)
    return False


def send_email(to: str, subject: str, text: str) -> None:
    if not email_enabled():
        raise EmailUnavailable("Email sending is not configured")
    provider = settings.email_provider
    if provider == "memory":
        outbox.append({"to": to, "subject": subject, "text": text})
        return
    if provider == "console":
        logger.warning("DEV EMAIL (not really sent) to %s: %s\n%s", to, subject, text)
        return
    try:
        _SENDERS[provider](to, subject, text)
    except (OSError, smtplib.SMTPException, httpx.HTTPError) as exc:
        logger.error("email_send_failed", extra={"provider": provider, "error_type": type(exc).__name__})
        raise EmailUnavailable("Could not send the email") from exc


def send_password_reset(to: str, name: str, link: str) -> None:
    minutes = settings.password_reset_minutes
    first = (name or "").split(" ")[0] or "there"
    send_email(
        to,
        f"Reset your {settings.app_name} password",
        f"Hi {first},\n\n"
        f"Someone asked to reset the password for your {settings.app_name} account. "
        f"Open this link to choose a new password:\n\n{link}\n\n"
        f"The link works once and expires in {minutes} minutes. "
        "If you didn't ask for this, you can ignore this email - your password stays the same.",
    )
