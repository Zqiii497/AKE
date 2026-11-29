#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DEPS_ROOT="${DEPS_ROOT:-$ROOT/..}"
CLEVR_ROOT="${CLEVR_ROOT:-$DEPS_ROOT/clevr-dataset-gen}"
ASSETS_ROOT="${ASSETS_ROOT:-$DEPS_ROOT/clevr-assets}"
BLENDER_ROOT="${BLENDER_ROOT:-$DEPS_ROOT/blender-2.79b-native}"

mkdir -p "$DEPS_ROOT" "$ASSETS_ROOT" "$BLENDER_ROOT"

if [[ ! -d "$CLEVR_ROOT/.git" ]]; then
  git clone https://github.com/facebookresearch/clevr-dataset-gen.git "$CLEVR_ROOT"
fi

BLENDER_ZIP="$DEPS_ROOT/blender-2.79b-macOS-10.6.zip"
BLENDER_BIN="$BLENDER_ROOT/blender-2.79b-macOS-10.6/blender.app/Contents/MacOS/blender"
if [[ ! -x "$BLENDER_BIN" ]]; then
  curl -L --fail --retry 5 \
    https://download.blender.org/release/Blender2.79/blender-2.79b-macOS-10.6.zip \
    -o "$BLENDER_ZIP"
  unzip -q -o "$BLENDER_ZIP" -d "$BLENDER_ROOT"
fi

SCENES="$ASSETS_ROOT/CLEVR_CoGenT_v1.0/scenes"
if [[ ! -f "$SCENES/CLEVR_valA_scenes.json" || ! -f "$SCENES/CLEVR_valB_scenes.json" ]]; then
  SCENES_ZIP="$DEPS_ROOT/CLEVR_CoGenT_v1.0_no_images.zip"
  curl -L --fail --retry 5 \
    https://dl.fbaipublicfiles.com/clevr/CLEVR_CoGenT_v1.0_no_images.zip \
    -o "$SCENES_ZIP"
  unzip -q -o "$SCENES_ZIP" -d "$ASSETS_ROOT"
fi

"$BLENDER_BIN" --version | head -1
echo "CLEVR generator: $CLEVR_ROOT"
echo "Scene graphs:    $SCENES"
echo "Blender:         $BLENDER_BIN"
echo "Setup complete."
