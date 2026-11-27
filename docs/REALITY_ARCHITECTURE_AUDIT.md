# Lionex Reality — Phase 0 Architecture Audit

Audit date: 2026-11-27
Audited source: fresh clone of `github.com/aman-barnwal/Lionex`, branch `main`, commit `46ce840` ("Backup before beta deployment", 2026-10-24).

Labels used in this document:

- **[FACT]** means it was seen in the repository or confirmed by running something.
- **[ASSUMPTION]** means it was inferred and has not been verified.

---

## 0. Scope and limits of this audit

- **[FACT]** This audit was done on a clean clone of the GitHub repository, not on the owner's working copy. `AI_MEDIA_SETUP.md` mentions `/mnt/c/Lionex` and a `venv`, which points to a WSL working copy that this audit has **not** seen. Any uncommitted or untracked work there is not covered.
- **[FACT]** One tracked file, `tgreSQL schema upgrades"`, cannot exist on Windows because of the `"` in its name, so it was not checked out. It looks like a shell command accidentally saved as a file (the start of "PostgreSQL schema upgrades"). Because of it, `git status` in this clone shows every file as a staged deletion. That is an artifact of the clone, not a real change.
- **[FACT]** The machine used for this audit has no PostgreSQL, Docker, Unity Hub or Unity Editor. Python 3.14.7 and Node 24 are installed.

## 1. Existing architecture

| Layer | What exists | Evidence |
|---|---|---|
| Backend framework | Flask 3.1 monolith, plus Flask-SocketIO in threading mode | `run.py` (6,299 lines, 58 `@app.route`s) |
| Real entry point | `run.py` builds `app` at module level. `wsgi.py` imports it for gunicorn and starts background workers | `wsgi.py` |
| Unused factory | `app.py` holds a `create_app()` that nothing imports | `app.py` |
| Modular routes | Blueprints `root_bp`, `video_bp`, `ai_media_bp`, `studio_bp` (`/studio`), `reels_bp`, `pulse_bp`. Six more are commented out as "Future blueprints" | `run.py:86-104`, `routes/` |
| Database | PostgreSQL through raw `psycopg` (v3, `dict_row`). No ORM and no migration tool | `utils/database.py` |
| Schema management | Runs `CREATE TABLE IF NOT EXISTS` and `ALTER TABLE ... ADD COLUMN IF NOT EXISTS` at startup | `run.py:init_db()`, `models/studio.py:create_studio_tables()` |
| User identity | Users are referenced by **username text**, not by numeric FK: `posts.username`, `studio_jobs."user"`, and so on | `run.py init_db`, `models/studio.py` |
| Auth | Server-side Flask session where `session["user"] = username`. Local password login (werkzeug hashes), Google OAuth (Authlib), a persistent `login_security` lockout table, and `password_resets` | `run.py:1183,1329`, `auth/oauth.py` |
| Authorization | Each route checks `"user" not in session` inline. Admin uses `@require_root` with `users.role` | `routes/studio.py:42`, `root/auth.py` |
| CSRF | Flask-WTF `CSRFProtect` on the whole app. JS sends the token through `static/js/csrf.js` | `run.py`, `static/js/csrf.js` |
| Rate limiting | Flask-Limiter, default 120/min and 3000/day. Storage is `memory://` unless `RATELIMIT_STORAGE_URI` is set | `extensions.py` |
| Security headers | CSP, X-Frame-Options and nosniff are added after every request | `run.py add_security_headers` |
| Frontend | Server-rendered Jinja2 templates with vanilla JS and plain CSS. No React, no bundler, no `package.json`, no build step | `templates/`, `static/` |
| Styling | Per-page CSS files with CSS variables (`--bg`, `--sidebar:#000`, `--radius:24px`, …). A desktop sidebar plus a mobile nav component | `static/css/dashboard.css`, `templates/components/` |
| Storage | Local filesystem under `UPLOAD_FOLDER` (default `static/uploads`), organized per user. It is served by a custom `/static/<path>` route. Private chat attachments are encrypted under `instance/chat_attachments`. No object storage or signed URLs | `run.py:serve_static_asset` |
| Background jobs | Daemon threads that poll PostgreSQL (`studio_generation_worker`, `ai_post_worker`, `lionex_ai_worker`). No Redis, Celery or RQ | `services/studio_worker.py`, `wsgi.py` |
| AI providers | Groq (OpenAI-compatible client), a local llama.cpp server (`LOCAL_AI_URL`), a generic image API (`IMAGE_API_URL`/`IMAGE_API_KEY`), and local Smaug/AEGIS detectors | `ai/inference.py`, `ai/openai_api.py`, `services/ai_media_inference.py` |
| Upload safety | ClamAV scan through `/usr/bin/clamscan`, which fails closed. `python-magic` is used. Max request size is 32 MB | `services/malware_scanner.py`, `config/settings.py` |
| Deployment | gunicorn on Linux/WSL (implied by the ClamAV path and `/mnt/c/Lionex`). No Dockerfile, no CI config, no infrastructure-as-code | repo root |

