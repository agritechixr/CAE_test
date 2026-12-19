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

    def dumps(self, user_id: str, session_version: int = 0, via: str | None = None) -> str:
        """`via` records how this login was proved ("email" when the code went to the email the person typed)."""
        data: dict[str, object] = {"uid": user_id, "sv": session_version}
        if via:
            data["via"] = via
        return self._serializer.dumps(data)

    def claims(self, token: str, max_age_seconds: int) -> dict | None:
        """All of a session's details, with `issued` = when it was created (UTC datetime)."""
        try:
            data, issued = self._serializer.loads(token, max_age=max_age_seconds, return_timestamp=True)
        except BadSignature:
            return None
        if not isinstance(data, dict) or not isinstance(data.get("uid"), str):
            return None
        return {**data, "issued": issued}

    def loads(self, token: str, max_age_seconds: int) -> tuple[str, int] | None:
        try:
            data = self._serializer.loads(token, max_age=max_age_seconds)
        except BadSignature:
            return None
        if not isinstance(data, dict) or not isinstance(data.get("uid"), str):
            return None
        return data["uid"], int(data.get("sv", 0))
