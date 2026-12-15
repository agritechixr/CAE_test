"""Sending OTPs.

* console: prints the OTP to the server log (development only).
* email:   sends it by email over SMTP (any provider: Gmail/Google Workspace app password,
           Zoho, Amazon SES, Brevo...). Students who log in with their mobile number get
           the OTP at their registered email until an SMS provider is added.
"""
import logging
import smtplib
from email.message import EmailMessage
from typing import Protocol

logger = logging.getLogger("app.auth.otp")


class OtpSender(Protocol):
    channels: set[str]

    def send(self, channel: str, destination: str, code: str) -> None: ...


class ConsoleOtpSender:
    """Prints the OTP to the server log. Development only: never use in production."""

    channels = {"email", "phone"}

    def send(self, channel: str, destination: str, code: str) -> None:
        logger.warning("DEV OTP for %s %s: %s", channel, destination, code)


class OtpDeliveryError(Exception):
    pass


class SmtpOtpSender:
    channels = {"email"}

    def __init__(self, host: str, port: int, username: str, password: str, sender: str, app_name: str,
                 use_ssl: bool = False, timeout: float = 20):
        if not (host and sender):
            raise ValueError("OTP_DELIVERY=email needs SMTP_HOST and SMTP_FROM.")
        self.host, self.port, self.username, self.password = host, port, username, password
        self.sender, self.app_name, self.use_ssl, self.timeout = sender, app_name, use_ssl, timeout

    def message(self, destination: str, code: str) -> EmailMessage:
        msg = EmailMessage()
        msg["Subject"] = f"{code} is your {self.app_name} code"
        msg["From"] = self.sender
        msg["To"] = destination
        msg.set_content(f"Your one-time code is {code}.\n\nIt is valid for 5 minutes. "
                        "If you did not ask for it, ignore this email: nobody can sign in without the code.\n\n"
                        f"— {self.app_name}")
        return msg

    def send(self, channel: str, destination: str, code: str) -> None:
        msg = self.message(destination, code)
        try:
            cls = smtplib.SMTP_SSL if self.use_ssl else smtplib.SMTP
            with cls(self.host, self.port, timeout=self.timeout) as smtp:
                if not self.use_ssl:
                    smtp.starttls()
                if self.username:
                    smtp.login(self.username, self.password)
                smtp.send_message(msg)
        except (OSError, smtplib.SMTPException) as exc:
            logger.error("OTP email to %s failed: %s", destination.split("@")[-1], exc)
            raise OtpDeliveryError("Could not send the OTP email. Please try again in a minute.") from exc


def build_sender(kind: str, settings=None) -> OtpSender:
    if kind == "console":
        return ConsoleOtpSender()
    if kind == "email":
        s = settings
        return SmtpOtpSender(s.smtp_host, s.smtp_port, s.smtp_username, s.smtp_password, s.smtp_from,
                             s.business_name, use_ssl=s.smtp_ssl)
    raise ValueError(f"Unknown OTP_DELIVERY {kind!r}: use console (development) or email")
