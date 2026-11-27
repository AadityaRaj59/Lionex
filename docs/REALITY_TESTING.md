# Lionex Reality — Testing

## How to run

```powershell
pip install pytest
$env:REALITY_TEST_DATABASE_URL = "postgresql://postgres@127.0.0.1:5432/postgres"
python -m pytest tests/reality -q
```

The role in `REALITY_TEST_DATABASE_URL` must be allowed to `CREATE DATABASE`. Each run creates `reality_test_<random>`, runs the existing Lionex schema setup plus Reality's inside it, and drops it afterwards. Before importing the app, the test setup turns off `load_dotenv` and checks that the app is connected to the throwaway database, so a `.env` pointing at a real database can never be used by the tests.

Without the variable, only the pure unit tests run (database tests are skipped).

## Results recorded on 2026-11-27

Environment: Windows 11, Python 3.12.10, embedded PostgreSQL 16.2 (`pgserver`), no ClamAV, no `.env`.

| Check | Result |
|---|---|
| `pytest tests/reality` | **62 passed** (37 unit, 25 API/worker/pairing against real PostgreSQL) |
| Regression snapshot of the existing app: every parameterless GET route, signed out and signed in as a seeded user, before vs after | **34/34 routes identical status codes** (re-checked after the pairing feature). No route added or removed apart from `/reality*` |
| Existing app import plus `init_db()`, `create_studio_tables()` and `start_reality()` on a fresh database | Passes |
| Browser check (built-in browser, local dev server) | Dashboard; create project; add furniture with free-spot placement; select; edit properties; surface material; measured size; undo/redo; AI designer reports gateway unavailable. **Two bugs found and fixed:** HTML `step` validation silently blocked the properties form; new items stacked on top of each other |

## Unity core (C#), recorded 2026-11-27

`dotnet test unity/LionexReality/DotNetTests` with .NET SDK 8.0.428: **29 passed** (23 unit, 6 live against the Flask dev server with PostgreSQL, including end-to-end headset pairing through the browser's CSRF-protected endpoint). See `REALITY_UNITY_SETUP.md`.

## Baseline: pre-existing issues (not caused by Reality)

On a fresh database, the existing app's own schema setup does not create the `reels` table or the `posts.views` column. Signed-in `/dashboard`, `/feed`, `/following`, `/trending` and `/reels` therefore raise `UndefinedTable` or `UndefinedColumn`, both before and after this change. The production database probably got these from a manual migration that isn't in the repository. `/api/gifs/*` returns 503 without a GIPHY key, and `/auth/callback` raises a state mismatch when called directly; both are expected.

`test.py` is a patch script, not a test, and was not run. `security_test.py` needs a running server, a `.env` and a live database, so it was not run.

## Not tested

- Real reconstruction providers (none configured)
- ClamAV scanning end to end (ClamAV is not installed on Windows)
- Gunicorn on Linux and `wsgi.py` startup under gunicorn
- Upload of large real phone videos (only synthetic 4–7 s clips were tested)
- Unity Runtime/VR/Editor assemblies in the Editor, and VR on hardware (no Unity Editor here)
- Mobile layout (CSS breakpoints exist; not checked on a device)
