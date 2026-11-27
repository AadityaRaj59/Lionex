# Lionex Reality — Deployment

No new service is needed. Reality runs inside the existing gunicorn process.

## Steps

1. Deploy the code. Startup (`wsgi.py → initialize_application`) runs `start_reality(app)` after the existing schema setup. That creates the six `reality_*` tables if they are missing and starts one `reality-worker` thread.
2. Make sure ClamAV (`/usr/bin/clamscan`) is installed. Without it, Reality uploads are refused with 503, the same as chat attachments.
3. Persistent storage: set `REALITY_STORAGE_ROOT` to a persistent volume if `instance/` is not persistent on the host (on Railway, for example, the container filesystem is ephemeral).
4. Optional: put the `REALITY_*` settings below in the environment.

## Environment variables (all optional)

| Variable | Default | Meaning |
|---|---|---|
| `REALITY_STORAGE_ROOT` | `<instance>/reality` | Private asset storage |
| `ENABLE_REALITY_WORKER` | `true` | Start the job worker thread |
| `REALITY_REQUIRE_MALWARE_SCAN` | `true` | **Keep true in production** |
| `REALITY_MAX_IMAGE_MB` / `REALITY_MAX_VIDEO_MB` | 25 / 300 | Per-file limits (route-level; the global 32 MB limit is unchanged for every other route) |
| `REALITY_MAX_IMAGES_PER_UPLOAD` | 60 | Images per upload request |
| `REALITY_MIN_VIDEO_SECONDS` / `REALITY_MAX_VIDEO_SECONDS` | 5 / 180 | Video duration bounds |
| `REALITY_MIN_IMAGES` | 12 | Distinct sharp views required |
| `REALITY_MAX_FRAMES` | 150 | Frames extracted per video |
| `REALITY_MAX_ACTIVE_JOBS` / `REALITY_MAX_PROJECTS` | 3 / 100 | Per-user caps |
| `REALITY_CLIENT_TOKEN_TTL` / `REALITY_DOWNLOAD_URL_TTL` | 3600 / 900 s | Token and link lifetimes |
| `REALITY_JOB_TIMEOUT_MINUTES` | 120 | Jobs older than this fail with `timeout` |

## Notes

- A reverse proxy in front of gunicorn must allow request bodies up to `REALITY_MAX_VIDEO_MB` on `/reality/api/projects/*/upload`.
- With more than one gunicorn process, workers coordinate through `SKIP LOCKED`, but in-memory rate limits apply per process (the existing behaviour).
- Rollback: deploy the previous code. The `reality_*` tables are harmless if left in place.
