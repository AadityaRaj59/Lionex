from dotenv import load_dotenv
from datetime import timedelta
import os

# =====================================
# Load Environment Variables
# =====================================

load_dotenv(override=True)


class Config:

    # =====================================
    # Flask
    # =====================================

    SECRET_KEY = os.getenv("SECRET_KEY")

    DEBUG = False

    TESTING = False

    # =====================================
    # PostgreSQL Database
    # =====================================

    DATABASE_URL = os.getenv(
        "DATABASE_URL",
        "postgresql://lionex@localhost:5432/lionex"
    )

    # =====================================
    # Uploads
    # =====================================

    UPLOAD_FOLDER = os.getenv(
        "UPLOAD_FOLDER",
        "static/uploads"
    )

    MAX_CONTENT_LENGTH = 32 * 1024 * 1024  # 32 MB

    # =====================================
    # Email
    # =====================================

    MAIL_SERVER = os.getenv(
        "MAIL_SERVER",
        "smtp.gmail.com"
    )

    MAIL_PORT = int(
        os.getenv(
            "MAIL_PORT",
            587
        )
    )

    MAIL_USERNAME = os.getenv("MAIL_USERNAME")

    MAIL_PASSWORD = os.getenv("MAIL_PASSWORD")

    MAIL_USE_TLS = True

    # =====================================
    # Google OAuth
    # =====================================

    GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID")

    GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET")

    # =====================================
    # AI APIs
    # =====================================

    GNEWS_API_KEY = os.getenv("GNEWS_API_KEY")

    IMAGE_API_URL = os.getenv("IMAGE_API_URL")

    IMAGE_API_KEY = os.getenv("IMAGE_API_KEY")

    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

    OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL")

    GROQ_API_KEY = os.getenv("GROQ_API_KEY")

    # =====================================
    # Session Security
    # =====================================

    SESSION_COOKIE_HTTPONLY = True

    SESSION_COOKIE_SAMESITE = "Lax"

    SESSION_COOKIE_SECURE = False

    PERMANENT_SESSION_LIFETIME = timedelta(days=30)

    # =====================================
    # Logging
    # =====================================

    LOG_DIR = "logs"

    LOG_FILE = "logs/auth.log"

    # =====================================
    # Lionex
    # =====================================

    AI_MEMORY_LIMIT = 20

    AI_POST_INTERVAL = 120
