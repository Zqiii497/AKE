#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CLEVR_ROOT="${CLEVR_ROOT:-$ROOT/../clevr-dataset-gen}"
SCENES_ROOT="${SCENES_ROOT:-$ROOT/../clevr-assets/CLEVR_CoGenT_v1.0/scenes}"
IMAGE_NAME="${IMAGE_NAME:-ake-clevr-blender:2.79b}"
LIMIT="${LIMIT:-1}"
START="${START:-0}"
SAMPLES="${SAMPLES:-64}"
DENOISE="${DENOISE:-0}"
SKIP_EXISTING="${SKIP_EXISTING:-1}"
MANIFEST_PATH="${MANIFEST_PATH:-$ROOT/generate_image/manifest.json}"
MODELS="${MODELS:-llava blip2 qwen}"
SPLITS="${SPLITS:-valA valB}"

read -r -a MODEL_ARGS <<< "$MODELS"
read -r -a SPLIT_ARGS <<< "$SPLITS"

python3 "$ROOT/generate_image/build_manifest.py" \
  --dataset-root "$ROOT/dataset/dataset" \
  --scenes-root "$SCENES_ROOT" \
  --output "$MANIFEST_PATH" \
  --models "${MODEL_ARGS[@]}" \
  --splits "${SPLIT_ARGS[@]}"

docker build --platform linux/amd64 \
  -t "$IMAGE_NAME" "$ROOT/generate_image"

docker run --rm --platform linux/amd64 \
  -v "$ROOT:/workspace/AKE-akedit" \
  -v "$CLEVR_ROOT:/workspace/clevr-dataset-gen:ro" \
  -v "$SCENES_ROOT:/workspace/scenes:ro" \
  "$IMAGE_NAME" \
  --python /workspace/AKE-akedit/generate_image/render_counterfactuals.py -- \
  --manifest "/workspace/AKE-akedit/${MANIFEST_PATH#$ROOT/}" \
  --scenes-root /workspace/scenes \
  --output-root /workspace/AKE-akedit/dataset/images_modified/all \
  --source-output-root /workspace/AKE-akedit/dataset/images_rerendered/all \
  --samples "$SAMPLES" \
  --denoise "$DENOISE" \
  --skip-existing "$SKIP_EXISTING" \
  --start "$START" \
  --limit "$LIMIT"
