"""Generate a JWT for the admin panel API.

Usage:
  poetry run python -m scripts.create_admin <username>
"""
from __future__ import annotations

import sys

from app.core.security import create_access_token


def main() -> None:
    username = sys.argv[1] if len(sys.argv) > 1 else "admin"
    token = create_access_token(subject=username)
    print(f"Bearer {token}")


if __name__ == "__main__":
    main()
