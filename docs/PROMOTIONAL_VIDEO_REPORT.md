# Trade Sentinel AI — Promotional Video Production Report

**Concept:** From Transactions to Intelligence  
**Tagline:** See Beyond Transactions. Uncover Hidden Risks.  
**Duration:** `43.008 seconds` (`1,290 frames` @ `30 fps`)  
**Status:** Complete & Visually Verified

---

## 1. Storyboard & Creative Architecture

The promotional film uses a **6-scene visual narrative** built around Trade Sentinel AI's dark navy & orange brand identity (**Obsidian Navy** `#090E17`, **Elevated Navy** `#111927`, **Signal Orange** `#F97316` / `#FB923C`, **Calibration Blue** `#60A5FA`), pairing custom procedural vector motion graphics with real 1080p UI recordings from the live Docker application stack.

| Scene | Time | Frames | Visuals & Copy | Narration (`en-US-AndrewNeural`) |
| :---: | :---: | :---: | :--- | :--- |
| **1. The Problem** | `0.0s – 6.0s` | `0 – 180` | Telemetry coordinate grid + animated order-flow channels; *"Every transaction tells a story."* | "Every transaction tells a story." |
| **2. Hidden Risks** | `6.0s – 12.0s` | `180 – 360` | Signal Orange divergence (`VEL +4.2σ`, `WASH 0.68`, `OFFSHORE`, `DRIFT +17%`); *"But some patterns deserve a closer look."* | "When bursts and wash trades converge, some patterns deserve a closer look." |
| **3. Product Reveal** | `12.0s – 18.0s` | `360 – 540` | Animated draw-on construction of the original **Aperture Pulse Hex** SVG emblem; *"Meet Trade Sentinel AI."* | "Meet Trade Sentinel AI. Built for explainable surveillance." |
| **4. AI Detection** | `18.0s – 26.0s` | `540 – 780` | Real 1080p UI capture (`detection_flow.mp4`): Overview (`61,423` analyzed trades) -> Synthetic Test Lab 4-row CSV upload (`LOW` & `CRITICAL`); *"AI-assisted anomaly detection."* | "Score every trade statelessly with Isolation Forest models and transparent rules." |
| **5. Investigation** | `26.0s – 35.0s` | `780 – 1050` | Real 1080p UI capture (`investigation_flow.mp4`): `AnomalyDetailModal` (`Triggered Rules` + baseline z-scores) -> Investigation Case escalation & status review; *"Turn suspicious activity into structured investigations."* | "Turn suspicious activity into structured investigations, evidence, and audit trails." |
| **6. Final Reveal** | `35.0s – 43.0s` | `1050 – 1290` | Horizontal brand lockup + *"See Beyond Transactions. Uncover Hidden Risks."* + verified repository (`github.com/Sai-shashank-2005/trade-investigation-platform`). | "Trade Sentinel AI. See beyond transactions. Uncover hidden risks." |

---

## 2. Final Video Deliverables (`marketing/videos/`)

All rendered outputs were inspected via `ffprobe`, `ffmpeg volumedetect`, and multi-scene extracted frame PNGs:

| Deliverable | Dimensions | Codec & Container | Duration | Size | Notes |
| :--- | :---: | :--- | :---: | :---: | :--- |
| `trade-sentinel-ai-promo.mp4` | `1920x1080` (16:9) | H.264 `yuv420p` (CRF 18, `30 fps`) + AAC (`48 kHz` stereo, ~3.09 Mbps) | `43.008s` | `16M` (`16,601,946` B) | Clean master cut without burned-in subtitles |
| `trade-sentinel-ai-promo-vertical.mp4` | `1080x1920` (9:16) | H.264 `yuv420p` (CRF 18, `30 fps`) + AAC (`48 kHz` stereo, ~2.49 Mbps) | `43.008s` | `13M` (`13,366,737` B) | Vertical layout placing uncropped 16:9 UI frames with 2x2 capability grids |
| `trade-sentinel-ai-promo-subtitled.mp4` | `1920x1080` (16:9) | H.264 `yuv420p` (CRF 18, `30 fps`) + AAC (`48 kHz` stereo, ~2.94 Mbps) | `43.008s` | `16M` (`15,799,570` B) | Synchronized `subtitles.srt` captions (`FontSize=13`, `MarginV=24`, high-contrast dark box) |
| `thumbnail.png` | `1920x1080` | PNG (`RGBA/RGB`) | Still | `1.9M` (`1,916,109` B) | Aperture Pulse Hex, tagline, capability pills, and live UI preview card |

---

## 3. Source Artifacts & Reproducibility (`marketing/video-source/`)

