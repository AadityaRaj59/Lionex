from utils.database import db


# =========================================================
# LIONEX MYSTUDIO — DATABASE TABLES
# =========================================================

def create_studio_tables():
    """
    Create and initialize all MyStudio database tables.

    Core generation:
        - studio_jobs
        - studio_outputs
        - studio_projects
        - studio_favorites

    Credits and payments:
        - studio_credit_wallets
        - studio_payment_orders
        - studio_credit_transactions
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
        # CREDIT WALLETS
        #
        # One wallet per Lionex user.
        #
        # balance:
        #     Current spendable MyStudio credits.
        #
        # lifetime_purchased:
        #     Total credits received through approved
        #     purchases.
        #
        # lifetime_used:
        #     Total credits consumed by generations.
        # =================================================

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS studio_credit_wallets (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                user TEXT NOT NULL UNIQUE,

                balance INTEGER NOT NULL DEFAULT 0
                    CHECK(balance >= 0),

                lifetime_purchased INTEGER NOT NULL DEFAULT 0
                    CHECK(lifetime_purchased >= 0),

                lifetime_used INTEGER NOT NULL DEFAULT 0
                    CHECK(lifetime_used >= 0),

                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP

            )
            """
        )


        # =================================================
        # PAYMENT ORDERS
        #
        # Flow:
        #
        # created
        #     ↓
        # pending
        #     ↓
        # approved / rejected
        #
        # UTR is UNIQUE so the same payment reference
        # cannot be submitted for multiple orders.
        #
        # Money is stored as integer paise.
        #
        # Example:
        # ₹299 = 29900 paise
        # =================================================

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS studio_payment_orders (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                order_code TEXT NOT NULL UNIQUE,

                user TEXT NOT NULL,

                package_code TEXT NOT NULL,

                amount_paise INTEGER NOT NULL
                    CHECK(amount_paise > 0),

                credits INTEGER NOT NULL
                    CHECK(credits > 0),

                utr TEXT UNIQUE,

                status TEXT NOT NULL DEFAULT 'created'
                    CHECK(
                        status IN (
                            'created',
                            'pending',
                            'approved',
                            'rejected',
                            'cancelled'
                        )
                    ),

                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                submitted_at TIMESTAMP,

                verified_at TIMESTAMP,

                verified_by TEXT,

                rejection_reason TEXT

            )
            """
        )


        # =================================================
        # CREDIT TRANSACTION LEDGER
        #
        # Every credit movement must eventually be recorded.
        #
        # Examples:
        #
        # purchase
        # generation
        # refund
        # adjustment
        #
        # credits:
        #     Positive for additions.
        #     Negative for deductions.
        #
        # This table gives us a permanent audit trail.
        # =================================================

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS studio_credit_transactions (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                user TEXT NOT NULL,

                transaction_type TEXT NOT NULL,

                credits INTEGER NOT NULL,

                balance_before INTEGER NOT NULL
                    CHECK(balance_before >= 0),

                balance_after INTEGER NOT NULL
                    CHECK(balance_after >= 0),

                payment_order_id INTEGER,

                generation_job_id INTEGER,

                description TEXT,

                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY(payment_order_id)
                REFERENCES studio_payment_orders(id),

                FOREIGN KEY(generation_job_id)
                REFERENCES studio_jobs(id)

            )
            """
        )


        # =================================================
        # SAFE MIGRATIONS
        #
        # CREATE TABLE IF NOT EXISTS does NOT add columns
        # to databases where the table already exists.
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
        # GENERATION INDEXES
        # =================================================

        # Helps Studio worker quickly find queued jobs.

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
        # PAYMENT INDEXES
        # =================================================

        # User payment history.

        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS
            idx_studio_payment_orders_user_created

            ON studio_payment_orders(
                user,
                created_at
            )
            """
        )


        # Root/admin pending-payment queue.

        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS
            idx_studio_payment_orders_status_created

            ON studio_payment_orders(
                status,
                created_at
            )
            """
        )


        # =================================================
        # CREDIT TRANSACTION INDEXES
        # =================================================

        # User credit history.

        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS
            idx_studio_credit_transactions_user_created

            ON studio_credit_transactions(
                user,
                created_at
            )
            """
        )


        # Quickly locate transaction generated by a
        # particular payment order.

        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS
            idx_studio_credit_transactions_payment_order

            ON studio_credit_transactions(
                payment_order_id
            )
            """
        )


        # Quickly locate generation charges/refunds.

        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS
            idx_studio_credit_transactions_generation_job

            ON studio_credit_transactions(
                generation_job_id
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
