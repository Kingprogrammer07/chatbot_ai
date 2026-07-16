"""Generate a Fernet key for encrypting external_api_configs.auth_value.

Paste the output into FERNET_KEY in .env.
"""
from __future__ import annotations

from cryptography.fernet import Fernet


def main() -> None:
    print(Fernet.generate_key().decode())


if __name__ == "__main__":
    main()
