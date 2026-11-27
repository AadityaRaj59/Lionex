"""Lionex Reality integration hooks.

run.py calls init_reality(app, csrf) once (registers blueprints; no DB work
at import). wsgi.py / run.py __main__ call start_reality(app) after the
existing schema setup: it creates the Reality tables and, if enabled, starts
the Reality worker thread. If anything fails, Reality disables itself and
the rest of Lionex keeps running.
"""

import logging
import os
import threading

logger = logging.getLogger("lionex.reality")

_started = threading.Lock()
_state = {"started": False}


def init_reality(app, csrf):
    from routes.reality import reality_bp, reality_client_bp
    from services.reality import runtime

    try:
        runtime.init(app.instance_path, tables_ready=False)
    except Exception:
        logger.exception("Lionex Reality: storage setup failed; Reality is disabled")
        return
    app.register_blueprint(reality_bp)
    app.register_blueprint(reality_client_bp)
    # Bearer-token API used by the Unity client. Browsers never attach the
    # Authorization header automatically, so CSRF does not apply.
    csrf.exempt(reality_client_bp)


def start_reality(app):
    from models.reality import create_reality_tables
    from services.reality import runtime

    with _started:
        if _state["started"]:
            return runtime.enabled()
        _state["started"] = True
        if runtime.settings() is None:
            return False
        ready = create_reality_tables()
        runtime.init(app.instance_path, tables_ready=ready)
        flag = os.getenv("ENABLE_REALITY_WORKER", "true").strip().lower()
        if ready and flag not in {"0", "false", "no", "off"}:
            from services.reality.worker import reality_worker
            threading.Thread(target=reality_worker, name="reality-worker", daemon=True).start()
            logger.info("Started background thread: reality-worker")
        return ready
