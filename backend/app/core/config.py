import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]

class Settings:
    APP_NAME = "ABOALI SOCIAL AI"
    APP_VERSION = "2.0.0"
    ENVIRONMENT = os.getenv("APP_ENV", "development")

    API_HOST = os.getenv("API_HOST", "127.0.0.1")
    API_PORT = int(os.getenv("API_PORT", "8001"))

    DATABASE_URL = os.getenv(
        "DATABASE_URL",
        f"sqlite:///{BASE_DIR / 'aboali.db'}"
    )

    DEFAULT_LANGUAGE = "ar"
    REQUIRE_USER_APPROVAL = True
    ALLOW_AUTOMATIC_PROVIDER_INSTALL = False

settings = Settings()
