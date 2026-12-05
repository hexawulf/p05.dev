# Security Audit — `hexawulf/p05.dev` (2026-12-05)

- **Auditor:** Automated security review (S+ release gate)
- **Baseline commit:** `e07b67e` (`main`, v1.0.0)
- **Scope:** FastAPI v1 & v2 routes (`app/api.py`, `app/api_v2.py`), Pydantic schemas & statistical engines (`app/stats/*`), Matplotlib PNG plotters (`app/plotting.py`, `app/stats/export_png.py`), static frontend & CSP (`static/*`), reverse proxy template (`nginx-probplots.piapps.dev`), service/install scripts (`scripts/*`, `probplots-web.service`), GitHub Actions & supply chain (`.github/workflows/*`, `requirements*.txt`).

## Summary

| Severity | Found | Fixed | Accepted |
|---|---:|---:|---:|
| Critical | 0 | 0 | 0 |
| High | 0 | 0 | 0 |
| Medium | 5 | 5 | 0 |
| Low | 2 | 1 | 1 |
| **Total** | **7** | **6** | **1** |

## Findings

### SEC-001 — Unbounded `PngExportRequest.payload` DoS vector
- **Severity:** Medium
- **Location:** `app/stats/schemas.py:358-364`, `app/stats/export_png.py:71-160`
- **Detail:** `POST /api/v2/export/png` accepts an arbitrary `payload: dict[str, Any]` with no length limits on `curves`, `shade`, `markers`, `edges`, `x`/`y` scatter points, or `matrix` dimensions. A crafted request can pass hundreds of thousands of points or a massive matrix to Matplotlib Agg, exhausting CPU/RAM.
- **Status:** **FIXED** — Added `@model_validator` bounds on `PngExportRequest` (max 10 curves/polygons, max 2,000 points per series, max 20 markers, max 500 histogram edges, max 20×20 heatmap matrix, finite values only) with regression tests in `tests/test_security_fixes.py`.

### SEC-002 — Unbounded `pairs` query parameter in `/api/joint` and `/plot/heat/joint`
- **Severity:** Medium
- **Location:** `app/api.py:151-170, 441-456, 661-671`
- **Detail:** `_parse_joint_pairs` parses arbitrarily many `x,y,p` triples. `plot_heat_joint` allocates a dense `len(ys) × len(xs)` float64 NumPy matrix, allowing a large query string with distinct coordinates to trigger high memory/CPU usage.
- **Status:** **FIXED** — Capped `pairs` length at 16,384 chars, max 400 triples, and max 20 distinct X / 20 distinct Y values in `_parse_joint_pairs` with regression tests in `tests/test_security_fixes.py`.

### SEC-003 — Unbounded column width in `ChiSqTestRequest.table` and raw string length in `AnovaTestRequest.groups_raw`
- **Severity:** Medium
- **Location:** `app/stats/schemas.py:225, 256`
- **Detail:** `ChiSqTestRequest.table` capped row count (`max_length=20`) but not column count per row; `AnovaTestRequest.groups_raw` accepted `list[dict[str, str]]` with no per-group `values` length cap.
- **Status:** **FIXED** — Added Pydantic validators capping contingency table width to `<= 20` columns and ANOVA raw group `values` to `<= 200,000` chars (`label <= 60` chars) with regression tests.

### SEC-004 — Unnecessary credentialed CORS header and overly broad methods/headers in nginx template
- **Severity:** Medium
- **Location:** `nginx-probplots.piapps.dev:7-10, 42-46`
- **Detail:** The nginx template emits `Access-Control-Allow-Credentials "true"` alongside `Access-Control-Allow-Origin $cors_allow_probplots` and allows `PUT, PATCH, DELETE` + `Authorization, X-CSRF-Token`, even though p05.dev is stateless with no cookies or authentication. While the `map` regex strictly anchors `https://probplots.piapps.dev` (preventing arbitrary Origin reflection), credentialed CORS on a stateless API is unnecessary attack surface and omits `p05.dev`.
- **Status:** **FIXED** — Removed `Access-Control-Allow-Credentials`, restricted `Access-Control-Allow-Methods` to `GET, POST, OPTIONS` and `Access-Control-Allow-Headers` to `Content-Type`, and anchored the allowlist to `^https://(p05\.dev|probplots\.piapps\.dev)$` in the repo template.

### SEC-005 — CSP header applied only to `/`
- **Severity:** Medium
- **Location:** `app/api.py:138-143`
- **Detail:** `add_security_headers` only set `Content-Security-Policy` when `request.url.path == "/"`, leaving `/api/*`, `/plot/*`, `/healthz`, and `/about` without a CSP header.
- **Status:** **FIXED** — Applied `default-src 'none'; frame-ancestors 'none'` CSP on all non-root, non-OpenAPI-docs routes while keeping the strict `default-src 'self'` CSP on `/` and preserving `/docs` usability.

### SEC-006 — Hardcoded operator username and home path in tracked systemd unit and script
- **Severity:** Low
- **Location:** `probplots-web.service:7,9,12,13`, `scripts/make-systemd.sh:13,15,18,19`
- **Detail:** Public repository files contained a hard-coded install path under the operator's home directory and a fixed service user.
- **Status:** **FIXED** — Replaced with `<INSTALL_DIR>` / `<APP_USER>` placeholders in `probplots-web.service` and dynamic `APP_DIR` / `APP_USER` variables in `scripts/make-systemd.sh`.

### SEC-007 — FastAPI `/docs` Swagger UI uses default CDN assets
- **Severity:** Low
- **Location:** `app/api.py:111` (FastAPI default `/docs`)
- **Detail:** Swagger UI loads JS/CSS from `cdn.jsdelivr.net`.
- **Status:** **ACCEPTED** — `/docs` is read-only OpenAPI documentation on a stateless app with no cookies, sessions, or user data.

## Controls Verified Passing
- **No auth / no database / no cookies / no file uploads:** Confirmed stateless.
- **Static frontend CSP hygiene:** Verified by `tests/test_v2_api_and_csp.py` and Playwright `securitypolicyviolation` listener (0 violations).
- **XSS / DOM injection:** All dynamic text interpolated into `innerHTML` uses `escHtml()` or `textContent`; URL state parser validates enums and finite numbers.
- **Supply chain:** GitHub Actions SHA-pinned with `persist-credentials: false`, read-only top-level permissions, hash-locked `requirements.lock` / `requirements-dev.lock`, `pip-audit --strict` reports 0 known vulnerabilities.
