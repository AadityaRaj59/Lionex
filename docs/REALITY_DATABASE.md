# Lionex Reality — Database

Created by `models/reality.py:create_reality_tables()` at startup, next to `create_studio_tables()`.

- Only `CREATE TABLE IF NOT EXISTS` and `CREATE INDEX IF NOT EXISTS`. **No existing table is altered**, and nothing is ever dropped.
- It is serialized across processes with `pg_advisory_xact_lock`. If it fails, Reality disables itself (its APIs return 503) and the rest of Lionex keeps running.
- Ownership uses the username text in `owner`, the same convention as `studio_jobs."user"`, `posts.username` and so on. There is no foreign key to `users`, because existing tables don't use one either.

| Table | Purpose | Key points |
|---|---|---|
| `reality_projects` | One per project | `public_id` (random, unique), `status` check, `current_revision_id` pointer, soft `archived_at`. Index `(owner, updated_at DESC)` |
| `reality_assets` | Uploads, frames, provider outputs, exports | FK project; `kind` check; `storage_key` (server-generated); `sha256`; soft `deleted_at`. Indexes on `(project_id, kind, created_at)` and `owner` |
| `reality_jobs` | Reconstruction jobs | FK project; status and progress checks; `attempts/max_attempts`, `cancel_requested`, `next_poll_at`, `locked_at` (claimed with `SKIP LOCKED`); `report` JSONB. Claim index `(status, next_poll_at, created_at)` |
| `reality_scene_revisions` | Append-only scene history | FK project, self-FK parent; `UNIQUE(project_id, revision_number)`; `operations` + full `scene` JSONB; revision 1 = original |
| `reality_pairings` | Headset pairing codes | Only SHA-256 hashes of code and device secret; `expires_at` (10 min); `claimed_at` (bound to owner and project); `delivered_at` (token handed out once). Rows older than a day are purged on the next start |
| `reality_generation_usage` | Usage ledger | FK project and job; `UNIQUE(job_id, usage_type)`; `reserved → consumed \| released`, settled in the same transaction that finishes the job. **Does not touch `studio_credit_wallets`.** |

Removing Reality would mean dropping the six `reality_*` tables. Do that only by hand and only with the owner's approval; no code does it.
