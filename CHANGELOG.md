# Changelog

All notable changes to `p05.dev` (formerly `probplots-web`, [github.com/hexawulf/p05.dev](https://github.com/hexawulf/p05.dev)) are documented in this file.

## [1.1.0] - 2026-12-05

Folded `hexawulf/probplots` into `p05.dev`, minimized v1 helpers, added Playwright E2E + security audit + hash-locked installs + tag-driven releases, polished mobile/desktop UI, and added CSV export & simulator permalinks.

### Added
- **Vendored `JointDist` (`app/stats/joint.py`):** Merged `stats_helper/joint_dist.py` from `hexawulf/probplots@45af93b` directly into `app/stats/` with full type annotations and hand-computed unit tests (`tests/test_joint.py`). No sibling `probplots` directory is required at runtime or in CI.
- **Hash-Locked Dependencies (`requirements.lock`, `requirements-dev.lock`):** Universal SHA-256 hash locks compiled via `uv pip compile --generate-hashes --universal --python-version 3.14` (folding Dependabot floor bumps #7–#11). CI and `scripts/install.sh` now install with `pip install --require-hashes`.
- **Browser E2E & Accessibility Gate (`tests/e2e/`):** Playwright suite verifying all 4 workspaces + Joint Matrix, SVG rendering, About modal (version, author, release-notes link), keyboard shortcuts, 0 CSP violations, 0 serious/critical `axe-core` WCAG 2.1 AA violations (light & dark, 1440 px & 390 px), and 390 px overflow/hit-tests, plus a dedicated CI `e2e` job.
- **Security Audit & Fixes (`docs/security/SECURITY_AUDIT_2026-12-05.md`):** Audited all v1/v2 routes, PNG export, CSP, nginx template, and scripts; bounded `PngExportRequest.payload` arrays/matrices (SEC-001), capped `_parse_joint_pairs` length & support (SEC-002), capped `ChiSqTestRequest` columns & `AnovaTestRequest` raw text (SEC-003), dropped credentialed CORS in `nginx-probplots.piapps.dev` (SEC-004), added strict CSP on API/non-root responses (SEC-005), and parameterized systemd/script paths (SEC-006), all with regression tests (`tests/test_security_fixes.py`).
- **Tag-Driven Release Workflow (`.github/workflows/release.yml`):** Runs the full gate (`ruff check`, `ruff format --check`, `pytest`, `e2e`, `pip-audit --strict` on `requirements.lock`, version/CHANGELOG checks) before publishing a source tarball, CycloneDX 1.5 SBOM (`scripts/generate-sbom.py`), `SHA256SUMS`, and `actions/attest-build-provenance` attestation, guarded by contract tests (`tests/test_release_workflow.py`).
- **Golden v1 Regression Suite (`tests/test_golden.py`, `tests/golden/`):** 79 golden fixtures locking all v1 JSON & PNG routes and v2 OpenAPI paths.
- **CSV Export:** RFC 4180 + formula-injection-safe CSV export across Explorer, Inference, Fitting, and Simulators.
- **Simulator Permalinks:** `Copy Share Link` now persists and restores CLT parameters and Joint Matrix values in URL query params.
- **CI & Formatting:** Added `ruff format --check .`, Dependabot (pip + Actions), and `SECURITY.md`.

### Changed
- **Minimized v1 Compatibility Layer:** Refactored `app/dlbdss_core.py` to delegate to `app.stats.distributions._build_frozen` and deduplicated `app/plotting.py` (−213 LOC total) with 0 golden fixture changes.
- **UI & Mobile Polish:** Fixed 390 px topbar wordmark clipping, converted mobile workspace tabs to a compact 2×2 grid, eliminated segmented-bar trailing whitespace, formatted Explorer bound display values cleanly, underlined inline text links for WCAG 2.1 AA compliance, and added a Release Notes button in the About modal.

### Removed
- **Removed `PROBPLOTS_HELPER_DIR` and `PROBPLOTS_STUB`:** Deleted the `sys.path` sibling lookup, fallback stub, and CI `probplots` checkout now that `JointDist` is vendored in `app/stats/joint.py`.
- **Dropped `bin/dlbdss` CLI:** The standalone course CLI from `hexawulf/probplots` was not ported; all distribution queries, inequalities, CLT, joint analysis, and plotting are available via the p05.dev web UI and OpenAPI endpoints.
- **Removed `UPGRADE_PLAN.md`:** Deleted the completed v1.0.0 build plan.

## [1.0.0] - 2026-11-25

### Added
- **`p05.dev` Statistical Workbench & Brand Identity:** Graduated from a thin DLBDSS wrapper to a standalone interactive workbench with the canonical 256×256 teal `static/favicon.svg`, Swiss-minimalist light/dark themes (`static/css/workbench.css`), zero-build ES modules (`static/js/`), and an α = 0.05 Standard Normal two-tailed hero default.
- **`/api/v2/*` Modular SciPy Engine (`app/stats/`, `app/api_v2.py`):**
  - **14 Distributions:** Normal, Student's *t*, $\chi^2$, *F*, Exponential, Uniform, Gamma, Beta, Log-Normal, Binomial, Poisson, 0-indexed Geometric, Negative Binomial, and Hypergeometric with `sf`/`isf` extreme-tail precision, quantile inversion, and up to 3-curve overlays.
  - **Hypothesis Testing, CIs & Power:** 1/2-sample *z*/Student/Welch *t* (raw or summary + Cohen's *d*), 1/2-proportion *z* with Wilson score CIs and lift, Power vs. *n* / MDE curves, $\chi^2$ GOF & $R \times C$ independence (Cramér's *V*, adjusted residuals), and One-Way ANOVA ($\eta^2$, $\omega^2$).
  - **Data & MLE Fitter:** Raw data parser, descriptives, $1.5 \times \text{IQR}$ outliers, Freedman–Diaconis/Sturges/Scott/manual histogram + Gaussian KDE, MLE fitting ranked by AIC & KS test, and Q-Q coordinates.
  - **Simulators & Joint Matrix:** CLT sampling lab (6 populations) and standalone discrete $(X, Y)$ joint distribution analyzer with mutual information, marginals, and conditionals.
- **Developer DX & Exports:** Interactive SVG chart with pointer-captured draggable bound handles, URL state sharing, Python/R/LaTeX/`curl` snippet drawer, keyboard shortcuts (`1`–`4`, `/`, `d`, `c`, `r`, `?`), lossless SVG export, and CSP-safe 2× Retina backend PNG export (`POST /api/v2/export/png`).
- **Verification Suite:** Added `requirements-dev.txt` and `tests/test_v2_*.py` covering numerical accuracy against `scipy.stats`, deep-tail precision, static CSP hygiene, and WCAG 2.1 AA contrast ratios.

### Preserved
- **100% v1 Backwards Compatibility:** All existing `/api/*`, `/plot/*`, `/healthz`, `/about`, and `/docs` contracts remain intact under the `v1 Legacy` and `System` OpenAPI tags.

## [0.3.0] - 2026-11-24

### Added
- **Fleetwide Teal UI Refresher & Dark Mode:** Replaced external `cdn.tailwindcss.com` with self-hosted `static/styles.css`, `static/app.js`, `static/theme-init.js`, and canonical teal `static/favicon.svg` (zero external origins, WCAG AA contrast across light & dark themes).
- **Tabbed Calculator Workspace:** Organized Normal, Binomial, Poisson, Geo/Exp/Unif, CLT & Bounds, and Joint (X, Y) into focused two-column workspaces with unified parameter bars, decimal precision selector (`2 / 4 / 6 / Full` d.p.), copy-result buttons, PNG downloads, and Casio FX-991EX keystroke tips.
- **Interactive Discrete Joint Builder:** Added live editable contingency table synced with `x,y,p;...` pairs, `Σp` validation badge, one-click Normalize, preset distributions, formatted marginals & conditionals (`P(X|Y)`, `P(Y|X)`), and annotated teal heatmaps.
- **Expanded API Endpoints:** Added `/api/norm/pdf`, `/api/norm/interval`, `/api/pois/atleast`, `/api/pois/between`, `/api/geom/cdf`, `/api/exp/pdf`, `/api/exp/inv`, `/api/unif/pdf`, `/api/ineq/markov`, and `/api/ineq/chebyshev`, plus optional `?theme=light|dark`, shading, and bar highlighting on plot endpoints.
- **Security & Testing:** Added `HEAD` support for `/` and `/healthz`, strict CSP & security headers middleware, `requirements.txt`, `pyproject.toml`, and `tests/` (`pytest` unit + API + PNG plot suite).

### Fixed
- Resolved hardcoded `/home/zk/projects/probplots-web/static/index.html` path in `app/api.py` using `Path(__file__)`; added `PROBPLOTS_HELPER_DIR` + sibling `../probplots` auto-lookup and replaced bare `raise` (`PLE0704`) in fallback stub.
- Fixed off-by-one math bug in `plot_geometric_pmf` (0-indexed failures before first success now matches `geom_pmf` and axis label).
- Replaced global `matplotlib.pyplot` state with thread-safe OO `Figure` + `FigureCanvasAgg` and added strict input validation and upper bounds on simulation/discrete plot parameters.
- Fixed unhandled JS fetch errors with inline `role="alert"` banners and fixed About modal centering & backdrop dismissal.

### Removed
- Deleted unused dead module `app/utils_plot_png.py`, obsolete v1 build prompt `plan.md`, and unused imports in `app/dlbdss_core.py`.
- Removed third-party `https://cdn.tailwindcss.com` runtime dependency and stale `containeryard.org` CORS allowlist entry in `nginx-probplots.piapps.dev`.

## [0.2.0] - 2025-11-09

- Initial FastAPI wrapper, calculator dashboard UI, About modal, `/api/joint` integration, Poisson PMF, Binomial shortcuts, worked examples, and `/plot/png/*` endpoints.
