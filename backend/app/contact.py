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


def send_notice(settings: Settings, msg: EmailMessage) -> None:
    try:
        cls = smtplib.SMTP_SSL if settings.smtp_ssl else smtplib.SMTP
        with cls(settings.smtp_host, settings.smtp_port, timeout=20) as smtp:
            if not settings.smtp_ssl:
                smtp.starttls()
            if settings.smtp_username:
                smtp.login(settings.smtp_username, settings.smtp_password)
            smtp.send_message(msg)
    except (OSError, smtplib.SMTPException) as exc:
        logger.error("Contact-form email failed (message is saved): %s", exc)
