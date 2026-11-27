# Lionex Reality — Known limitations

## Remaining work and who has to act

| Item | Why it isn't done | Who / what is needed |
|---|---|---|
| Compile and run the Unity Runtime/VR/Editor assemblies; fix package versions | No Unity Editor on the build machine | Open `unity/LionexReality` in Unity 6 LTS and follow `REALITY_UNITY_SETUP.md` |
| VR on real hardware (PC VR, Quest build) | No headset or Unity here | A device plus an Android/OpenXR build |
| 3D reconstruction / object-generation providers | Research is done: MakeSplat recommended for rooms, Meshy for objects. Licences and costs need confirming; paid APIs need approval | Owner confirms terms, creates accounts and supplies API keys; then the adapters get written. See `REALITY_PROVIDER_SETUP.md` |
| Charging credits for Reality | No existing debit rule (MyStudio never debits either) | Owner decides the prices and rules |
| Gaussian-splat rendering in Unity | Needs a third-party renderer; licence must be checked | Owner approves a renderer |
| Production deployment | Needs your hosting, ClamAV, persistent storage | See `REALITY_DEPLOYMENT.md` |
| Pre-existing Lionex bugs (studio worker `user`, missing `reels` / `posts.views` setup, `requirements.txt`) | Outside Reality's scope; changing existing code needs approval | Owner approval to fix (see the audit, §3) |

## Pending (not built)

- **Unity app and OpenXR VR** (Phases 4 and 7): source exists in `unity/LionexReality`. The core is compiled and tested against the live server, but the Unity-specific layers have **not been compiled or run**. Headset pairing is built and tested on the server and in the core; Gaussian-splat rendering is not built. See `REALITY_UNITY_SETUP.md`.
- **Reconstruction and 3D-generation providers** (Phase 5): only the interface exists. Every job currently ends `blocked / provider_not_configured`.
- **Billing**: Reality usage is recorded in `reality_generation_usage` but no credits are charged. The existing MyStudio code never debits wallets either, so there is no existing rule to follow. Needs an owner decision.
- **Text-to-3D object generation**: no endpoint yet. `object_model` assets and `add_object` with `asset_id` already work once a provider produces them.

## Current behaviour to be aware of

- Without a reconstruction, the 3D view is a **catalog preview** on an unmeasured floor unless the user enters measurements. 40 of 42 catalog items use real low-poly models (Kenney Furniture Kit, CC0) scaled to typical catalog sizes; the chandelier and stage remain boxes. The models are stylised, not photoreal.
- Browser Gaussian-splat display is a **point preview only**. Full splat rendering is planned for Unity.
- Coverage checks are heuristics (sharpness, perceptual-hash de-duplication, counts). They are not a geometric coverage measurement.
- Walls, floor and ceiling are only drawn after the user enters measured dimensions.
- Revisions store the full scene each time. That's fine for thousands of edits per project; very large scenes may later need delta storage.
- Redo follows the newest branch after an undo-then-edit. Older branches stay in the history but aren't navigable from the UI.
- Export bundles are built synchronously in the request. Very large reconstructions may need a background job.
- Uploads are buffered by Werkzeug (temp files) before scanning. Chunked or resumable upload isn't implemented.
- Frame extraction uses ffmpeg's fixed-rate sampling, at most 2 fps.

## Pre-existing Lionex issues found during the audit (not changed)

See `REALITY_ARCHITECTURE_AUDIT.md` §3: the studio worker reads `user` unquoted (the database role, not the column); credits are never debited; `requirements.txt` is missing `psycopg` and `flasgger`; a fresh database lacks `reels` and `posts.views`; `_ensure_column` assumes the `public` schema.
