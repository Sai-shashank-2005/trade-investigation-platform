# OWASP ZAP Dynamic Security Scan Report

- **Scanner**: `ghcr.io/zaproxy/zaproxy:stable` (Docker)
- **Targets**:
  - Frontend SPA / Nginx Proxy: `http://127.0.0.1:6680` (`zap-baseline.py`)
  - Backend FastAPI OpenAPI Surface: `http://127.0.0.1:9999/openapi.json` (`zap-api-scan.py`, 21 imported OpenAPI operations)
- **Raw Artifacts**:
  - `benchmarks/zap/zap_frontend.json`, `benchmarks/zap/zap_frontend.html`
  - `benchmarks/zap/zap_backend_api.json`, `benchmarks/zap/zap_backend_api.html`

## 1. Summary Results

| Target | Scan Type | High / Critical | Medium | Low | Informational | Passive/Active Checks Passed | Exit Status |
|---|---|---:|---:|---:|---:|---:|---|
| Frontend (`http://127.0.0.1:6680`) | Baseline Passive | 0 | 1 | 3 | 2 | 64 | `2` (WARN only, 0 FAIL) |
| Backend API (`http://127.0.0.1:9999/openapi.json`) | OpenAPI Active + Passive | 0 | 0 | 1 | 4 | 119 | `2` (WARN only, 0 FAIL) |

## 2. Backend OpenAPI Scan Findings (`119 PASS`, `0 FAIL`)
All active injection and exploitation probes passed with zero vulnerabilities found, including SQL Injection (`40018`-`40027`), Reflected/Persistent/DOM XSS (`40012`, `40014`, `40026`), Remote OS Command Injection (`90020`, `90037`), Server-Side Template Injection (`90035`, `90036`), Path Traversal (`6`), CRLF Injection (`40003`), XXE (`90023`), `.env` Leak (`40034`), and Spring4Shell/Log4Shell (`40043`, `40045`).

| Alert | Risk (Confidence) | Instances | Disposition |
|---|---|---:|---|
| Cross-Origin-Resource-Policy Header Missing or Invalid (`90004`) | Low (Medium) | 2 | `Cross-Origin-Resource-Policy: same-site` is set for cross-port `:6680` -> `:9999` local development compatibility (`same-origin` would block non-proxied origin reads) |
| A Client Error response code was returned by the server | Informational (High) | 61 | Expected 400/401/403/422 rejections during active malformed fuzzing |
| Authentication Request Identified | Informational (Low) | 2 | `/api/v1/auth/login` recognized |
| Non-Storable / Storable and Cacheable Content | Informational (Medium) | 6 | Standard JSON API caching metadata |

## 3. Frontend Baseline Scan Findings (`64 PASS`, `0 FAIL`)
Nginx security headers were hardened in `frontend/nginx.conf` (`server_tokens off`, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy`, `Permissions-Policy`, and strict `script-src 'self'` CSP), reducing warnings from 9 pre-hardening to 4 WARN-NEW groups (`0 FAIL`).

| Alert | Risk (Confidence) | Instances | Disposition |
|---|---|---:|---|
| CSP: `style-src unsafe-inline` (`10055`) | Medium (High) | 3 | Intentional for Vite/Recharts inline SVG styling; `script-src 'self'` strictly disallows inline scripts & `object-src`/`base-uri` bypasses |
| Cross-Origin-Embedder-Policy / COOP / CORP Header Missing (`90004`) | Low (Medium) | 11 | Optional Spectre isolation headers; omitted intentionally so cross-origin local asset/API tests work cleanly |
| Modern Web Application / Storable & Cacheable Content | Informational (Medium) | 8 | Static Vite bundle assets |
