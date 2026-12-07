#!/usr/bin/env bash
# Reproducible script to record a live terminal demonstration of the
# Trade Sentinel AI developer workflow using asciinema + agg.
#
# Prerequisites:
#   - asciinema (https://asciinema.org/)
#   - agg       (https://github.com/asciinema/agg)
#
# Usage:
#   bash scripts/record_terminal_demo.sh

set -euo pipefail

OUT_CAST="docs/assets/demos/terminal-workflow.cast"
OUT_GIF="docs/assets/demos/terminal-workflow.gif"

for cmd in asciinema agg make; do
  if ! command -v "$cmd" >/dev/null 2>&1; then
    echo "Missing required tool: $cmd"
    echo "Install asciinema + agg to record and rasterize ${OUT_GIF}."
    exit 1
  fi
done

mkdir -p "$(dirname "$OUT_CAST")"

asciinema rec "$OUT_CAST" --overwrite --title "Trade Sentinel AI — Developer Workflow" --command 'bash -c "
  set -e
  PS1=\"\$ \"
  echo \"# 1. Inspect tooling & Make commands\"
  make help | head -n 22
  make doctor
  echo \"# 2. Verify stack readiness, health & tests\"
  make up
  make health
  make lint
  make test
  make down
"'

agg --cols 100 --rows 28 --speed 1.25 "$OUT_CAST" "$OUT_GIF"
echo "Generated terminal demo: $OUT_CAST and $OUT_GIF"
