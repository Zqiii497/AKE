#!/bin/bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
LOG="$ROOT/generate_image/llava_valA.log"

cd "$ROOT"
echo "[$(date '+%Y-%m-%d %H:%M:%S')] Starting/resuming LLaVA Val-A" >> "$LOG"
caffeinate -i env \
  MODELS=llava \
  SPLITS=valA \
  LIMIT=1000000 \
  SAMPLES=64 \
  DENOISE=0 \
  SKIP_EXISTING=1 \
  MANIFEST_PATH="$ROOT/generate_image/manifest_llava_valA.json" \
  "$ROOT/generate_image/run_native.sh" >> "$LOG" 2>&1
echo "[$(date '+%Y-%m-%d %H:%M:%S')] LLaVA Val-A completed" >> "$LOG"
