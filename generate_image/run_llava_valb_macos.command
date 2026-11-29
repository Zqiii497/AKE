#!/bin/bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
LOG="$ROOT/generate_image/llava_valB.log"

cd "$ROOT"
echo "[$(date '+%Y-%m-%d %H:%M:%S')] Starting/resuming LLaVA Val-B" >> "$LOG"
caffeinate -i env \
  MODELS=llava \
  SPLITS=valB \
  LIMIT=1000000 \
  SAMPLES=64 \
  DENOISE=0 \
  SKIP_EXISTING=1 \
  MANIFEST_PATH="$ROOT/generate_image/manifest_llava_valB.json" \
  "$ROOT/generate_image/run_native.sh" >> "$LOG" 2>&1
echo "[$(date '+%Y-%m-%d %H:%M:%S')] LLaVA Val-B completed" >> "$LOG"
