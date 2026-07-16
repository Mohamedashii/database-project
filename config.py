import os
from dotenv import load_dotenv

# Load environment variables from a .env file (if present)
load_dotenv()

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    """Base configuration shared by all environments."""

    # Secret key used for session signing, CSRF protection, etc.
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-me")

    # Path to the SQLite database file
    DATABASE_PATH = os.path.join(BASE_DIR, "data", "ems.db")

    # Path to exported attendance CSV
    ATTENDANCE_CSV_PATH = os.path.join(BASE_DIR, "data", "attendance.csv")

    # Session / cookie settings
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    PERMANENT_SESSION_LIFETIME = 60 * 60 * 8  # 8 hours

    # Debug mode (should be False in production)
    DEBUG = os.environ.get("FLASK_DEBUG", "True") == "True"


class DevelopmentConfig(Config):
    DEBUG = True


class ProductionConfig(Config):
    DEBUG = False


# Map string names to config classes (used in app.py)
config_by_name = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
}