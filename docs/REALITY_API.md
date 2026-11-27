# Lionex Reality — API

Every response is JSON with `success: true|false`. Errors also carry `error` (a readable message) and `code` (machine-readable). A project, job or asset owned by someone else returns **404**, exactly like a missing one.

## Browser API (Flask session; mutating calls need the `X-CSRFToken` header, which `static/js/csrf.js` adds)

| Method | Path | Notes |
|---|---|---|
| GET | `/reality` | Dashboard page (302 to login when signed out) |
| GET | `/reality/projects/<id>` | Workspace page |
| GET | `/reality/api/status` | Providers configured, upload limits, billing note |
| GET | `/reality/api/catalog` | Furniture, materials, space types |
| GET / POST | `/reality/api/projects` | List (`?archived=1`) / create `{title, space_type, description}`; 30/h per user |
| GET / PATCH | `/reality/api/projects/<id>` | Project plus current revision, assets, recent jobs / rename and edit |
| POST | `/reality/api/projects/<id>/archive` | Soft archive (nothing is deleted) |
| POST | `/reality/api/projects/<id>/upload?kind=image\|video` | multipart `files`. Images: JPEG/PNG/WebP, up to 60 per call. Video: one MP4/MOV. Returns `accepted[]` and `rejected[]`. 60/h |
| GET | `/reality/api/projects/<id>/assets` | `?frames=1` includes extracted frames. Each asset has a short-lived `download_url` |
| GET | `/reality/api/assets/<asset_id>/download` | Session download of your own asset |
| POST | `/reality/api/projects/<id>/reconstruct` | `{mode: "image"\|"video", asset_ids?}` → 202 with the job. 422 `insufficient_capture`, 429 `limit_exceeded`. 20/h |
| GET | `/reality/api/projects/<id>/jobs`, `/reality/api/jobs/<job_id>` | Job status, stage, progress, report (coverage, frames, outputs), error |
| POST | `/reality/api/jobs/<job_id>/cancel` | Queued jobs stop immediately; running ones at the next step. 409 if already finished |
| GET | `/reality/api/projects/<id>/scene` | Current revision including `scene`, `can_undo`, `can_redo` |
| GET / POST | `/reality/api/projects/<id>/revisions` | History / commit `{base_revision_id, operations[], message?, source?: "user"\|"ai"}`. 409 `revision_conflict` returns `current_revision_id`; 422 `invalid_operation` |
| POST | `/reality/api/projects/<id>/undo`, `/redo` | `{base_revision_id?}`. Returns `moved` and the revision |
| POST | `/reality/api/projects/<id>/redesign` | `{prompt}` → `{summary, operations, preview_summary, base_revision_id}`. **Not applied.** 422 for a rejected plan, 502 when the AI is unavailable. 30/h |
| POST | `/reality/api/projects/<id>/export` | Builds a zip and returns an asset with `download_url`. 20/h |
| POST | `/reality/api/projects/<id>/client-token` | `{token, expires_in, api_base, project_id}` for the Unity app |
| POST | `/reality/api/projects/<id>/pair` | `{code}`: confirm a headset's pairing code for this project. 404 wrong, expired or used code; 422 malformed. 10/min, 30/h |

## Unity client API (`Authorization: Bearer <token>`; CSRF-exempt)

| Method | Path | Scope | Notes |
|---|---|---|---|
| GET | `/reality/api/client/project` | `scene:read` | Project, current revision with scene, 3D assets with signed URLs, catalog |
| POST | `/reality/api/client/revisions` | `scene:write` | Same body and errors as the browser commit; recorded as `source: "unity"` |
| POST | `/reality/api/client/pair/start` | – | `{device_label?}` → 201 `{code: "ABCD-2345", device_secret, expires_in: 600, poll_interval}`. No auth by design. 10/h per IP |
| POST | `/reality/api/client/pair/poll` | – | `{device_secret}` → 202 pending, or 200 `{status: "paired", token, api_base, project_id, expires_in}` **once**; 410 when expired or already delivered. 60/min |
| GET | `/reality/files/<signed-token>` | – | Signed, expiring (15 min by default), owner-bound download. No cookie needed |

## Scene operations

The full set of allowed `op` values. Unknown keys are rejected.

`add_object` (`catalog_id` or project `asset_id`, plus optional `id`, `name`, `category`, `position`, `rotation_deg`, `scale`, `size`, `material`), `remove_object`, `transform_object`, `replace_object` (keeps id and transform), `rename_object`, `set_object_material`, `lock_object`, `upsert_material` (`#RRGGBB`, roughness and metalness 0–1, optional `preset`), `set_surface_material` (`floor|walls|ceiling`), `add_light` / `update_light` / `remove_light` (`ambient|directional|point|spot`), `set_space_dimensions` (**user only**).

Limits: positions within ±500 m, scale 0.01–100, at most 2,000 objects, 64 lights, 256 materials and 200 operations per request. A batch is all-or-nothing.
