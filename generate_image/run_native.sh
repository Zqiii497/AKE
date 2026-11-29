#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CLEVR_ROOT="${CLEVR_ROOT:-$ROOT/../clevr-dataset-gen}"
SCENES_ROOT="${SCENES_ROOT:-$ROOT/../clevr-assets/CLEVR_CoGenT_v1.0/scenes}"
BLENDER_BIN="${BLENDER_BIN:-$ROOT/../blender-2.79b-native/blender-2.79b-macOS-10.6/blender.app/Contents/MacOS/blender}"
LIMIT="${LIMIT:-1}"
START="${START:-0}"
SAMPLES="${SAMPLES:-64}"
DENOISE="${DENOISE:-0}"
SKIP_EXISTING="${SKIP_EXISTING:-1}"
OUTPUT_ROOT="${OUTPUT_ROOT:-$ROOT/dataset/images_modified/all}"
SOURCE_OUTPUT_ROOT="${SOURCE_OUTPUT_ROOT:-$ROOT/dataset/images_rerendered/all}"
MANIFEST_PATH="${MANIFEST_PATH:-$ROOT/generate_image/manifest.json}"
MODELS="${MODELS:-llava blip2 qwen}"
SPLITS="${SPLITS:-valA valB}"

read -r -a MODEL_ARGS <<< "$MODELS"
read -r -a SPLIT_ARGS <<< "$SPLITS"

if [[ ! -x "$BLENDER_BIN" ]]; then
  echo "Blender executable not found: $BLENDER_BIN" >&2
  exit 1
fi

python3 "$ROOT/generate_image/build_manifest.py" \
  --dataset-root "$ROOT/dataset/dataset" \
  --scenes-root "$SCENES_ROOT" \
  --output "$MANIFEST_PATH" \
  --models "${MODEL_ARGS[@]}" \
  --splits "${SPLIT_ARGS[@]}"

cd "$CLEVR_ROOT/image_generation"
"$BLENDER_BIN" --background -noaudio --python-exit-code 1 \
  --python "$ROOT/generate_image/render_counterfactuals.py" -- \
  --manifest "$MANIFEST_PATH" \
  --scenes-root "$SCENES_ROOT" \
  --output-root "$OUTPUT_ROOT" \
  --source-output-root "$SOURCE_OUTPUT_ROOT" \
  --samples "$SAMPLES" \
  --denoise "$DENOISE" \
  --skip-existing "$SKIP_EXISTING" \
  --start "$START" \
  --limit "$LIMIT"
