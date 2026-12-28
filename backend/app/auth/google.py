"""Continue with Google: checks the ID token the Google button gives the browser.

Only the public client ID is needed (GOOGLE_CLIENT_ID in backend/.env; blank = the button is not shown). There is no
client secret and nothing of the student's Google account is kept except the name and email address.
"""
import logging
from dataclasses import dataclass
from functools import lru_cache

import jwt

from app.auth.validation import normalize_email

logger = logging.getLogger("app.auth.google")

KEYS_URL = "https://www.googleapis.com/oauth2/v3/certs"
ISSUERS = ("accounts.google.com", "https://accounts.google.com")


class GoogleError(Exception):
    """The token cannot be trusted, or this email cannot log in this way. The text is shown to the student."""


class GoogleUnavailable(Exception):
    """Google's public keys could not be read just now."""


@dataclass(frozen=True)
class GoogleUser:
    email: str
    name: str


@lru_cache
def _keys() -> jwt.PyJWKClient:
    return jwt.PyJWKClient(KEYS_URL, cache_keys=True, lifespan=3600, timeout=10)


class GoogleVerifier:
    def __init__(self, client_id: str, key_for=None):
        self.client_id = client_id
        self._key_for = key_for or (lambda token: _keys().get_signing_key_from_jwt(token).key)

    def verify(self, credential: str) -> GoogleUser:
        try:
            claims = jwt.decode(credential, self._key_for(credential), algorithms=["RS256"], audience=self.client_id,
                                issuer=ISSUERS, leeway=30, options={"require": ["exp", "iat", "aud", "iss", "sub"]})
        except jwt.PyJWKClientConnectionError as e:
            logger.error("Google's public keys could not be read: %s", e)
            raise GoogleUnavailable from e
        except jwt.PyJWTError as e:
            raise GoogleError("Google login did not work. Please try again, or use the email code.") from e
        try:
            email = normalize_email(str(claims.get("email") or ""))
        except ValueError:
            email = ""
        # Google vouches for the present owner of an address only for Gmail and Google Workspace. Another address was
        # checked once, maybe years ago, and must not open the account that uses it here.
        ours = email.endswith("@gmail.com") or claims.get("hd")
        if not email or claims.get("email_verified") is not True or not ours:
            raise GoogleError("This Google account does not use a Gmail address. Please use the email code instead.")
        return GoogleUser(email=email, name=str(claims.get("name") or "").strip())
