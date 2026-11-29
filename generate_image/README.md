# Counterfactual image generation on Linux

This directory provides a complete Linux pipeline for generating the
counterfactual RGB images required by AK-EDIT. It supports the metadata for all
three evaluated model families:

- LLaVA: `dataset/dataset/llava/`
- BLIP-2: `dataset/dataset/blip2/`
- Qwen-VL: `dataset/dataset/qwen/`

The pipeline has three stages:

1. install Blender 2.79b and the official CLEVR assets;
2. resolve and record the object that must be edited for every request;
3. render a source-counterfactual pair by replacing only that object.

## 1. Install the Linux environment

Run from the repository root on Ubuntu/Debian x86_64:

```bash
chmod +x generate_image/setup_linux.sh
generate_image/setup_linux.sh
```

The setup script installs the required Linux libraries and downloads:

- `facebookresearch/clevr-dataset-gen`;
- Blender 2.79b for Linux x86_64;
- the official CLEVR-CoGenT scene metadata.

By default, dependencies are installed beside this repository:

```text
parent/
├── AKE/
├── blender-2.79b-linux/
├── clevr-dataset-gen/
└── clevr-assets/CLEVR_CoGenT_v1.0/scenes/
```

If system libraries are already installed, use `SKIP_APT=1`. Paths can be
overridden with `DEPS_ROOT`, `CLEVR_ROOT`, `ASSETS_ROOT`, and `BLENDER_ROOT`.

## 2. Build the target-object records

For all models and both splits:

```bash
python3 generate_image/build_manifest.py \
  --dataset-root dataset/dataset \
  --scenes-root ../clevr-assets/CLEVR_CoGenT_v1.0/scenes \
  --output generate_image/manifest_all.json \
  --models llava blip2 qwen \
  --splits valA valB
```

Each manifest record contains:

- `source_image` and `counterfactual_image`;
- `attribute_type`, `pred`, and `alt`;
- `target_object_index`, resolved against the official scene graph;
- the model datasets that require the image.

The resolver fails instead of guessing when the target object is not unique.
Duplicate requests shared by different models are rendered only once.

## 3. Generate the images

The generic Linux runner builds the manifest and invokes Blender. A one-image
smoke test for all three models is:

```bash
MODELS="llava blip2 qwen" \
SPLITS="valA valB" \
LIMIT=1 \
generate_image/run_linux.sh
```

After checking the output, generate the complete deduplicated set:

```bash
MODELS="llava blip2 qwen" \
SPLITS="valA valB" \
LIMIT=1000000 \
SKIP_EXISTING=1 \
MANIFEST_PATH="$PWD/generate_image/manifest_all.json" \
generate_image/run_linux.sh
```

This is the default GitHub/reproduction setting: it covers all three models.

### Current LLaVA-only experiment

To generate only the LLaVA images currently needed for the comparison:

```bash
MODELS="llava" \
SPLITS="valA valB" \
LIMIT=1000000 \
SKIP_EXISTING=1 \
MANIFEST_PATH="$PWD/generate_image/manifest_llava.json" \
generate_image/run_linux.sh
```

To run the splits separately, use `SPLITS="valA"` or `SPLITS="valB"` and
different manifest paths.

## Rendering behavior

For every record, Blender initializes the scene once and renders the source.
It then adds the modified target object, removes the original target object,
and renders the counterfactual frame. Between the two frames:

- camera and lights remain fixed;
- background remains fixed;
- all non-target objects remain fixed;
- only the requested target attribute changes.

Outputs are written to:

```text
dataset/images_modified/all/     # counterfactual RGB images
dataset/images_rerendered/all/   # matched reconstructed sources
```

Use the official image root for evaluation probes and the matched reconstructed
root only for the source side of each edit pair:

```yaml
img_root: data/clevr_dataset/CLEVR_CoGenT_v1.0/images
edit_img_root: dataset/images_rerendered/all
img_root_modified: dataset/images_modified/all
```

The public scene graphs do not contain every random parameter used to render
the originally released RGB images, such as the exact per-image light jitter.
Therefore the generated counterfactual should be paired with the reconstructed
source produced by this pipeline, not assumed to be pixel-aligned with the
public source image.

## Resume and progress

`SKIP_EXISTING=1` makes every invocation resumable. Check progress with:

```bash
python3 generate_image/check_progress.py \
  --manifest generate_image/manifest_all.json
```

Important runner variables:

| Variable | Default | Meaning |
|---|---|---|
| `MODELS` | `llava blip2 qwen` | Model metadata to include |
| `SPLITS` | `valA valB` | CoGenT splits to include |
| `SAMPLES` | `64` | Cycles samples per image |
| `DENOISE` | `0` | Blender denoising (`0` or `1`) |
| `SKIP_EXISTING` | `1` | Skip completed pairs |
| `START` | `0` | Manifest offset |
| `LIMIT` | `1` | Maximum records in the invocation |
| `BLENDER_BIN` | `../blender-2.79b-linux/blender` | Blender executable |
| `OUTPUT_ROOT` | `dataset/images_modified/all` | Counterfactual output root |
| `SOURCE_OUTPUT_ROOT` | `dataset/images_rerendered/all` | Matched-source root |

All images use the original CLEVR resolution of 480×320. Increasing `SAMPLES`
improves image quality and increases runtime.

## Docker alternative

On an amd64 Docker host, the same pipeline can be run without installing
Blender directly:

```bash
MODELS="llava blip2 qwen" SPLITS="valA valB" LIMIT=1 \
  generate_image/run_docker.sh
```

Use `LIMIT=1000000` after the smoke test.