## 2. Existing working features (present in code; not run end-to-end in this audit)

Login, signup and Google OAuth; feed with posts, likes, comments and saves; stories with views; reels; Pulse; profiles; friend requests and connections; encrypted direct messages with attachments, typing indicators and edit/delete; voice and video calls over Socket.IO; notifications; search; "My AI" chat with memory; AI personas that post and comment; MyStudio image and video generation with history; a credit wallet with manual UPI/UTR payment verification; a root admin panel (users, posts, messages, moderation, payments, analytics, logs, system); local detection of AI-generated media.

## 3. Incomplete features and pre-existing defects found

These are pre-existing issues. Lionex Reality does **not** fix them unless the owner approves.

1. **[FACT] Studio worker ownership bug.** `services/studio_worker.py:47` selects `user` without quotes. In PostgreSQL that returns the database role (`current_user`), not the `"user"` column. `process_image_job` then passes `job["user"]` to the image service as the owner of the storage folder. **[ASSUMPTION]** Generated images end up under the DB role's folder (for example `static/uploads/lionex/…`) instead of the requester's folder. Fix: quote it as `"user"`.
2. **[FACT] Credits are never charged.** No code anywhere lowers `studio_credit_wallets.balance` or raises `lifetime_used`. `credits_used` is stored on jobs, but generation does not debit the wallet. Billing for Reality cannot "follow the existing rules" because there is no existing debit rule.
3. **[FACT] `requirements.txt` is incomplete.** `psycopg` and `flasgger` are imported but not listed. Package versions are pinned, but `gunicorn` is not.
4. **[FACT]** `ai/studio/*.py` files are all empty (0 bytes). Six blueprints are commented out, and their routes still live in `run.py`.
5. **[FACT] There is no automated test suite.** `test.py` is a one-off **patch script** that rewrites `services/ai_media_detector.py`. Do not run it as a test. `security_test.py` is a custom checker that scans source code and probes a running server on `127.0.0.1:5000`.
6. **[FACT]** `init_db()` seeds demo users (`devarya`, `algoking`, …) with the password `"pass"`. **[ASSUMPTION]** It hashes them before inserting; not checked yet.
7. **[FACT]** Socket.IO uses `cors_allowed_origins="*"`.

## 4. Repository hygiene and security considerations (public repository)

**[FACT]** The public GitHub repository contains:

- 242 files of real user uploads under `static/uploads/<username>/`, and an encrypted chat attachment in `instance/chat_attachments/`. That path is git-ignored now but was committed before the ignore rule was added.
- `internalfiles/Deployment.pdf` and `internalfiles/lionex_internal_1.pdf`.
- `sqli-session.txt` and `sqli-reset-session.txt`, which are curl cookie jars holding a signed Flask session cookie for `127.0.0.1`. Other `sqli-*`, `probe.html` and `forgot-sqli.html` files are leftovers from security testing.
- A 288-file `.agents/` directory, `__pycache__/` directories, `lionex_chat_sources.tar.gz`, `llama.cpp` (a file, not a submodule), and scratch scripts (`1221.py`, `21.py`, `76.py`, `78.py`, `patch_*.py`, `apply_pulse_redesign.py`).

