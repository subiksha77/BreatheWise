import logging
import os
import ssl
from datetime import timedelta
from typing import Optional
from urllib.parse import quote_plus
from dotenv import load_dotenv
from sqlalchemy.exc import ArgumentError
from sqlalchemy.engine import make_url

backend_env = os.path.join(os.path.dirname(__file__), ".env")
load_dotenv(backend_env, override=False)

logger = logging.getLogger(__name__)


def _build_mysql_uri_from_db_fields(require_explicit: bool = False) -> Optional[str]:
    required_fields = ("DB_HOST", "DB_PORT", "DB_NAME", "DB_USER", "DB_PASSWORD")
    if require_explicit and any(os.getenv(field) is None for field in required_fields):
        return None

    user = os.getenv("DB_USER", "root")
    password = quote_plus(os.getenv("DB_PASSWORD", ""))
    host = os.getenv("DB_HOST", "localhost")
    port = os.getenv("DB_PORT", "3306")
    db_name = os.getenv("DB_NAME", "urban_air_quality")

    if not all((user.strip(), host.strip(), db_name.strip())):
        return None
    try:
        port_number = int(port)
    except (TypeError, ValueError):
        return None
    if not 1 <= port_number <= 65535:
        return None

    return f"mysql+pymysql://{user}:{password}@{host}:{port}/{db_name}?charset=utf8mb4"


def build_mysql_uri() -> str:
    explicit_url = os.getenv("DATABASE_URL", "").strip()
    if explicit_url:
        try:
            url = make_url(explicit_url)
        except ArgumentError:
            fallback_uri = _build_mysql_uri_from_db_fields(require_explicit=True)
            if fallback_uri:
                logger.warning("Ignoring malformed DATABASE_URL; using complete DB_* MySQL settings.")
                return fallback_uri
            raise RuntimeError(
                "DATABASE_URL is invalid; provide a valid MySQL URL or complete DB_* MySQL settings."
            ) from None

        if url.get_backend_name() != "mysql":
            fallback_uri = _build_mysql_uri_from_db_fields(require_explicit=True)
            if fallback_uri:
                logger.warning(
                    "Ignoring non-MySQL DATABASE_URL (backend=%s); using complete DB_* MySQL settings.",
                    url.get_backend_name(),
                )
                return fallback_uri
            raise RuntimeError(
                "DATABASE_URL must use MySQL; provide complete DB_* settings to select the MySQL database."
            )

        if not url.host or not url.username or not url.database:
            fallback_uri = _build_mysql_uri_from_db_fields(require_explicit=True)
            if fallback_uri:
                logger.warning("Ignoring incomplete DATABASE_URL; using complete DB_* MySQL settings.")
                return fallback_uri
            raise RuntimeError(
                "DATABASE_URL must include a MySQL host, username, and database name."
            )

        return url.set(drivername="mysql+pymysql").render_as_string(hide_password=False)

    is_production = os.getenv("APP_ENV", "development").strip().lower() == "production"
    uri = _build_mysql_uri_from_db_fields(require_explicit=is_production)
    if not uri:
        if is_production:
            raise RuntimeError(
                "Production requires a valid MySQL DATABASE_URL or complete DB_* settings."
            )
        raise RuntimeError("DB_HOST, DB_PORT, DB_NAME, DB_USER, or DB_PASSWORD is invalid.")
    return uri


def build_sqlalchemy_engine_options(database_uri: str) -> dict:
    options = {
        "pool_pre_ping": True,
        "pool_recycle": 280,
    }

    url = make_url(database_uri)
    if url.get_backend_name() == "mysql":
        ca_path = os.getenv("DB_SSL_CA", "").strip() or None
        loopback_hosts = {"localhost", "127.0.0.1", "::1"}
        if (url.host or "").lower().rstrip(".") in loopback_hosts and ca_path is None:
            return options

        try:
            tls_context = ssl.create_default_context(cafile=ca_path)
        except (OSError, ssl.SSLError) as exc:
            raise RuntimeError(
                "Could not load the configured database CA certificate or system CA store."
            ) from exc

        tls_context.verify_mode = ssl.CERT_REQUIRED
        tls_context.check_hostname = True
        options["connect_args"] = {"ssl": tls_context}

    return options


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-only-change-in-production")
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "dev-jwt-only-change-in-production")
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=24)
    JWT_TOKEN_LOCATION = ["headers"]

    SQLALCHEMY_DATABASE_URI = build_mysql_uri()
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = build_sqlalchemy_engine_options(SQLALCHEMY_DATABASE_URI)

    CORS_ORIGINS = [
        origin.strip()
        for origin in os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")
        if origin.strip()
    ]

    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip() or os.getenv("GOOGLE_API_KEY", "").strip()
    GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite").strip() or "gemini-3.1-flash-lite"
    OPENAQ_API_KEY = os.getenv("OPENAQ_API_KEY", "").strip()
    HTTP_TIMEOUT_SECONDS = int(os.getenv("HTTP_TIMEOUT_SECONDS", "12"))


class TestingConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = os.getenv("TEST_DATABASE_URL", "sqlite:///:memory:")
    SQLALCHEMY_ENGINE_OPTIONS = {}
