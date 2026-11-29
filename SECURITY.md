# Security Policy

## Supported Versions

| Version | Supported          |
| ------- | ------------------ |
| 1.0.x   | :white_check_mark: |
| < 1.0   | :x:                |

## Reporting a Vulnerability

Please do **not** open a public GitHub issue for a security problem (for
example a request that hangs or exhausts the server, a CSP or header
regression, or script injection through a shared URL).

Report it privately through GitHub Security Advisories
(**Security → Advisories → Report a vulnerability**) or by email to
`dev@0xwulf.dev`. Include:

- A description of the problem and its impact
- Steps to reproduce: the request, URL or shared link
- The p05.dev version (footer or `/about`) and your browser

You can expect an acknowledgement within 72 hours.

## Security Architecture

- **No accounts, no stored data:** the app has no login, database, cookies or
  file uploads. Every calculation is a stateless request; shared links keep
  their state in the URL only.
- **Bounded inputs:** every `/api/v2/*` request body is a Pydantic v2 model
  with finite-float checks and upper limits on sizes, counts and list
  lengths, so a request cannot ask for unbounded work.
- **Strict headers:** the FastAPI middleware sends
  `Content-Security-Policy: default-src 'self'`, `X-Content-Type-Options`,
  `X-Frame-Options: DENY` and `Referrer-Policy: no-referrer`. All scripts,
  styles and fonts are self-hosted; a test fails the build if the HTML or JS
  gains inline styles, inline scripts or `data:` images that the CSP would
  block.
- **Minimal server:** uvicorn binds to `127.0.0.1` behind nginx, which
  terminates TLS.
- **Supply chain:** GitHub Actions are pinned to commit SHAs and kept current
  by Dependabot (pip + Actions). CI runs `ruff`, the pytest suite against the
  real `stats_helper` package, and `pip-audit` on the production
  requirements.
