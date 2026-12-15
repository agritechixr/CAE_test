"""Sending OTPs. Only the development 'console' sender exists so far."""
import logging
from typing import Protocol

logger = logging.getLogger("app.auth.otp")


class OtpSender(Protocol):
    def send(self, channel: str, destination: str, code: str) -> None: ...


class ConsoleOtpSender:
    """Prints the OTP to the server log. Development only: never use in production."""

    def send(self, channel: str, destination: str, code: str) -> None:
        logger.warning("DEV OTP for %s %s: %s", channel, destination, code)


def build_sender(kind: str) -> OtpSender:
    if kind == "console":
        return ConsoleOtpSender()
    raise ValueError(f"Unknown OTP_DELIVERY {kind!r}: add an SMS/email sender in app/auth/delivery.py")
