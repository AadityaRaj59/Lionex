from utils.database import db


# =========================================================
# MYSTUDIO DATABASE TABLES
# =========================================================

def create_studio_tables():
    """
    Create and initialize all MyStudio database tables.

    Tables:
        - studio_jobs
        - studio_outputs
        - studio_projects
        - studio_favorites
    """

    conn = db()

    try:

        # =================================================
        # STUDIO JOBS
        # =================================================

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS studio_jobs (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                user TEXT NOT NULL,

                type TEXT NOT NULL,

                model TEXT,

                prompt TEXT NOT NULL,

                negative_prompt TEXT,

                resolution TEXT DEFAULT '1K',

                aspect_ratio TEXT DEFAULT '1:1',

                status TEXT DEFAULT 'queued',

                progress INTEGER DEFAULT 0,

                credits_used INTEGER DEFAULT 0,

                error_message TEXT,

                provider TEXT,

                provider_job_id TEXT,

                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                completed_at TIMESTAMP

            )
            """
        )


        # =================================================
        # GENERATED OUTPUTS
        # =================================================

        conn.execute(
            """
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
            """
        )


        # =================================================
        # PROJECTS
        # =================================================

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS studio_projects (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                user TEXT NOT NULL,

                title TEXT NOT NULL,

                cover_image TEXT,

                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP

            )
            """
        )


        # =================================================
        # FAVORITES
        # =================================================

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS studio_favorites (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                user TEXT NOT NULL,

                output_id INTEGER,

                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY(output_id)
                REFERENCES studio_outputs(id)

            )
            """
        )


        # =================================================
        # SAFE MIGRATIONS
        #
        # CREATE TABLE IF NOT EXISTS does NOT add new
        # columns to databases that already exist.
        #
        # These migrations safely upgrade older Lionex DBs.
        # =================================================

        _ensure_column(
            conn,
            table="studio_jobs",
            column="resolution",
            definition="TEXT DEFAULT '1K'"
        )

        _ensure_column(
            conn,
            table="studio_jobs",
            column="aspect_ratio",
            definition="TEXT DEFAULT '1:1'"
        )

        _ensure_column(
            conn,
            table="studio_jobs",
            column="error_message",
            definition="TEXT"
        )

        _ensure_column(
            conn,
            table="studio_jobs",
            column="provider",
            definition="TEXT"
        )

        _ensure_column(
            conn,
            table="studio_jobs",
            column="provider_job_id",
            definition="TEXT"
        )


        # =================================================
        # INDEXES
        # =================================================

        # Helps the Studio worker quickly find queued jobs.

        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS
            idx_studio_jobs_status_created

            ON studio_jobs(
                status,
                created_at
            )
            """
        )


        # Helps fetch a user's generation history.

        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS
            idx_studio_jobs_user_created

            ON studio_jobs(
                user,
                created_at
            )
            """
        )


        # Helps fetch outputs belonging to a job.

        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS
            idx_studio_outputs_job_id

            ON studio_outputs(
                job_id
            )
            """
        )


        # Helps fetch user projects.

        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS
            idx_studio_projects_user

            ON studio_projects(
                user
            )
            """
        )


        # Helps fetch user favorites.

        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS
            idx_studio_favorites_user

            ON studio_favorites(
                user
            )
            """
        )


        # =================================================
        # COMMIT
        # =================================================

        conn.commit()

        print(
            "✅ MyStudio tables created and migrated."
        )


    except Exception:

        conn.rollback()

        raise


    finally:

        conn.close()


# =========================================================
# SAFE COLUMN MIGRATION
# =========================================================

def _ensure_column(
    conn,
    table,
    column,
    definition
):
    """
    Add a column only when it does not already exist.

    This allows existing Lionex databases to upgrade
    safely without duplicate-column SQLite errors.
    """

    columns = conn.execute(
        f"""
        PRAGMA table_info({table})
        """
    ).fetchall()

    existing_columns = {
        row["name"]
        for row in columns
    }

    if column in existing_columns:

        return

    conn.execute(
        f"""
        ALTER TABLE {table}
        ADD COLUMN {column} {definition}
        """
    )

    print(
        f"✅ Added MyStudio column: "
        f"{table}.{column}"
    )
