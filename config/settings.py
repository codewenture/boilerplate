"""Application settings — loaded from environment variables / .env file."""

import logging
import os
from functools import lru_cache

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

logger = logging.getLogger(__name__)

# Respect ENV_FILE if set (e.g. make docker-prod sets ENV_FILE=.env.prod).
# Falls back to .env.local for local dev, then bare .env as a last resort.
_ENV_FILE = os.getenv("ENV_FILE") or (".env.local" if os.path.exists(".env.local") else ".env")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=_ENV_FILE,
        case_sensitive=True,
        extra="ignore",
    )

    # ── Application ───────────────────────────────────────────────────────
    APP_TITLE: str = "Python Backend Boilerplate"
    APP_VERSION: str = "1.0.0"
    APP_ENV: str = "test"       # "test" | "prod"
    DEBUG: bool = False
    TIMEZONE: str = "UTC"

    # ── Security ──────────────────────────────────────────────────────────
    JWT_SECRET_KEY: str = ""
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480  # 8 hours

    # Fernet key for reversible encryption (API keys, credentials — not passwords).
    # Generate: python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
    ENCRYPTION_KEY: str = ""

    # Optional service-to-service API key (plain text; leave empty to disable)
    API_KEY: str = ""

    # ── CORS ──────────────────────────────────────────────────────────────
    # Comma-separated list of allowed origins; empty string allows all
    ALLOWED_ORIGINS: str = ""

    # ── File storage ──────────────────────────────────────────────────────
    LOCAL_UPLOADS_DIR: str = "uploads"
    EXTERNAL_STORAGE_DIR: str = ""
    DATA_DIR: str = "data"

    # ── Email — SMTP ──────────────────────────────────────────────────────
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USERNAME: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM_EMAIL: str = ""
    SMTP_FROM_NAME: str = ""
    SMTP_USE_TLS: bool = True   # True = STARTTLS (port 587); False = SSL (port 465)

    # ── Email — external service ──────────────────────────────────────────
    # When enabled, outbound emails POST to EMAIL_SERVICE_ENDPOINT instead of SMTP.
    EMAIL_SERVICE_ENABLED: bool = False
    EMAIL_SERVICE_ENDPOINT: str = ""
    EMAIL_SERVICE_API_KEY: str = ""
    EMAIL_SERVICE_MAX_RETRIES: int = 3
    EMAIL_SERVICE_RETRY_DELAY_SECONDS: int = 10

    # ── Dev / seeding ─────────────────────────────────────────────────────
    DEFAULT_USER_PASSWORD: str = "changeme"
    DEV_SECRET: str = ""        # Required header for dev-only routes; empty = routes disabled

    # ── Computed ──────────────────────────────────────────────────────────

    @property
    def allowed_origins_list(self) -> list[str]:
        if not self.ALLOWED_ORIGINS:
            return []
        return [o.strip() for o in self.ALLOWED_ORIGINS.split(",") if o.strip()]

    # ── Validation ────────────────────────────────────────────────────────

    @model_validator(mode="after")
    def _validate_required(self) -> "Settings":
        required = {
            "JWT_SECRET_KEY": self.JWT_SECRET_KEY,
            # "SOME_OTHER_KEY": self.SOME_OTHER_KEY,
        }
        missing = [name for name, val in required.items() if not val]
        if missing:
            raise ValueError(f"Required settings missing: {', '.join(missing)}. Set via environment variable or .env file.")
        return self


@lru_cache()
def get_settings() -> Settings:
    return Settings()
