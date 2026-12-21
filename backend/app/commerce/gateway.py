"""Payment gateways: Razorpay (real) and a fake one for development.

Razorpay flow (Standard Checkout):
  1. Server creates a Razorpay order for the amount (paise) and gives the browser its id + key id.
  2. The browser opens Razorpay Checkout; on success it receives razorpay_payment_id and
     razorpay_signature = HMAC_SHA256(order_id + "|" + payment_id, key_secret).
  3. Server verifies the signature AND fetches the payment from Razorpay to confirm the amount
     and status before granting access. Webhooks (signed with the webhook secret) confirm the
     same payment if the browser never comes back.
"""
import hashlib
import hmac
import uuid

import httpx

API = "https://api.razorpay.com/v1"


class GatewayError(Exception):
    pass


def hmac_hex(secret: str, message: bytes) -> str:
    return hmac.new(secret.encode(), message, hashlib.sha256).hexdigest()


class RazorpayGateway:
    name = "razorpay"

    def __init__(self, key_id: str, key_secret: str, webhook_secret: str, client: httpx.Client | None = None):
        if not key_id or not key_secret:
            raise GatewayError("Payments are not set up: RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET are missing.")
        self.key_id = key_id
        self.key_secret = key_secret
        self.webhook_secret = webhook_secret
        self.http = client or httpx.Client(timeout=30)

    def _call(self, method: str, path: str, **kw) -> dict:
        try:
            r = self.http.request(method, f"{API}{path}", auth=(self.key_id, self.key_secret), **kw)
        except httpx.HTTPError as exc:
            raise GatewayError("Could not reach Razorpay. Please try again.") from exc
        if r.status_code >= 400:
            detail = ""
            try:
                detail = r.json().get("error", {}).get("description", "")
            except ValueError:
                pass
            raise GatewayError(f"Razorpay error ({r.status_code}){': ' + detail if detail else ''}.")
        return r.json()

    def create_order(self, amount_paise: int, receipt: str, notes: dict) -> str:
        body = {"amount": amount_paise, "currency": "INR", "receipt": receipt[:40], "notes": notes}
        return self._call("POST", "/orders", json=body)["id"]

    def fetch_payment(self, payment_id: str) -> dict:
        return self._call("GET", f"/payments/{payment_id}")

    def capture(self, payment_id: str, amount_paise: int) -> dict:
        return self._call("POST", f"/payments/{payment_id}/capture", json={"amount": amount_paise, "currency": "INR"})

    def checkout_signature_ok(self, order_id: str, payment_id: str, signature: str) -> bool:
        expected = hmac_hex(self.key_secret, f"{order_id}|{payment_id}".encode())
        return hmac.compare_digest(expected, signature or "")

    def webhook_signature_ok(self, body: bytes, signature: str) -> bool:
        if not self.webhook_secret:
            return False
        return hmac.compare_digest(hmac_hex(self.webhook_secret, body), signature or "")


class FakeGateway:
    """Development only: orders are created locally and 'paid' with the Simulate button."""

    name = "fake"
    key_id = "rzp_test_fake"
    SECRET = "fake-development-secret"

    def __init__(self):
        self.payments: dict[str, dict] = {}

    def create_order(self, amount_paise: int, receipt: str, notes: dict) -> str:
        return f"order_fake_{uuid.uuid4().hex[:14]}"

    def pay(self, order_id: str, amount_paise: int) -> tuple[str, str]:
        payment_id = f"pay_fake_{uuid.uuid4().hex[:14]}"
        self.payments[payment_id] = {"id": payment_id, "order_id": order_id, "amount": amount_paise,
                                     "status": "captured", "method": "simulated"}
        return payment_id, hmac_hex(self.SECRET, f"{order_id}|{payment_id}".encode())

    def fetch_payment(self, payment_id: str) -> dict:
        if payment_id not in self.payments:
            raise GatewayError("Unknown payment.")
        return self.payments[payment_id]

    def capture(self, payment_id: str, amount_paise: int) -> dict:
        self.payments[payment_id]["status"] = "captured"
        return self.payments[payment_id]

    def checkout_signature_ok(self, order_id: str, payment_id: str, signature: str) -> bool:
        return hmac.compare_digest(hmac_hex(self.SECRET, f"{order_id}|{payment_id}".encode()), signature or "")

    def webhook_signature_ok(self, body: bytes, signature: str) -> bool:
        return hmac.compare_digest(hmac_hex(self.SECRET, body), signature or "")


class UpiGateway:
    """Manual UPI: no online checkout. Only orders a coupon makes free go through; paid packs are bought by paying
    the owner's UPI ID and sending the reference number (POST /series/{slug}/upi-claim)."""

    name = "upi"
    key_id = None

    def create_order(self, amount_paise, receipt, notes=None):
        raise GatewayError("Online checkout is off: pay by UPI using the QR code on this page.")


_fake = FakeGateway()
_upi = UpiGateway()
_razorpay: dict[tuple[str, str, str], RazorpayGateway] = {}


def from_settings(settings):
    if settings.payments_provider == "razorpay":
        keys = (settings.razorpay_key_id, settings.razorpay_key_secret, settings.razorpay_webhook_secret)
        if keys not in _razorpay:  # one HTTP connection pool per process
            _razorpay[keys] = RazorpayGateway(*keys)
        return _razorpay[keys]
    if settings.payments_provider == "upi":
        return _upi
    if settings.payments_provider == "fake" and settings.is_development:
        return _fake
    raise GatewayError("Payments are not available.")
