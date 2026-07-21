from utils.database import db


def create_studio_tables():
    """
    Create all MyStudio database tables.
    """

    conn = db()

    # ==========================================
    # STUDIO JOBS
    # ==========================================

    conn.execute("""

    CREATE TABLE IF NOT EXISTS studio_jobs (

        id INTEGER PRIMARY KEY AUTOINCREMENT,

        user TEXT NOT NULL,

        type TEXT NOT NULL,

        model TEXT,

        prompt TEXT NOT NULL,

        negative_prompt TEXT,

        status TEXT DEFAULT 'queued',

        progress INTEGER DEFAULT 0,

        credits_used INTEGER DEFAULT 0,

        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

        completed_at TIMESTAMP

    )

    """)

    # ==========================================
    # GENERATED OUTPUTS
    # ==========================================

    conn.execute("""

    CREATE TABLE IF NOT EXISTS studio_outputs (

        id INTEGER PRIMARY KEY AUTOINCREMENT,

        job_id INTEGER NOT NULL,

        output_type TEXT,

        file_url TEXT,

        thumbnail_url TEXT,

        width INTEGER,

        height INTEGER,

        duration REAL,

        file_size INTEGER,

        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

        FOREIGN KEY(job_id)
        REFERENCES studio_jobs(id)

    )

    """)

    # ==========================================
    # PROJECTS
    # ==========================================

    conn.execute("""

    CREATE TABLE IF NOT EXISTS studio_projects (

        id INTEGER PRIMARY KEY AUTOINCREMENT,

        user TEXT NOT NULL,

        title TEXT NOT NULL,

        cover_image TEXT,

        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP

    )

    """)

    # ==========================================
    # FAVORITES
    # ==========================================

    conn.execute("""

    CREATE TABLE IF NOT EXISTS studio_favorites (

        id INTEGER PRIMARY KEY AUTOINCREMENT,

        user TEXT NOT NULL,

        output_id INTEGER,

        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

        FOREIGN KEY(output_id)
        REFERENCES studio_outputs(id)

    )

    """)

    conn.commit()
    conn.close()

    print("✅ MyStudio tables created.")
