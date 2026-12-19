"""Sending OTPs.

* console: prints the OTP to the server log (development only).
* email:   sends it by email over SMTP (any provider: Gmail/Google Workspace app password,
           Zoho, Amazon SES, Brevo...). Students who log in with their mobile number get
           the OTP at their registered email until an SMS provider is added.
* gmail:   sends it through the Gmail API as one Gmail account, connected once with
           `python -m app.gmail_auth` (permission to send only; no password is stored).
"""
import base64
import json
import logging
import smtplib
import threading
import time
from pathlib import Path
from email.message import EmailMessage
from typing import Protocol

import httpx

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


def otp_message(sender: str, app_name: str, destination: str, code: str) -> EmailMessage:
    msg = EmailMessage()
    msg["Subject"] = f"{code} is your {app_name} code"
    msg["From"] = sender
    msg["To"] = destination
    msg.set_content(f"Your one-time code is {code}.\n\nIt is valid for 5 minutes. "
                    "If you did not ask for it, ignore this email: nobody can sign in without the code.\n\n"
                    f"— {app_name}")
    return msg


class SmtpOtpSender:
    channels = {"email"}

    def __init__(self, host: str, port: int, username: str, password: str, sender: str, app_name: str,
                 use_ssl: bool = False, timeout: float = 20):
        if not (host and sender):
            raise ValueError("OTP_DELIVERY=email needs SMTP_HOST and SMTP_FROM.")
        self.host, self.port, self.username, self.password = host, port, username, password
        self.sender, self.app_name, self.use_ssl, self.timeout = sender, app_name, use_ssl, timeout

    def message(self, destination: str, code: str) -> EmailMessage:
        return otp_message(self.sender, self.app_name, destination, code)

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


GMAIL_SEND = "https://gmail.googleapis.com/gmail/v1/users/me/messages/send"
GOOGLE_TOKEN = "https://oauth2.googleapis.com/token"


class GmailOtpSender:
    """Sends through the Gmail API with the refresh token saved by `python -m app.gmail_auth`."""

    channels = {"email"}

    def __init__(self, token_file: str, sender: str, app_name: str, client: httpx.Client | None = None):
        if not sender:
            raise ValueError("OTP_DELIVERY=gmail needs GMAIL_FROM.")
        self.token_file, self.sender, self.app_name = Path(token_file), sender, app_name
        self.http = client or httpx.Client(timeout=httpx.Timeout(20, connect=10))
        self._access: tuple[str, float] | None = None
        self._lock = threading.Lock()

    def _token(self) -> str:
        with self._lock:
            if self._access and self._access[1] > time.time() + 60:
                return self._access[0]
            creds = json.loads(self.token_file.read_text())
            r = self.http.post(GOOGLE_TOKEN, data={
                "grant_type": "refresh_token", "refresh_token": creds["refresh_token"],
                "client_id": creds["client_id"], "client_secret": creds["client_secret"]})
            if r.status_code != 200:
                raise OtpDeliveryError(f"Google refused the saved Gmail login (HTTP {r.status_code}).")
            body = r.json()
            self._access = (body["access_token"], time.time() + int(body.get("expires_in", 3600)))
            return self._access[0]

    def send(self, channel: str, destination: str, code: str) -> None:
        raw = base64.urlsafe_b64encode(otp_message(self.sender, self.app_name, destination, code).as_bytes()).decode()
        try:
            r = self.http.post(GMAIL_SEND, json={"raw": raw}, headers={"authorization": f"Bearer {self._token()}"})
            if r.status_code == 401:  # token revoked or expired early: try once with a fresh one
                self._access = None
                r = self.http.post(GMAIL_SEND, json={"raw": raw}, headers={"authorization": f"Bearer {self._token()}"})
            if r.status_code >= 300:
                raise OtpDeliveryError(f"Gmail refused the message (HTTP {r.status_code}).")
        except (OSError, ValueError, KeyError, httpx.HTTPError, OtpDeliveryError) as exc:
            logger.error("OTP email to %s failed: %s", destination.split("@")[-1], exc)
            raise OtpDeliveryError("Could not send the OTP email. Please try again in a minute.") from exc


def build_sender(kind: str, settings=None) -> OtpSender:
    if kind == "console":
        return ConsoleOtpSender()
    if kind == "email":
        s = settings
        return SmtpOtpSender(s.smtp_host, s.smtp_port, s.smtp_username, s.smtp_password, s.smtp_from,
                             s.business_name, use_ssl=s.smtp_ssl)
    if kind == "gmail":
        s = settings
        return GmailOtpSender(s.gmail_token_file, s.gmail_from, s.business_name)
    raise ValueError(f"Unknown OTP_DELIVERY {kind!r}: use console (development), email or gmail")
