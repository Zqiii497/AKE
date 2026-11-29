# Generate AK-EDIT counterfactual images

This folder reconstructs the RGB counterfactual images referenced by the
AK-EDIT metadata. It uses the official CLEVR Blender 2.79 assets and official
CLEVR-CoGenT scene graphs.

For every pair, the renderer initializes the scene once, renders the source,
replaces exactly one target object attribute, and renders the counterfactual
frame. Camera, lights, background, and all non-target objects remain fixed.

Example:

```text
source:         valA/CLEVR_valA_000058.png
counterfactual: valA/CLEVR_valA_cube_sphere_000058.png
edit:           shape cube -> sphere
```

## Files

- `build_manifest.py`: resolves the edited object and creates a deduplicated
  rendering manifest from the AK-EDIT JSON files.
- `render_counterfactuals.py`: Blender 2.79 rendering program.
- `setup_macos.sh`: installs the CLEVR repository, Blender 2.79b, and CoGenT
  scene metadata beside this repository.
- `run_native.sh`: generic native Blender runner.
- `run_llava_vala_macos.command`: resumable LLaVA Val-A job.
- `run_llava_valb_macos.command`: resumable LLaVA Val-B job.
- `run_docker.sh` and `Dockerfile`: reproducible Linux/Docker runner.
- `check_progress.py`: verifies completed images against a manifest.

Generated manifests, logs, and images are intentionally excluded from Git.

## Directory layout

The default scripts expect these sibling directories:

```text
parent/
├── AKE/                         # this repository, branch akedit
├── clevr-dataset-gen/           # official CLEVR generator
├── clevr-assets/
│   └── CLEVR_CoGenT_v1.0/scenes/
└── blender-2.79b-native/
```

Outputs are written inside AKE:

```text
dataset/images_modified/all/     # counterfactual RGB images
dataset/images_rerendered/all/   # strictly matched reconstructed sources
```

## macOS installation

From the repository root:

```bash
chmod +x generate_image/setup_macos.sh
generate_image/setup_macos.sh
```

The setup script downloads:

1. `facebookresearch/clevr-dataset-gen`;
2. the official Blender 2.79b macOS build;
3. `CLEVR_CoGenT_v1.0_no_images.zip` scene metadata.

Blender 2.79b is an Intel binary. On Apple Silicon, install Rosetta once if it
is not already available:

```bash
softwareupdate --install-rosetta --agree-to-license
```

## Generate LLaVA Val-A

Double-click `run_llava_vala_macos.command`, or run:

```bash
generate_image/run_llava_vala_macos.command
```

This creates exactly 627 requested Val-A counterfactual images. Existing source
and counterfactual files are skipped, so rerunning the command resumes safely.

Check progress:

```bash
python3 generate_image/check_progress.py \
  --manifest generate_image/manifest_llava_valA.json
```

## Generate LLaVA Val-B later

```bash
generate_image/run_llava_valb_macos.command
```

This creates exactly 534 requested Val-B counterfactual images and uses a
separate manifest and log.

## Generic native usage

The runner is configured through environment variables:

```bash
MODELS="llava" \
SPLITS="valA" \
SAMPLES=64 \
SKIP_EXISTING=1 \
LIMIT=1000000 \
MANIFEST_PATH="$PWD/generate_image/manifest_llava_valA.json" \
generate_image/run_native.sh
```

Useful variables:

| Variable | Default | Meaning |
|---|---|---|
| `MODELS` | `llava blip2 qwen` | Metadata families to include |
| `SPLITS` | `valA valB` | CoGenT splits to include |
| `SAMPLES` | `64` | Cycles samples per image |
| `DENOISE` | `0` | Enable Blender denoising when set to `1` |
| `SKIP_EXISTING` | `1` | Resume by skipping completed pairs |
| `START` | `0` | Manifest offset |
| `LIMIT` | `1` | Maximum records for this invocation |
| `OUTPUT_ROOT` | `dataset/images_modified/all` | Counterfactual output root |
| `SOURCE_OUTPUT_ROOT` | `dataset/images_rerendered/all` | Matched-source output root |

Use `LIMIT=1` for a smoke test before a long job.

## Docker/Linux usage

Docker builds an amd64 Blender 2.79b image and uses the same metadata and
output directories:

```bash
MODELS="llava" SPLITS="valA" LIMIT=1 generate_image/run_docker.sh
```

For the full split:

```bash
MODELS="llava" SPLITS="valA" LIMIT=1000000 \
  generate_image/run_docker.sh
```

## Using the generated pair in AK-EDIT

For strict source-counterfactual pairing, point the edit evaluation to:

```yaml
img_root: dataset/images_rerendered/all
img_root_modified: dataset/images_modified/all
```

The public CoGenT scene graphs store object attributes, positions, rotations,
and projected centers, but not all random parameters used for the originally
released RGB image (for example per-image light jitter). Therefore a newly
rendered counterfactual cannot be guaranteed pixel-identical to the public
source image outside the target region. This implementation avoids that issue
by rendering the source and counterfactual from the same reconstructed Blender
scene. Use the reconstructed source with its generated counterfactual.

## Image quality

The supplied LLaVA commands use 64 Cycles samples without denoising. Increasing
`SAMPLES` improves quality but increases runtime. All images are rendered at the
original CLEVR resolution of 480×320.