A pattern search found no hard-coded API keys (OpenAI `sk-`, Groq `gsk_`, Google `AIza`, Razorpay `rzp_`, literal `SECRET_KEY`). Secrets come from `.env`, which is ignored.

Whether to remove any of this is the **owner's decision**. Removing files is a destructive change and is out of scope for Reality.

## 5. Reusable services

| Need in Reality | Reuse |
|---|---|
| Identity and login | `session["user"]` and the same inline login check pattern |
| CSRF | The existing `CSRFProtect` plus `static/js/csrf.js` |
| Rate limiting | `extensions.limiter` with per-user key functions (pattern: `routes/studio.py:_rate_limit_identity`) |
| Database access | `utils.database.db()` / `get_db()` |
| Schema setup | The `create_*_tables()` idempotent pattern, called at startup next to `create_studio_tables()` |
| Upload scanning | `services.malware_scanner.scan_upload` |
| Video probing and frames | `imageio-ffmpeg` and `pymediainfo` (already dependencies), and the patterns in `services/video_service.py` |
| Job queue | The `studio_generation_worker` claim → progress → complete/fail pattern, using `FOR UPDATE SKIP LOCKED` |
| LLM for redesign instructions | `ai.inference.ask_ai` (Groq or local llama.cpp) |
| Wallet | `services.payment_service.get_or_create_wallet`. Debiting is new and needs approval, see §8 |
| Admin visibility | The `root/` blueprint pattern, if a Reality admin view is wanted later |

## 6. Mismatch between the spec and the codebase

The specification assumes **FastAPI, React and Supabase**. **[FACT]** The codebase is **Flask, Jinja and PostgreSQL** with no frontend build step. Following Part 2 ("never replace the existing backend framework / rewrite the frontend"), Reality will be built as:

- a new Flask blueprint `routes/reality.py` mounted at `/reality`, with JSON APIs under `/reality/api/...` (the same convention as `/studio/api/...`);
- new Jinja templates `templates/reality/*.html` that reuse the sidebar, the CSS variables and `csrf.js`;
- a browser 3D preview built from a vendored, self-hosted library (CSP allows `script-src 'self'`). The choice of library is part of Phase 3;
- new idempotent table setup in `models/reality.py`.

## 7. Proposed architecture (summary)

```
Lionex/
├── routes/reality.py              NEW  blueprint: pages + /reality/api/*
├── models/reality.py              NEW  create_reality_tables() (additive, idempotent)
├── services/reality/              NEW
│   ├── projects.py                ownership-checked CRUD
│   ├── uploads.py                 validation, ClamAV scan, per-user storage
│   ├── jobs.py + worker.py        queue/claim/progress/cancel/retry
│   ├── video_frames.py            ffmpeg frame extraction + duplicate removal
│   ├── scene_ops.py               JSON-schema-validated scene operations, revisions, undo/redo
│   ├── unity_tokens.py            short-lived signed tokens for the Unity client
│   └── providers/                 provider interface + one adapter per vendor (pending until keys/licensing are verified)
├── templates/reality/             NEW  dashboard, project workspace
├── static/{css,js}/reality*.      NEW
├── unity/LionexReality/           NEW  standalone Unity 6 LTS project (URP, Input System, XRI, OpenXR)
└── docs/REALITY_*.md              NEW
```

Unity authenticates with a **short-lived, scoped, signed bearer token**. The user creates it from the web app with "Open in Lionex Reality" (`itsdangerous`, already installed, signed with `SECRET_KEY`). No provider key ever goes into a Unity build. The token-authenticated Unity endpoints are CSRF-exempt and scoped to read the scene, download assets and post revisions. They are rate-limited and return only the token owner's projects.

