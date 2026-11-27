"""Process-wide Reality runtime: settings, storage and availability flag."""

from services.reality.config import load_settings
from services.reality.storage import PrivateStorage

_state = {"settings": None, "storage": None, "enabled": False}


def init(instance_path, tables_ready):
    settings = load_settings(instance_path)
    storage = PrivateStorage(settings.storage_root)
    storage.ensure_root()
    _state.update(settings=settings, storage=storage, enabled=bool(tables_ready))
    return settings


def settings():
    return _state["settings"]


def storage():
    return _state["storage"]


def enabled():
    return _state["enabled"]
