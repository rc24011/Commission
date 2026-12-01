"""Configuration for the Lumen Atelier Flask application."""
import os
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).resolve().parent / ".env")
except ImportError:
    pass

BASE_DIR = Path(__file__).resolve().parent
INSTANCE_DIR = BASE_DIR / "instance"


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "local-development-key-change-before-deployment")
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", f"sqlite:///{(INSTANCE_DIR / 'lumen_atelier.db').as_posix()}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    STUDIO_WHATSAPP_NUMBER = os.environ.get("STUDIO_WHATSAPP_NUMBER", "").strip()
    SITE_URL = os.environ.get("SITE_URL", "").rstrip("/")
    PRIVATE_UPLOAD_FOLDER = str(INSTANCE_DIR / "private_uploads")
    PORTFOLIO_UPLOAD_FOLDER = str(INSTANCE_DIR / "portfolio_uploads")
    MAX_CONTENT_LENGTH = 100 * 1024 * 1024  # 100 MB total request limit
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.environ.get("COOKIE_SECURE", "0") == "1"
    REMEMBER_COOKIE_HTTPONLY = True
    WTF_CSRF_TIME_LIMIT = 3600
