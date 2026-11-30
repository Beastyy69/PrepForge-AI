# ===== Yeh file kya karti hai =====
# Email bhejna (abhi sirf verification code ke liye).
# EMAIL_PROVIDER se decide hota hai kaise:
#   console = code log me print hota hai (development, koi mail server nahi chahiye)
#   memory  = tests ke liye: email `outbox` list me jaata hai
#   smtp    = SMTP server (Gmail app password, Brevo SMTP, SES SMTP ...)
#   brevo / resend = HTTP API (Render free plan pe SMTP ports band hain, isliye yeh better)

"""Outgoing email: verification codes."""

import logging
import smtplib
from email.message import EmailMessage
from email.utils import parseaddr

import httpx

from app.core.config import settings
from app.core.errors import AppError

logger = logging.getLogger("prepforge.email")

# Tests read sent emails from here (EMAIL_PROVIDER=memory).
outbox: list[dict] = []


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


def send_email(to: str, subject: str, text: str) -> None:
    provider = settings.email_provider
    if provider == "memory":
        outbox.append({"to": to, "subject": subject, "text": text})
        return
    if provider == "console":
        if settings.is_production:
            # Production me code log me chhapna = koi bhi verify kar sakta hai. Band.
            logger.error("EMAIL_PROVIDER=console is not allowed in production")
            raise AppError(503, "email_unavailable", "Email sending is not configured")
        # Subject me code hai, to terminal me seedha dikh jaata hai.
        logger.warning("DEV EMAIL (not really sent): %s", subject, extra={"to": to})
        return
    sender = _SENDERS.get(provider)
    if sender is None:
        raise AppError(503, "email_unavailable", "Email sending is not configured")
    try:
        sender(to, subject, text)
    except (OSError, smtplib.SMTPException, httpx.HTTPError) as exc:
        logger.error("email_send_failed", extra={"provider": provider, "error_type": type(exc).__name__})
        raise AppError(503, "email_unavailable", "Could not send the email. Please try again shortly.")


def send_verification_code(to: str, code: str) -> None:
    minutes = settings.email_code_minutes
    send_email(
        to,
        f"{code} is your {settings.app_name} verification code",
        f"Your {settings.app_name} verification code is: {code}\n\n"
        f"It expires in {minutes} minutes. If you did not create an account, you can ignore this email.",
    )
