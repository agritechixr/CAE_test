"""Password hashing (Argon2id) and signed session cookies."""
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from itsdangerous import BadSignature, URLSafeTimedSerializer

SESSION_COOKIE = "session"

_hasher = PasswordHasher()  # Argon2id with the library's recommended parameters


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    try:
        return _hasher.verify(password_hash, password)
    except VerificationError:
        return False


class SessionSigner:
    def __init__(self, secret: str):
        self._serializer = URLSafeTimedSerializer(secret, salt="session")

    def dumps(self, user_id: str) -> str:
        return self._serializer.dumps({"uid": user_id})

    def loads(self, token: str, max_age_seconds: int) -> str | None:
        try:
            data = self._serializer.loads(token, max_age=max_age_seconds)
        except BadSignature:
            return None
        return data.get("uid") if isinstance(data, dict) else None
