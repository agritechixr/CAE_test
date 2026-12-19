"""Emailing contact-form messages to the site's inbox (best effort: the message is already saved)."""
import logging
import smtplib
from email.message import EmailMessage

from app.core.config import Settings

logger = logging.getLogger("app.contact")


def notice(settings: Settings, name: str, phone: str, email: str, message: str, page: str | None) -> EmailMessage | None:
    inbox = settings.contact_inbox or settings.smtp_username
    if not (settings.smtp_host and settings.smtp_from and inbox):
        return None
    msg = EmailMessage()
    msg["Subject"] = f"Website message from {name}"
    msg["From"] = settings.smtp_from
    msg["To"] = inbox
    msg["Reply-To"] = email
    msg.set_content(f"Name: {name}\nMobile: {phone}\nEmail: {email}\nPage: {page or '-'}\n\n{message}\n\n"
                    f"— sent from the contact form of {settings.business_name}. Reply to this email to answer.")
    return msg


def report_notice(settings: Settings, *, student: str, test: str, number: int | None, code: str | None,
                  reason: str, comment: str | None) -> EmailMessage | None:
    """A student reported a mistake in a question: tell the site's inbox so the question can be fixed quickly."""
    inbox = settings.contact_inbox or settings.smtp_username
    if not (settings.smtp_host and settings.smtp_from and inbox):
        return None
    site = settings.site_url.rstrip("/")
    msg = EmailMessage()
    msg["Subject"] = f"Question reported: {test}" + (f", Q.{number}" if number else "")
    msg["From"] = settings.smtp_from
    msg["To"] = inbox
    msg.set_content(f"Student: {student}\nTest: {test}\nQuestion: {number or '-'} ({code or 'no code'})\n"
                    f"Reason: {reason}\nComment: {comment or '-'}\n\nOpen the reports to check it and reply: "
                    f"{site}/admin/reports\n\n— {settings.business_name}")
    return msg


def send_notice(settings: Settings, msg: EmailMessage) -> bool:
    """True when the email was handed to the mail server."""
    try:
        cls = smtplib.SMTP_SSL if settings.smtp_ssl else smtplib.SMTP
        with cls(settings.smtp_host, settings.smtp_port, timeout=20) as smtp:
            if not settings.smtp_ssl:
                smtp.starttls()
            if settings.smtp_username:
                smtp.login(settings.smtp_username, settings.smtp_password)
            smtp.send_message(msg)
    except (OSError, smtplib.SMTPException) as exc:
        logger.error("Email to the site inbox failed: %s", exc)
        return False
    return True
