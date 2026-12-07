# Security Policy

## Supported Versions
| Release / Branch | Security Status | Notes |
| :--- | :--- | :--- |
| `v1.2.x` (`feat/v1.2-*` prep) | **Active** | Pre-release DX, CI (`CodeQL`, `Dependabot`), updated `pytest 9.2.0` (`0` Python CVEs), loopback port hardening |
| `v1.1.x` (working tree staging) | **Active** | Bounded SSE concurrency (`MAX_GLOBAL_ACTIVE=2`, `MAX_USER_ACTIVE=1`, `MAX_SUBSCRIBERS_PER_SESSION=5`), `127.0.0.1` port binding |
| `v1.0.0` (`eb6de87`) | **Supported Baseline** | Production-hardened rate limiting, PBKDF2-HMAC-SHA256 (`260k`), OWASP ZAP verified |

---

## Implemented Security Controls
- **Authentication & Rate Limiting**: Passwords hashed via `PBKDF2-HMAC-SHA256` (`260,000` iterations + random salts); constant-work dummy hashing on unknown users mitigates timing user enumeration; sliding-window limiter caps `/api/v1/auth/login` (`20/60s` per IP, `10/60s` per username -> `HTTP 429` + `Retry-After`).
- **RBAC Enforcement**: Server-side FastAPI dependencies (`require_roles`) enforce `viewer`, `analyst`, and `admin` scopes on every protected route; JWTs (`HS256`) live in browser `sessionStorage` (`Authorization: Bearer` header—never passed in SSE URL query strings).
- **Production Secret Guard**: Startup rejects default/dev `JWT_SECRET_KEY` and weak seeded credentials when `APP_ENV=production`.
- **CSV & HTTP Hardening**: `5 MB` / `5,000`-row upload limits, NUL-byte and malformed UTF-8 rejection, CSV spreadsheet formula prefix neutralization (`=`, `+`, `-`, `@`), `server_tokens off`, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Permissions-Policy`, and `script-src 'self'` CSP in [`frontend/nginx.conf`](frontend/nginx.conf).
- **Local Network Hardening**: Default Docker port mappings bind strictly to loopback (`127.0.0.1:9999:8000` and `${FRONTEND_BIND_HOST:-127.0.0.1}:6680:5173`).

---

## Dependency Audit Disclosure
- **Python (`pip-audit --skip-editable`)**: **0 known vulnerabilities** across backend runtime & dev dependencies (`pytest 9.2.0` resolves `PYSEC-2026-1845` on `pytest 8.4.2`).
- **Frontend (`pnpm audit --audit-level=low`)**: **0 known vulnerabilities** across both runtime production and dev dependencies (`vitest 4.1.12` resolves the 15 prior upstream advisories in `vitest 2.1.9` / `tinypool 1.1.1` / transitive `vite 5.4.21`).

---

## Reporting a Vulnerability
Do **not** disclose potential security vulnerabilities in public GitHub issues.

1. Open a private advisory via GitHub Security Advisories (`https://github.com/Sai-shashank-2005/trade-investigation-platform/security/advisories/new`).
2. Include reproduction steps, affected component/version, and minimal proof-of-concept payload (never real personal/financial data).
3. You will receive an initial triage acknowledgement once reviewed, followed by coordinated remediation and advisory credit if desired.
