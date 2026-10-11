import os

from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

limiter = Limiter(
    key_func=get_remote_address,
    default_limits=[
        "120 per minute",
        "3000 per day",
    ],
    storage_uri=os.getenv(
        "RATELIMIT_STORAGE_URI",
        "memory://",
    ),
    headers_enabled=True,
)
