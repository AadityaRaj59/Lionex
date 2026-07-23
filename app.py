from flask import Flask
from flask_socketio import SocketIO

from config.settings import Config
from auth.oauth import init_oauth
from models.studio import create_studio_tables


# =====================================================
# SOCKET.IO
# =====================================================

socketio = SocketIO(
    cors_allowed_origins="*",
    async_mode="threading",
    logger=True,
    engineio_logger=True
)


# =====================================================
# APPLICATION FACTORY
# =====================================================

def create_app():

    # ==========================================
    # CREATE FLASK APP
    # ==========================================

    app = Flask(__name__)

    # ==========================================
    # LOAD CONFIGURATION
    # ==========================================

    app.config.from_object(Config)

    app.secret_key = app.config["SECRET_KEY"]

    # ==========================================
    # INITIALIZE OAUTH
    # ==========================================

    init_oauth(app)

    # ==========================================
    # INITIALIZE DATABASE TABLES
    # ==========================================

    with app.app_context():

        create_studio_tables()

    # ==========================================
    # RETURN APPLICATION
    # ==========================================

    return app
