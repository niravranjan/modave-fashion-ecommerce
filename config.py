"""Application configuration loader for MODAVÉ."""

from __future__ import annotations

import os
import secrets
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


def _load_dotenv(dotenv_path: Path) -> None:
    """Load key=value pairs from a .env file into os.environ if not already set."""
    if not dotenv_path.exists():
        return
    for raw_line in dotenv_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


_load_dotenv(BASE_DIR / ".env")


class Config:
    """Centralized runtime settings read from environment variables."""

    FLASK_ENV: str = os.environ.get("FLASK_ENV", "development")
    PORT: int = int(os.environ.get("PORT", "5050"))
    SECRET_KEY: str = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
    DATABASE_PATH: str = os.environ.get("DATABASE_PATH", str(BASE_DIR / "modave.db"))
    SESSION_TTL_DAYS: int = int(os.environ.get("SESSION_TTL_DAYS", "7"))
    FREE_SHIPPING_THRESHOLD: int = int(os.environ.get("FREE_SHIPPING_THRESHOLD", "1999"))
    STANDARD_SHIPPING_FEE: int = int(os.environ.get("STANDARD_SHIPPING_FEE", "99"))
