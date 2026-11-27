import logging
import os
import threading

from run import (
    app,
    init_db,
    create_studio_tables,
    lionex_ai_worker,
    ai_post_worker,
    studio_generation_worker,
    start_reality,
)

logger = logging.getLogger("gunicorn.error")


def start_background_workers():
    enabled = os.getenv(
        "ENABLE_BACKGROUND_WORKERS", "true"
    ).strip().lower()

    if enabled in {"0", "false", "no", "off"}:
        logger.info("Lionex background workers are disabled.")
        return

    try:
        studio_count = max(
            1, min(int(os.getenv("MYSTUDIO_WORKERS", "1")), 10)
        )
    except ValueError:
        studio_count = 1

    workers = [
        ("lionex-ai-worker", lionex_ai_worker),
        ("ai-post-worker", ai_post_worker),
    ]

    for index in range(studio_count):
        workers.append((
            f"mystudio-worker-{index + 1}",
            studio_generation_worker,
        ))

    for name, target in workers:
        thread = threading.Thread(
            target=target,
            name=name,
            daemon=True,
        )
        thread.start()
        logger.info("Started background thread: %s", name)


def initialize_application():
    # Fail startup if database initialization fails.
    # This prevents serving requests against an incomplete schema.
    with app.app_context():
        init_db()
        create_studio_tables()
        # Lionex Reality: never blocks startup; disables itself on failure.
        start_reality(app)

    logger.info("Lionex database initialization completed.")
    start_background_workers()


# Use one Gunicorn worker process initially. Multiple processes or
# multiple Railway replicas could start duplicate background workers.
initialize_application()
