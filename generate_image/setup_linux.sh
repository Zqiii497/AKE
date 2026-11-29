#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DEPS_ROOT="${DEPS_ROOT:-$ROOT/..}"
CLEVR_ROOT="${CLEVR_ROOT:-$DEPS_ROOT/clevr-dataset-gen}"
ASSETS_ROOT="${ASSETS_ROOT:-$DEPS_ROOT/clevr-assets}"
BLENDER_ROOT="${BLENDER_ROOT:-$DEPS_ROOT/blender-2.79b-linux}"

if command -v apt-get >/dev/null 2>&1; then
  if [[ "${SKIP_APT:-0}" != "1" ]]; then
    if [[ "${EUID:-$(id -u)}" -eq 0 ]]; then
      APT=(apt-get)
    elif command -v sudo >/dev/null 2>&1; then
      APT=(sudo apt-get)
    else
      echo "apt-get requires root or sudo; rerun with privileges or set SKIP_APT=1." >&2
      exit 1
    fi
    "${APT[@]}" update
    "${APT[@]}" install -y \
      git curl ca-certificates bzip2 unzip \
      libgl1 libglu1-mesa libx11-6 libxi6 libxrender1 libxxf86vm1
  fi
fi

mkdir -p "$DEPS_ROOT" "$ASSETS_ROOT" "$BLENDER_ROOT"

if [[ ! -d "$CLEVR_ROOT/.git" ]]; then
  git clone https://github.com/facebookresearch/clevr-dataset-gen.git "$CLEVR_ROOT"
fi

BLENDER_ARCHIVE="$DEPS_ROOT/blender-2.79b-linux-glibc219-x86_64.tar.bz2"
BLENDER_BIN="$BLENDER_ROOT/blender"
if [[ ! -x "$BLENDER_BIN" ]]; then
  curl -L --fail --retry 5 \
    https://download.blender.org/release/Blender2.79/blender-2.79b-linux-glibc219-x86_64.tar.bz2 \
    -o "$BLENDER_ARCHIVE"
  tar -xjf "$BLENDER_ARCHIVE" --strip-components=1 -C "$BLENDER_ROOT"
fi

SCENES="$ASSETS_ROOT/CLEVR_CoGenT_v1.0/scenes"
if [[ ! -f "$SCENES/CLEVR_valA_scenes.json" || ! -f "$SCENES/CLEVR_valB_scenes.json" ]]; then
  SCENES_ARCHIVE="$DEPS_ROOT/CLEVR_CoGenT_v1.0_no_images.zip"
  curl -L --fail --retry 5 \
    https://dl.fbaipublicfiles.com/clevr/CLEVR_CoGenT_v1.0_no_images.zip \
    -o "$SCENES_ARCHIVE"
  unzip -q -o "$SCENES_ARCHIVE" -d "$ASSETS_ROOT"
fi

"$BLENDER_BIN" --version | head -1
echo "CLEVR generator: $CLEVR_ROOT"
echo "Scene graphs:    $SCENES"
echo "Blender:         $BLENDER_BIN"
echo "Linux setup complete."