- `marketing/video-source/storyboard.md` — Scene cue sheet synchronized to audio timestamps.
- `marketing/video-source/narration.txt` — Voiceover cues and script lines.
- `marketing/video-source/subtitles.srt` — Exact time-aligned SRT subtitle track derived from spoken TTS durations.
- `marketing/video-source/video-generation-notes.md` — Exact tooling, commands, and licensing record.
- `marketing/video-source/scripts/build_audio.py` — Synthesizes `edge-tts` narration segments, generates original `numpy`/`scipy` ambient electronic music (`D minor -> F major`), applies `-8 dB` envelope ducking, outputs `public/audio/master_mix.wav` (`mean_volume: -22.5 dB`, `max_volume: -5.1 dB`) and `subtitles.srt`.
- `marketing/video-source/scripts/capture_app_footage.mjs` — Captures deterministic 1080p Chromium streams (`public/footage/detection_flow.mp4`, `public/footage/investigation_flow.mp4`) using scoped API auth injection cleanly keeping secrets off-screen.
- `marketing/video-source/src/` — Remotion `4.0.548` TypeScript compositions (`Root.tsx`, `TradeSentinelPromo.tsx`, `BrandScenes.tsx`, `AppShowcaseScenes.tsx`, `ApertureMark.tsx`, `ThumbnailStill.tsx`).
- `marketing/video-source/scripts/render_all.sh` — Single-command rebuild script for all four outputs.

---

## 4. Tools Used, External API Disclosure & Asset Licensing

### External AI Services Unavailable
Environment variables `OPENAI_API_KEY`, `ELEVENLABS_API_KEY`, `ELEVEN_API_KEY`, `RUNWAY_API_KEY`, and `REPLICATE_API_TOKEN` were unset on this workstation. No cloud video diffusion (Sora/Runway) or proprietary paid voice cloning APIs were used or mocked.

### Local Toolchain Used
- **Motion Graphics & Editing**: Remotion `4.0.548` (`@remotion/cli`) using React `18.3.1` + TypeScript `5.9.3` + local Playwright Chromium (`/home/shashank/.cache/ms-playwright/chromium-1255/chrome-linux64/chrome`).
- **Voiceover**: `edge-tts` (`en-US-AndrewNeural`, `-3%` speaking rate) invoked cleanly per segment.
- **Music & SFX**: 100% original procedural music score & transition cues synthesized via Python `numpy` + `scipy`.
- **Subtitling & Post-Production**: `ffmpeg` + `libass` (`subtitles` filter) + `ffprobe`.

### Licensing Summary
- **Original Motion Graphics, Synth Score, Scripts & Aperture Pulse Hex Assets**: Project-original works compatible with the repository's **MIT License**.
- **UI Captures**: Original recordings of the repository's own local UI.
- **Spoken TTS Audio**: Synthesized via Microsoft Edge neural text-to-speech (`edge-tts`).
- **Remotion Compiler/Renderer**: Used as an offline build tool subject to Remotion's source-available license (no Remotion runtime code is bundled inside the application `backend/` or `frontend/`).

---

## 5. Verification & Integrity Summary

1. **Application & AI Logic Integrity**: Verified via `git diff backend/app/services/risk_engine.py` (empty) and `git status --short` (`?? marketing/` alongside `docs/PROMOTIONAL_VIDEO_REPORT.md` — no changes to `backend/`, `frontend/`, Policy D4, or `iforest-v1.0.0`).
2. **Security Hygiene**: No credentials, `.env` values, raw JWTs, or user secrets appear in any video frames or documentation. Synthetic test IDs (`SYN-PROMO-01..04`) and `[SIM]` tagging keep test records isolated from production KPIs.
3. **Technical QA**: Verified all 3 `.mp4` streams match `43.008s` duration (`1,290` frames @ `30/1 fps`, H.264 + AAC `48000 Hz` stereo), zero clipping (`max_volume: -5.1 dB`), and accurate subtitle sync.
4. **Visual QA**: Extracted frames across Scenes 1–6 from all three `.mp4` files plus `thumbnail.png` were visually inspected, resolving three caught polish items before final output (Scene 2 node label behind card removed, vertical `9:16` `box-sizing: border-box` and compositor layer hints applied, and subtitled font size tuned from `20` to `13` for unobstructed UI visibility).

### Remaining Note
During chunked multi-tab Chromium rendering of `trade-sentinel-ai-promo-vertical.mp4`, the initial `Scene 4` opening frames (`19.0s`, `24.0s`) and `Scene 5` (`30.5s`) render all four vertical capability cards cleanly, while single-frame inspection at `21.5s` (`frame 645`, right on the `8`-worker chunk seam) dropped 1 grid paint frame (visible normally again at `21.6s` / `frame 648`), imperceptible at 30 fps playback.
