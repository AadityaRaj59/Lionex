# Lionex Reality — Architecture (as implemented)

Status as of 2026-11-27. Everything here describes code that exists and has been tested, unless it is marked **PENDING**.

## Shape

Reality is an isolated module inside the existing Flask monolith. It reuses the Lionex session login, CSRF protection, rate limiter, PostgreSQL connection helper, ClamAV scanner and LLM gateway. It does not replace any of them.

```
routes/reality.py              reality_bp (/reality, session + CSRF)
                               reality_client_bp (/reality/api/client/*, /reality/files/*; Bearer / signed links)
models/reality.py              create_reality_tables(): additive, idempotent, never raises
services/reality/
  __init__.py                  init_reality(app, csrf), start_reality(app): the only integration hooks
  config.py                    REALITY_* environment settings (config/settings.py untouched)
  runtime.py                   process state: settings, storage, enabled flag
  storage.py                   private file storage outside /static, traversal-safe keys
  media.py                     image validation and quality; video probe, frame extraction, de-duplication
  store.py                     all SQL: ownership-filtered, row-locked revision commits
  scene.py                     scene document plus a closed set of validated operations
  catalog.py                   furniture, material and space-type catalog
  redesign.py                  LLM → JSON plan → validated proposal (never auto-applied)
  worker.py                    job state machine: preprocess → provider → outputs → revision
  tokens.py                    signed Unity client tokens and download links (itsdangerous)
  export.py                    zip bundle: scene.json + manifest.json + referenced 3D files
  providers/                   provider interface, registry (empty), safe download and unzip
templates/reality/             dashboard.html, workspace.html
static/js/reality_*.js         vanilla JS; ES module plus vendored three.js for the viewport
static/css/reality.css         MyStudio palette and tokens
static/vendor/three/           three.js 0.187.0 (MIT), unmodified, only the files that are imported
static/reality/models/         Kenney Furniture Kit 2.0 GLB models (CC0) used for catalog furniture
tests/reality/                 pytest: unit + API + worker, each run uses its own throwaway database
```

## Changes to existing files (complete list)

| File | Change |
|---|---|
| `run.py` | +4 lines: import and `init_reality(app, csrf)` after the existing blueprints; `start_reality(app)` in `__main__` after `create_studio_tables()` |
| `wsgi.py` | +3 lines: import `start_reality`, call it after `create_studio_tables()` |
| `templates/components/sidebar.html` | +1 nav item "Reality" |
| `.gitignore` | +`/instance/reality/` |

## Data flow

1. **Project.** `POST /reality/api/projects` creates the project and revision #1, the original scene, in one transaction.
2. **Capture.** Uploads are malware-scanned (fail closed), spooled to `.work/`, inspected by content, then moved to `<storage>/<project>/<kind>/<asset>.<ext>`.
3. **Reconstruct.** Creates a job and a `reserved` usage row in one transaction, with the per-user active-job limit enforced under an advisory lock.
4. **Worker** (thread, `FOR UPDATE SKIP LOCKED`): validates the capture → extracts and de-duplicates video frames → checks coverage. Then:
   - with no provider configured, the job ends **`blocked / provider_not_configured`**;
   - with a provider: submit → poll with backoff → download (HTTPS, allow-listed host, size-capped, safe unzip) → GLB/PLY checked by content → stored as an asset → **new revision** with `source=reconstruction`.
   - In every case the usage row is settled as `consumed` or `released`.
5. **Edit.** The browser or Unity sends `operations` with `base_revision_id`. The server locks the project row, rejects stale bases (409), validates and applies all-or-nothing, and appends a revision.
6. **Undo/redo** move the project's current-revision pointer. Revisions are never deleted, so the original is always kept.
7. **AI designer.** The prompt goes to the existing `ai.inference.ask_ai`, which returns a JSON plan. It is limited to `AI_ALLOWED_OPS` and dry-run validated, then shown to the user. Applying it is a normal, undoable revision with `source=ai`.
8. **Unity.** The user issues a 1-hour, project-scoped Bearer token. Unity reads the project and scene, downloads assets through signed links, and posts revisions with `source=unity`.

## Honesty rules enforced in code

- A new scene has `space.dimensions = null`. Only `set_space_dimensions` sets it, which is user-only and not allowed for the AI. The UI shows "Unmeasured · not to scale".
- Catalog furniture sizes are labelled `size_source: "catalog"` and shown as "typical catalog size, not measured".
- With no reconstruction provider, the job reports `blocked`. Nothing pretends to reconstruct.
- If the LLM is down or returns garbage, the API answers 502. There is no canned plan.
- The browser shows PLY splats as a **point preview** and labels it that way.

## PENDING

- Unity project (Phase 4) and OpenXR/VR (Phase 7): source in `unity/LionexReality`. The engine-free core is compiled and tested, including against the live server; the Unity-specific layers are **not yet compiled or run** (no Unity Editor on the build machine). See `REALITY_UNITY_SETUP.md`.
- Vendor reconstruction and 3D generation adapters (Phase 5): only the interface exists. See `REALITY_PROVIDER_SETUP.md`.
- Charging credits (Phase 8 billing): usage is recorded, nothing is charged, pending owner approval.
