from flask import Flask
from flask_socketio import SocketIO

from config.settings import Config
from auth.oauth import init_oauth

socketio = SocketIO(
    cors_allowed_origins="*",
    async_mode="threading",
    logger=True,
    engineio_logger=True
)


def create_app():
    app = Flask(__name__)

    app.config.from_object(Config)
    app.secret_key = app.config["SECRET_KEY"]

    init_oauth(app)

    return app
