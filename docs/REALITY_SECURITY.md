# Lionex Reality — Security

| Threat | Control | Tested |
|---|---|---|
| Reading or changing another user's project | Every query filters on `owner`; foreign ids return 404 | `test_other_users_cannot_touch_a_project` (13 endpoints) |
| CSRF on cookie-authenticated API | Existing `CSRFProtect`; the Unity Bearer API is exempt (browsers never send that header by themselves) | `test_csrf_enforced_on_cookie_api_but_not_bearer_api` |
| Stolen or forged Unity token | itsdangerous signature with `SECRET_KEY`, separate salt, 1 h TTL, scoped to one owner and project; useless on the cookie API | `test_client_token_flow`, unit token tests |
| Headset pairing abuse | 8-character codes from a 31-symbol alphabet (~8.5e11 possibilities), 10-minute expiry, claim rate limit 10/min per user, single claim, token delivered once, only hashes stored, separate device secret required to collect the token | `test_headset_pairing_flow`, `test_pairing_*`, C# `HeadsetPairingEndToEnd` |
| Asset hot-linking or guessing | Private storage outside `/static`; signed, expiring, owner-bound links; `Cache-Control: private, no-store` | `test_signed_download_link_is_owner_bound_and_tamper_proof` |
| Malicious uploads | ClamAV through the existing `scan_upload`, **fail closed** (503 if the scanner is missing); content-based format detection; Pillow decompression-bomb cap; size, count and duration limits; route-level body limit | `test_malware_scanning_fails_closed`, `test_upload_rejects_non_images_by_content`, `test_video_too_long_is_rejected` |
| Path traversal | Storage keys built server-side from random ids; `path_for` refuses anything outside the root | `test_storage_refuses_traversal` |
| Zip bombs, traversal or symlinks in provider output | `safe_extract_zip`: limits on file count, total size and per-entry size, no symlinks or escapes | `test_safe_extract_*` |
| SSRF through provider output URLs | HTTPS only, per-provider host allow-list, private/loopback addresses refused, no redirects, size cap | Not covered by tests (no live provider) |
| AI operations doing harmful things | The plan is JSON data; closed operation set; unknown keys rejected; numeric bounds; AI cannot set measurements; dry-run before showing; the user applies it | `test_invalid_operations_are_rejected`, `test_redesign_rejects_bad_plans` |
| XSS through names or prompts | The UI uses `textContent` only; Jinja autoescape; control characters stripped server-side | Code review |
| Abuse | Per-user Flask-Limiter limits on create, upload, reconstruct, redesign, export and token; active-job cap; project cap | Limits set; `test_cancel_and_active_job_limit` |
| Inconsistent billing after failures | Usage is reserved when a job is created and settled atomically when it ends (consumed or released) | `test_without_provider_job_is_blocked_honestly`, `test_cancel_and_active_job_limit` |

## Configuration notes

- `REALITY_REQUIRE_MALWARE_SCAN=false` turns scanning off. It is meant for local development only, and every unscanned upload is logged as a warning. **Never set it in production.**
- Provider keys belong in the server environment only. They are never sent to Unity or the browser.
- `SECRET_KEY` signs both sessions and Reality tokens. Rotating it logs out every user and invalidates all Unity tokens and download links.
