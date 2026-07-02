"""Email service — sends via external HTTP endpoint or SMTP based on configuration.

Priority:
  1. If EMAIL_SERVICE_ENABLED=true and EMAIL_SERVICE_ENDPOINT is set → HTTP endpoint
  2. Else if SMTP_HOST and SMTP_FROM_EMAIL are set → SMTP
  3. Else → raises RuntimeError

Usage:
    from core.services.email import get_email_service
    get_email_service().send(to=["user@example.com"], subject="Hello", html="<p>Hi</p>")
"""

import logging
import smtplib
import ssl
import time
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path
from string import Template

import httpx

from config.settings import get_settings

logger = logging.getLogger(__name__)


def _resolve_html(html: str | None, template_path: str | None, context: dict | None) -> str | None:
    if template_path:
        raw = Path(template_path).read_text(encoding="utf-8")
        return Template(raw).safe_substitute(context or {})
    return html


def _build_mime(settings, to: list[str], subject: str, html: str | None, text: str | None, cc: list[str] | None) -> MIMEMultipart:
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = f"{settings.SMTP_FROM_NAME} <{settings.SMTP_FROM_EMAIL}>" if settings.SMTP_FROM_NAME else settings.SMTP_FROM_EMAIL
    msg["To"] = ", ".join(to)
    if cc:
        msg["Cc"] = ", ".join(cc)
    if text:
        msg.attach(MIMEText(text, "plain", "utf-8"))
    if html:
        msg.attach(MIMEText(html, "html", "utf-8"))
    return msg


def _create_smtp_connection(settings) -> smtplib.SMTP:
    ctx = ssl.create_default_context()
    if settings.SMTP_USE_TLS:
        server = smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT)
        server.ehlo()
        server.starttls(context=ctx)
        server.ehlo()
    else:
        server = smtplib.SMTP_SSL(settings.SMTP_HOST, settings.SMTP_PORT, context=ctx)
    return server


class EmailService:

    def send(
        self,
        to: list[str],
        subject: str,
        html: str | None = None,
        text: str | None = None,
        cc: list[str] | None = None,
        template_path: str | None = None,
        context: dict | None = None,
    ) -> None:
        settings = get_settings()
        resolved_html = _resolve_html(html, template_path, context)
        if settings.EMAIL_SERVICE_ENABLED and settings.EMAIL_SERVICE_ENDPOINT:
            self._send_via_endpoint(settings, to, subject, resolved_html, text, cc)
        else:
            self._send_via_smtp(settings, to, subject, resolved_html, text, cc)

    def _send_via_endpoint(self, settings, to: list[str], subject: str, html: str | None, text: str | None, cc: list[str] | None) -> None:
        payload = {"to": to, "subject": subject, "html": html, "text": text, "cc": cc or []}
        headers = {"X-API-Key": settings.EMAIL_SERVICE_API_KEY, "Content-Type": "application/json"}
        max_retries = settings.EMAIL_SERVICE_MAX_RETRIES

        for attempt in range(1, max_retries + 1):
            try:
                resp = httpx.post(settings.EMAIL_SERVICE_ENDPOINT, json=payload, headers=headers, timeout=15)
                resp.raise_for_status()
                logger.info("Email sent via endpoint — subject: %r to: %s", subject, to)
                return
            except httpx.HTTPError as exc:
                logger.warning("Email endpoint attempt %d/%d failed: %s", attempt, max_retries, exc)
                if attempt < max_retries:
                    time.sleep(settings.EMAIL_SERVICE_RETRY_DELAY_SECONDS)

        raise RuntimeError(f"Failed to send email after {max_retries} attempts")

    def _send_via_smtp(self, settings, to: list[str], subject: str, html: str | None, text: str | None, cc: list[str] | None) -> None:
        if not settings.SMTP_HOST or not settings.SMTP_FROM_EMAIL:
            raise RuntimeError(
                "Email is not configured. Set SMTP_HOST + SMTP_FROM_EMAIL, "
                "or enable EMAIL_SERVICE_ENABLED with an EMAIL_SERVICE_ENDPOINT."
            )
        msg = _build_mime(settings, to, subject, html, text, cc)
        recipients = to + (cc or [])
        try:
            with _create_smtp_connection(settings) as server:
                if settings.SMTP_USERNAME:
                    server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
                server.sendmail(settings.SMTP_FROM_EMAIL, recipients, msg.as_string())
            logger.info("Email sent via SMTP — subject: %r to: %s", subject, recipients)
        except smtplib.SMTPException as exc:
            logger.error("SMTP send failed — subject: %r error: %s", subject, exc)
            raise


_email_service: EmailService | None = None


def get_email_service() -> EmailService:
    global _email_service
    if _email_service is None:
        _email_service = EmailService()
    return _email_service