Tables, keyed by username text to match every existing table: `reality_projects`, `reality_assets`, `reality_jobs`, `reality_scene_revisions`, `reality_generation_usage`. Every query filters by `owner`, and indexes are on `(owner, created_at)`.

## 8. Files that need modification, and approvals needed

Smallest set of changes to existing files:

| File | Change | Approval |
|---|---|---|
| `run.py` | +2 lines: import and `register_blueprint(reality_bp)`; call `create_reality_tables()` next to `create_studio_tables()` | Normal additive change |
| `wsgi.py` | Start `reality_worker` next to the studio workers, behind an env flag | Normal additive change |
| `templates/components/sidebar.html` (+ `mobile_nav.html`) | One "Reality" nav link | Normal additive change |
| `requirements.txt` | Add only the new dependencies needed (for example `jsonschema`) | Normal additive change |
| `services/payment_service.py` or a new debit function | **Charging credits for Reality jobs**, since no debit exists today | **Owner approval required** (billing) |

## 9. Files that should stay untouched

Everything else, especially: `auth/*`, `root/*`, `services/payment_service.py` (unless approved), `services/encryption_service.py`, `security/*`, `models/studio.py`, `services/studio_*`, `config/settings.py` (new settings will be read with `os.getenv` inside the Reality modules), `.env`, `static/uploads/**`, `instance/**`, and all existing templates except the nav link.

## 10. Potential regressions and mitigations

- **Startup table creation.** A failure in `create_reality_tables()` must not stop the app from booting. Wrap it, log the error, and turn Reality off.
- **Extra worker thread.** Put it behind `ENABLE_REALITY_WORKER`, with its own poll interval, separate from the studio workers.
- **The CSP** would block CDN scripts with `'self'`-only fallbacks, so the 3D viewer library is self-hosted.
- **The 32 MB `MAX_CONTENT_LENGTH`** is global. Reality videos will be bigger, so uploads need chunking or a route-level limit. Raising the global limit needs approval.
- **In-memory rate limits** reset on restart and are per-process under gunicorn. That is the current behavior and is not changed.

## 11. Baseline test status

Run on 2026-11-27 in a separate virtualenv outside the repository (Python 3.14.7, `requirements.txt` plus the unlisted `psycopg[binary]` and `flasgger`). There is no `.env` and no PostgreSQL.

| Check | Result |
|---|---|
| `python -m compileall` on all application packages and `run.py`/`wsgi.py`/`app.py` | **PASS**: no syntax errors |
| `import run` with placeholder `SECRET_KEY`/`GROQ_API_KEY`/`OPENAI_API_KEY` | **BLOCKED**: hangs indefinitely. `ai/memory.py:318` runs `init_memory_db()` at import time and opens a PostgreSQL connection with no `connect_timeout`. Without `GROQ_API_KEY`, the import fails earlier with `OpenAIError` (`ai/openai_api.py:21` builds a client at import time) |
| `security_test.py` | **BLOCKED**: sections 1–2 report `LIONEX_AES_KEY` missing (expected without `.env`). Section 3 hangs connecting to PostgreSQL. The HTTP sections need a server on `127.0.0.1:5000` |
| Automated unit/integration tests | **None exist** |

**[FACT]** A real regression baseline needs PostgreSQL, a `.env` and a running server, or the owner's environment. Until then, the Reality modules will come with their own tests that do not touch the existing database. Those tests prove nothing about the existing app, and every report will say so.

## 12. Facts vs assumptions: open items

- **[ASSUMPTION]** Production runs on Linux with ClamAV installed. Not verified.
- **[ASSUMPTION]** The owner's working copy may differ from GitHub `main`.
- **[UNKNOWN]** Which reconstruction and 3D providers the owner already has accounts or budget for. Unverified claims about Polycam, Pointcosm, Meshy and Tripo are deliberately left out until Phase 5 research.
- **[UNKNOWN]** VR target hardware (Quest standalone vs PC-VR). It decides the Unity build target and rendering budget.
