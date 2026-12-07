# Responsive Mobile UI & Secure Workstation Access

## 1. Responsive Mobile & Tablet UI
The React workspace adapts across desktop (`1280x800`), tablet (`768x1024`), and phone (`390x844`) viewports cleanly with zero horizontal overflow (`documentElement.scrollWidth <= window.innerWidth`):
- **Adaptive Shell**: Below `960px`, the persistent left sidebar collapses into a keyboard-accessible slide-over navigation drawer (`Open navigation menu` / `Escape` dismissible).
- **Mobile Data Presentation**: Below `640px`, dense transaction and investigation tables swap cleanly from `.desktop-table-only` tables into stacked `.mobile-cards-only` cards keeping all scores, `[SIM]` badges, and status dropdowns scannable without pinching or zooming.
- **Touch Target Floor**: Buttons, form controls, select inputs, and navigation links expand cleanly to `>= 44px` minimum height under `@media (max-width: 640px)`, verified automatically in Playwright (`sentinel.spec.ts`).

## 2. Network Binding Hardening
[`docker-compose.yml`](../docker-compose.yml) binds local services strictly to loopback by default so the surveillance platform is **never** accidentally exposed to untrusted LAN interfaces (`0.0.0.0`):
- **Backend API**: `127.0.0.1:9999:8000` (fixed loopback binding)
- **Frontend Proxy**: `${FRONTEND_BIND_HOST:-127.0.0.1}:6680:5173` (loopback default)

Verified via live socket inspection (`ss -tlnp`):
```text
LISTEN 0 4096 127.0.0.1:9999 0.0.0.0:*
LISTEN 0 4096 127.0.0.1:6680 0.0.0.0:*
```

## 3. Remote Workstation Control (`agy remote-control`)
Antigravity Remote Control is configured and running persistently on this workstation:
- Verified via `agy remote-control status`:
  - `Daemon status: active` (`antigravity-cli-daemon.service`, systemd user unit active since `Sun 2026-12-06 16:53:43 IST`)
  - `Instance name: trade-sentinel-workstation` (accessible via authenticated Google account at `https://antigravity.google.com`)

## 4. Browser Access from Mobile Devices (Current State & Prerequisites)
Because external tunneling software (**`tailscale`**, **`cloudflared`**, **`ngrok`**, and host `caddy`/`nginx` binaries) is **not installed** on this Linux host, no third-party public HTTPS URL is exposed automatically.

To view the running Trade Sentinel AI web dashboard securely from a mobile browser outside this machine, use one of two sanctioned encrypted paths:

### Option A — Private SSH Port Forward (Zero External Exposure, Available Now)
Forward localhost port `6680` over authenticated SSH:
```bash
ssh -N -L 6680:127.0.0.1:6680 <user>@<workstation-host>
```
Then open `http://localhost:6680` in the remote browser. Because Vite/Nginx proxies `/api/` and `/health` internally inside Docker, forwarding `6680` exposes both dashboard UI and SSE simulation streams cleanly over encrypted SSH.

### Option B — Private Overlay Network (Requires Installing Tailscale / Cloudflare Tunnel)
1. Install Tailscale or `cloudflared` cleanly via system package manager with user approval.
2. Point authenticated HTTPS termination strictly at `http://127.0.0.1:6680` (do **not** bind `9999` or Docker ports to `0.0.0.0`).
3. Update root `.env` `CORS_ORIGINS` with the exact HTTPS origin (`https://<device>.<tailnet>.ts.net`) if accessing directly, and never disable login rate limiting or expose unauthenticated endpoints publicly.
