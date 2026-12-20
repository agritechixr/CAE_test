"""Make the VAPID key pair for notifications: python -m app.push.keys (writes the private key file once)."""
from pathlib import Path

from app.core.config import get_settings


def main() -> None:
    from py_vapid import Vapid01

    path = Path(get_settings().vapid_private_key_file)
    if path.exists():
        print(f"{path} already exists: keeping it (a new key would cancel every subscription).")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    vapid = Vapid01()
    vapid.generate_keys()
    vapid.save_key(str(path))
    path.chmod(0o600)
    print(f"Wrote {path}.")


if __name__ == "__main__":
    main()
