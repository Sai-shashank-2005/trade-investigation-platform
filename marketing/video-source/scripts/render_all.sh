#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
SRC_DIR="$ROOT_DIR/marketing/video-source"
OUT_DIR="$ROOT_DIR/marketing/videos"

BROWSER_BIN="${REMOTION_CHROME_EXECUTABLE:-/home/shashank/.cache/ms-playwright/chromium-1255/chrome-linux64/chrome}"
if [[ ! -x "$BROWSER_BIN" ]]; then
  echo "ERROR: Chromium executable not found at $BROWSER_BIN" >&2
  exit 1
fi

mkdir -p "$OUT_DIR"

echo "[1/4] Rendering 16:9 Master MP4 (1920x1080)..."
pnpm --dir "$SRC_DIR" exec remotion render src/index.ts TradeSentinelPromo \
  "$OUT_DIR/trade-sentinel-ai-promo.mp4" \
  --browser-executable="$BROWSER_BIN" \
  --codec=h264 \
  --pixel-format=yuv420p \
  --crf=18 \
  --audio-codec=aac \
  --audio-bitrate=192k \
  --overwrite

echo "[2/4] Rendering 9:16 Vertical MP4 (1080x1920)..."
pnpm --dir "$SRC_DIR" exec remotion render src/index.ts TradeSentinelPromoVertical \
  "$OUT_DIR/trade-sentinel-ai-promo-vertical.mp4" \
  --browser-executable="$BROWSER_BIN" \
  --codec=h264 \
  --pixel-format=yuv420p \
  --crf=18 \
  --audio-codec=aac \
  --audio-bitrate=192k \
  --overwrite

echo "[3/4] Burning synchronized subtitles into 16:9 Subtitled MP4..."
ffmpeg -y \
  -i "$OUT_DIR/trade-sentinel-ai-promo.mp4" \
  -vf "subtitles=$SRC_DIR/subtitles.srt:force_style='FontName=Inter,FontSize=13,PrimaryColour=&H00EDF3FA,OutlineColour=&H00090E17,BackColour=&HB0090E17,BorderStyle=4,Outline=1,Shadow=0,MarginV=24'" \
  -c:v libx264 -crf 18 -pix_fmt yuv420p \
  -c:a copy \
  -movflags +faststart \
  "$OUT_DIR/trade-sentinel-ai-promo-subtitled.mp4" \
  -loglevel error

echo "[4/4] Rendering 16:9 Promotional Thumbnail PNG..."
pnpm --dir "$SRC_DIR" exec remotion still src/index.ts TradeSentinelThumbnail \
  "$OUT_DIR/thumbnail.png" \
  --browser-executable="$BROWSER_BIN" \
  --frame=0 \
  --image-format=png \
  --overwrite

echo "All renders completed successfully in $OUT_DIR"
