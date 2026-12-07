# Promotional Video Production Notes (`video-generation-notes.md`)

## 1. Environment & Tooling Inventory
This production pipeline runs completely locally on Linux without paid proprietary SaaS video/audio subscriptions:

- **Video Composition & Rendering**: Remotion `4.0.548` + `@remotion/cli` (`marketing/video-source/`) using React `18.3.1` and TypeScript `5.9.3`.
- **Headless Browser Compositor**: Local Chromium binary (`/home/shashank/.cache/ms-playwright/chromium-1255/chrome-linux64/chrome`) passed via `--browser-executable`.
- **Live Product Recording**: Playwright Node script (`marketing/video-source/scripts/capture_app_footage.mjs`) authenticating via JWT API without typing credentials into browser UI frames and capturing deterministic `1920x1080` WebM streams transcoded to `30 fps` H.264 (`detection_flow.mp4`, `investigation_flow.mp4`).
- **Voiceover Synthesis (`Audio Track A`)**: `edge-tts` neural voiceover (`en-US-AndrewNeural`, `-3%` rate) synthesized per scene into `marketing/video-source/tts_segments/` and verified to fit each scene's time budget (`0.0s - 43.0s`).
  - *External AI Disclosure*: Environment variables `OPENAI_API_KEY`, `ELEVENLABS_API_KEY`, `ELEVEN_API_KEY`, `RUNWAY_API_KEY`, and `REPLICATE_API_TOKEN` were unset on this workstation. Accordingly, `edge-tts` + local programmatic synthesis replaced paid external generative video/audio APIs.
- **Background Electronic Score (`Audio Track B`)**: 100% original procedural music score synthesized locally in Python (`numpy` + `scipy`) by `marketing/video-source/scripts/build_audio.py`:
  - Key: D minor -> F major calm ambient institutional pulse (`82 BPM` eighth-note pulse ticks, soft warm harmonic drone, scene transition shimmers).
  - Mixed with dynamic `-8 dB` envelope ducking whenever narration segments are active, normalized to `48,000 Hz` stereo (`public/audio/master_mix.wav`).
- **Subtitling & Post-Processing**: `ffmpeg` + `libass` (`subtitles` filter) burning `marketing/video-source/subtitles.srt` into `marketing/videos/trade-sentinel-ai-promo-subtitled.mp4`.

## 2. Reproduction Commands

```bash
# 1. Start the local Trade Sentinel AI Docker stack (ports 6680 / 9999)
make up && make health

# 2. Synthesize narration, original underscore, master audio mix, and SRT subtitles
python3 marketing/video-source/scripts/build_audio.py

# 3. Record deterministic 1080p application footage via Playwright
node marketing/video-source/scripts/capture_app_footage.mjs

# 4. Install Remotion dependencies and typecheck TypeScript source
pnpm --dir marketing/video-source install
pnpm --dir marketing/video-source exec tsc --noEmit

# 5. Render 16:9 Master, 9:16 Vertical, 16:9 Subtitled MP4, and 16:9 Thumbnail PNG
bash marketing/video-source/scripts/render_all.sh
```

## 3. Factual & Security Guardrails Applied
- **AI & Policy Integrity**: Zero changes were made to `Policy D4`, `IsolationForest` (`iforest-v1.0.0`), `backend/`, or `frontend/` source code.
- **Credential Hygiene**: `capture_app_footage.mjs` exchanges credentials server-side for a scoped session token before opening UI pages, keeping `.env` secrets and login inputs completely out of video pixels.
- **Truthful Claims**: All metrics and labels in motion graphics (`61,423` analyzed trades, `Offline Isolation Forest`, `8 Policy D4 Rules`, `MIT Open Source`) match verified values observed directly in the local deployment.

## 4. Asset Licensing
- **Aperture Pulse Hex Logo & Brand Typography/Layout**: Original project assets (`assets/brand/`), licensed under the repository MIT License.
- **Application UI Screen Captures**: Original project UI recordings (`public/footage/*.mp4`).
- **Background Electronic Score & SFX**: Original `numpy`/`scipy` audio synthesis (`public/audio/underscore.wav`), zero third-party samples.
- **Spoken Narration**: Generated using Microsoft Edge neural TTS (`edge-tts` / `en-US-AndrewNeural`).
- **Remotion Renderer**: Source-available software under the Remotion License (free for individuals and small organizations meeting Remotion license thresholds; enterprise license required above thresholds).
