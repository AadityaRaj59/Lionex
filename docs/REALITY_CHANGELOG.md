# Lionex Reality — Changelog

## 2026-11-27: Real furniture models and provider research

**Added:** 140 GLB models from the Kenney Furniture Kit 2.0 (CC0, `static/reality/models/kenney-furniture/`, 2.3 MB, licence included); 15 new catalog items (kitchen, bathroom, appliances, living); 40 of 42 catalog items now render as real models, fitted to their catalog size, in both the web viewer and Unity (Unity path unverified); a provider research and recommendation section in `REALITY_PROVIDER_SETUP.md`.

**Tests:** Python 63 passed (+1 catalog-model check); C# 29 passed (catalog model URL parsing, plus a live GLB download from the server); browser check of the real models.

## 2026-11-27: Headset pairing

**Added:** `services/reality/pairing.py`, `reality_pairings` table, `POST /reality/api/projects/<id>/pair`, `POST /reality/api/client/pair/start`, `POST /reality/api/client/pair/poll`, a "Pair headset" field in the workspace's Unity dialog, Unity `PairingClient` (core), `RealityServerConfig`, pairing in `RealityApp` and the desktop panel, and an in-headset code display in `VrSupport`.

**Tests:** Python 62 passed (+4 pairing); C# 29 passed (+3 unit, +1 live end to end); browser check of the pairing field; existing routes 34/34 unchanged.

## 2026-11-27: Unity app source (Phases 4 and 7, unverified)

**Added:** `unity/LionexReality/`: package manifest, four assemblies (Core with no engine dependency, Runtime, VR, Editor), EditMode tests with a real server revision as fixture, and a `DotNetTests` project to run the core tests without Unity.

**Verified:** the engine-free core compiles (C# 9, warnings as errors). 20/20 unit tests and 5/5 live tests against the real Flask server pass, and a mutation check confirmed the rotation tests catch a broken conversion.
**Not verified:** compilation of the Runtime/VR/Editor assemblies, package resolution, any run in the Editor or on a headset.
**Existing features affected:** none (no file outside `unity/` and `docs/` changed).

## 2026-11-27: Phases 0–3, part of 6 (backend, web UI, scene editing)

Built in a clone of `github.com/aman-barnwal/Lionex` at `46ce840`. **Not committed.**

**Added:** `models/reality.py`, `services/reality/` (12 files), `routes/reality.py`, `templates/reality/` (2), `static/js/reality_dashboard.js`, `static/js/reality_workspace.js`, `static/css/reality.css`, `static/vendor/three/` (three.js 0.187.0, MIT), `tests/` (Reality tests), `docs/REALITY_*.md`.

**Modified:** `run.py` (+4 lines), `wsgi.py` (+3), `templates/components/sidebar.html` (+1 nav item), `.gitignore` (+1 rule).

**Existing features affected:** none observed. 34 of 34 existing GET routes return the same status signed out and signed in (see `REALITY_TESTING.md`).

**Tests:** 58 passed.
