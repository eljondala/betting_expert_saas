from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

basedir = Path(__file__).resolve().parent

load_dotenv(basedir / ".env")


def _database_url() -> str:
    database_url = os.getenv("DATABASE_URL")
    if database_url:
        return database_url.replace("postgres://", "postgresql://", 1)
    return f"sqlite:///{basedir / 'instance' / 'betting_expert.db'}"


def _as_bool(value: str | None, default: bool) -> bool:
    if value is None:
        return default
    normalized = value.strip().lower()
    if normalized in {"1", "true", "yes", "on"}:
        return True
    if normalized in {"0", "false", "no", "off"}:
        return False
    return default


class BaseConfig:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key")
    SQLALCHEMY_DATABASE_URI = _database_url()
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    JSON_SORT_KEYS = False
    SCHEDULER_API_ENABLED = True
    ENABLE_SCHEDULER = _as_bool(os.getenv("ENABLE_SCHEDULER"), True)
    GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
    GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    API_FOOTBALL_KEY = os.getenv("API_FOOTBALL_KEY")
    MATCHES_PROVIDER = os.getenv("MATCHES_PROVIDER", "auto")
    APISPORTS_API_KEY = os.getenv("APISPORTS_API_KEY")
    APISPORTS_BASE_URL = os.getenv("APISPORTS_BASE_URL", "https://v3.football.api-sports.io")
    APISPORTS_HOST = os.getenv("APISPORTS_HOST", "")
    APISPORTS_TIMEZONE = os.getenv("APISPORTS_TIMEZONE", "Africa/Kinshasa")


class DevelopmentConfig(BaseConfig):
    DEBUG = True


class TestingConfig(BaseConfig):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"


class ProductionConfig(BaseConfig):
    DEBUG = False


CONFIG_BY_NAME = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}


def get_config() -> type[BaseConfig]:
    env = os.getenv("FLASK_ENV", "development").lower()
    return CONFIG_BY_NAME.get(env, DevelopmentConfig)
