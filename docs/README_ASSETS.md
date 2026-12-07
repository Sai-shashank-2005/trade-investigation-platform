# README Assets & Demonstration Media Inventory

## 1. Brand Vector & Raster Assets ([`assets/brand/`](../assets/brand/))
All identity assets follow the original **Aperture Pulse Hex** geometry in [`BRAND_GUIDELINES.md`](BRAND_GUIDELINES.md):
- SVG sources: `symbol-dark.svg`, `symbol-light.svg`, `symbol-mono.svg`, `logo-horizontal-dark.svg`, `logo-horizontal-light.svg`, `logo-horizontal-mono.svg`, `og-card.svg`
- PNG exports (`rsvg-convert`): `symbol-*-512.png`, `app-icon-192.png`, `logo-horizontal-*.png`, `og-card.png` (`1200x630`)
- Browser icons ([`frontend/public/`](../frontend/public/)): `favicon.svg`, `favicon.ico` (multi-size `16/32/48/64`), `apple-touch-icon.png` (`180x180`)

---

## 2. Application Walkthrough Animation ([`docs/assets/demos/`](assets/demos/))
Captured live against the running Docker Compose stack (`http://127.0.0.1:6680`) via headless Chromium Playwright (`recordVideo` at `1200x700`) and transcoded cleanly with `ffmpeg` (`5 fps` Lanczos):
- [`docs/assets/demos/app-walkthrough.webp`](assets/demos/app-walkthrough.webp): **1.7 MB** (`840x490`, animated WebP — embedded primary demonstration in `README.md`)
- [`docs/assets/demos/app-walkthrough.gif`](assets/demos/app-walkthrough.gif): **2.4 MB** (`800x467`, 64-color palette fallback GIF)

Walkthrough sequence (~16.2s): Login (`BrandMark` hero + masked credentials) -> Overview KPIs -> Test Lab isolated `[SIM]` CSV validation & analysis -> Anomaly Detail modal (`RULE_*` + z-scores) & case creation -> Investigations triage -> Live Simulator SSE stream -> Safe Reset (`Production records untouched`) -> Light/Dark theme comparison.

---

## 3. Terminal Workflow Recording Status (`asciinema`)
- **Missing Host Prerequisites**: Both `asciinema` CLI and `agg` (asciinema GIF rasterizer) are **not installed** on this Linux workstation (`command -v asciinema` and `command -v agg` missing). No `.cast` file was fabricated.
- **Reproducible Capture Script**: Added [`scripts/record_terminal_demo.sh`](../scripts/record_terminal_demo.sh) documenting exact `asciinema rec` and `agg` commands running the real `make help`, `make doctor`, `make up`, `make health`, `make lint`, `make test`, and `make down` sequence once `asciinema` and `agg` are available.
- **Accessible CLI Output**: Root [`README.md`](../README.md) provides verified verbatim command outputs captured from `make doctor`, `make status`, and `make health`.
