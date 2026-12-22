"""Application configuration.

The database URL is the only thing that changes between development (SQLite)
and production (PostgreSQL); all business logic is database agnostic and runs
through the SQLAlchemy ORM.
"""
import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")


def _bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


class Config:
    # --- Flask ---------------------------------------------------------
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-insecure-secret-change-me")
    ENV = os.getenv("FLASK_ENV", "development")
    DEBUG = ENV == "development"

    # --- Database ------------------------------------------------------
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL", f"sqlite:///{BASE_DIR / 'college_erp.db'}")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}

    # --- Sessions / cookies -------------------------------------------
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = _bool(os.getenv("SESSION_COOKIE_SECURE"), False)
    PERMANENT_SESSION_LIFETIME = 60 * 60 * 8  # 8 hours

    # --- Uploads -------------------------------------------------------
    MAX_CONTENT_LENGTH = 25 * 1024 * 1024  # 25 MB
    UPLOAD_FOLDER = str(BASE_DIR / "uploads")
    DOCUMENT_FOLDER = str(BASE_DIR / "documents")
    REPORT_FOLDER = str(BASE_DIR / "generated_reports")
    BACKUP_FOLDER = str(BASE_DIR / "backups")
    LOG_FOLDER = str(BASE_DIR / "logs")
    ALLOWED_UPLOAD_EXTENSIONS = {
        "png", "jpg", "jpeg", "gif", "pdf", "doc", "docx",
        "xls", "xlsx", "csv", "txt", "zip",
    }

    # --- Institution defaults -----------------------------------------
    DEFAULT_INSTITUTION_NAME = os.getenv("DEFAULT_INSTITUTION_NAME", "National Institute of Technology")
    DEFAULT_INSTITUTION_CODE = os.getenv("DEFAULT_INSTITUTION_CODE", "NIT")
    DEFAULT_EMAIL_DOMAIN = os.getenv("DEFAULT_EMAIL_DOMAIN", "college.edu")

    # --- Mail ----------------------------------------------------------
    MAIL_SERVER = os.getenv("MAIL_SERVER", "smtp.example.com")
    MAIL_PORT = int(os.getenv("MAIL_PORT", "587"))
    MAIL_USE_TLS = _bool(os.getenv("MAIL_USE_TLS"), True)
    MAIL_USERNAME = os.getenv("MAIL_USERNAME", "")
    MAIL_PASSWORD = os.getenv("MAIL_PASSWORD", "")
    MAIL_DEFAULT_SENDER = os.getenv("MAIL_DEFAULT_SENDER", "no-reply@college.edu")

    # --- External service adapters ------------------------------------
    SMS_PROVIDER = os.getenv("SMS_PROVIDER", "mock")
    SMS_API_KEY = os.getenv("SMS_API_KEY", "")
    SMS_SENDER_ID = os.getenv("SMS_SENDER_ID", "COLLEGE")
    PAYMENT_GATEWAY = os.getenv("PAYMENT_GATEWAY", "mock")
    PAYMENT_KEY_ID = os.getenv("PAYMENT_KEY_ID", "")
    PAYMENT_KEY_SECRET = os.getenv("PAYMENT_KEY_SECRET", "")
    AI_PROVIDER = os.getenv("AI_PROVIDER", "mock")
    OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3")
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
    SNMP_COMMUNITY = os.getenv("SNMP_COMMUNITY", "public")
    NETWORK_POLL_INTERVAL = int(os.getenv("NETWORK_POLL_INTERVAL", "300"))

    # --- Security policy ----------------------------------------------
    MFA_ENABLED = _bool(os.getenv("MFA_ENABLED"), True)
    LOGIN_MAX_ATTEMPTS = int(os.getenv("LOGIN_MAX_ATTEMPTS", "5"))
    LOGIN_LOCKOUT_MINUTES = int(os.getenv("LOGIN_LOCKOUT_MINUTES", "15"))
    PASSWORD_MIN_LENGTH = 8
    PASSWORD_EXPIRY_DAYS = 180

    # --- Academic policy defaults -------------------------------------
    ATTENDANCE_MIN_PERCENT = 75.0
    PASS_MARK_PERCENT = 40.0


class TestingConfig(Config):
    TESTING = True
    WTF_CSRF_ENABLED = False
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"


class ProductionConfig(Config):
    DEBUG = False
    SESSION_COOKIE_SECURE = True
