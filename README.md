# AKE: Our Visual Knowledge Editing Method

This branch contains the implementation of **AKE, the method developed in this project**. It is our own method track, separate from the EasyEdit reproduction/benchmark code on `main` and the third-party VisEdit-based experiments on `visedit`.

AKE should not be described as a generic alias for the whole repository, as an EasyEdit baseline, or as the original VisEdit method.

## Method implementation

The current implementation provides a visual-language-model editing pipeline for BLIP-2, LLaVA, and Qwen-VL-family models. The code includes:

- model-specific loading and visual feature extraction in `helpers/classifier_helpers.py` and related helpers;
- dataset construction and edit/locality sample preparation in `helpers/data_helpers.py`;
- the editing and evaluation flow in `edit.py`;
- masked visual-feature supervision and answer-token teacher-forcing loss;
- optional token-locality KL regularization;
- context-subspace projection / low-rank constraints for the edited weights;
- experiment configuration in `config/`.

These bullets describe the current code organization and implemented components. The precise method definition, objective, assumptions, and reported results should be taken from the accompanying research write-up and experiments, not inferred from this README alone.

## Repository layout

- `main.py`: experiment entry point and configuration loading.
- `edit.py`: AKE editing and evaluation flow.
- `helpers/`: model loading, data processing, feature extraction, context estimation, and editing helpers.
- `config/`: model-specific experiment configurations.
- `dataset/`: dataset metadata and image/mask assets.

## Run

Run commands from this branch's repository root:

```bash
python main.py --config config/llava.yaml
python main.py --config config/blip2.yaml
python main.py --config config/qwenvl.yaml
```

Check each YAML file for the selected model checkpoint, dataset, image/mask directories, and output directory. The configuration files contain experiment settings; do not change their values merely to make a local environment work. Prefer a separate local configuration when adapting paths or machine-specific settings.

## Generate counterfactual images on Linux

AK-EDIT requires a counterfactual image in which one target object is changed
while the camera, lights, background, and other objects remain fixed. The
Linux generation pipeline is provided in [`generate_image/`](generate_image/)
and supports LLaVA, BLIP-2, and Qwen-VL metadata.

The pipeline performs three steps:

1. install Blender 2.79b and the official CLEVR generator/scene metadata;
2. resolve the target object for each edit and store its
   `target_object_index`, source attribute, and target attribute in a manifest;
3. reconstruct the scene and generate the matched source and counterfactual
   images by replacing only the target object.

Install the complete Linux environment:

```bash
chmod +x generate_image/setup_linux.sh generate_image/run_linux.sh
generate_image/setup_linux.sh
```

Smoke-test the union required by all three models:

```bash
MODELS="llava blip2 qwen" SPLITS="valA valB" LIMIT=1 \
  generate_image/run_linux.sh
```

Generate the full deduplicated set with automatic resume:

```bash
MODELS="llava blip2 qwen" \
SPLITS="valA valB" \
LIMIT=1000000 \
SKIP_EXISTING=1 \
MANIFEST_PATH="$PWD/generate_image/manifest_all.json" \
generate_image/run_linux.sh
```

For the current LLaVA-only comparison, replace `MODELS` with `"llava"`. Use
`SPLITS="valA"` and `SPLITS="valB"` to run the two splits separately. See
[`generate_image/README.md`](generate_image/README.md) for installation paths,
manifest fields, progress checks, output paths, Docker usage, and the strict
source-counterfactual pairing requirement.

## Ablation experiments

`run_ablations.py` composes the existing command-line flags into reproducible
component and vision-layer sweeps. Every experiment uses a separate output
directory and records its exact command in `command.json`; the method defaults
in the YAML files are not modified.

Preview the commands before launching expensive jobs:

```bash
python run_ablations.py --config config/llava.yaml --dry_run
```

Run the four loss settings (answer-only, without feature alignment, without
locality preservation, and the full objective). Only the loss weights change;
the editing layer, context-subspace restriction, optimization budget, and
evaluation instances remain fixed:

```bash
python run_ablations.py \
  --config config/llava_vala_ablation.yaml \
  --suite components \
  --output_root results/ablations_vala
```

To ablate the rank-restricted subspace projection, keep the full objective
and select the opt-in `without_projection` preset. This disables projection
of the edited weights, not counterfactual feature supervision:

```bash
python run_ablations.py --config config/llava_vala_ablation.yaml \
  --suite components --components without_projection \
  --output_root results/ablations_vala --dry_run
```

Remove `--dry_run` to launch the run. Compare against a Full Objective run
using the same inputs and evaluation code.

The LLaVA entry point applies the same image processor to edit, context, and
evaluation images wherever a new context matrix is built. Automatic ZM caches
are keyed by checkpoint, layer, context-image inventory, and preprocessing.
To deliberately reuse an old cache, pass `--zm_k_path PATH`; a legacy cache
without provenance metadata emits a warning. Runs save effective options and
the chosen cache path in `resolved_args.json`. For comparisons with older runs
that ignored the YAML `weight_decay` field, pass `--weight_decay 0` to every arm.

Before launching the runs, validate every matched pair, mask, and evaluation
image required by the configured split:

```bash
python validate_ablation_data.py --config config/llava_vala_ablation.yaml
```

Run a zero-based vision-layer sweep. Layer-specific ZM-K cache paths are chosen
automatically so that a cache from one layer is never reused for another:

```bash
python run_ablations.py --config config/llava.yaml \
  --suite layers --layers 3 8 13 18 23
```

For a fixed smoke-test subset, add `--sample_limit N`. Additional `main.py`
arguments can be passed after `--`. After the jobs finish, collect the nested
average-result files into a single CSV:

```bash
python summarize_ablations.py \
  --input_root results/ablations \
  --output results/ablations/summary.csv
```

## Data and external assets

The branch may rely on image corpora, pretrained model weights, generated ZM-K/context caches, and experiment outputs that are not all distributed with the source code. Keep the original dataset files, images, masks, archives, checkpoints, and results. They are research assets, not disposable cache.

## Relationship to the other branches

- `main` is the EasyEdit-based reproduction and benchmark track. It is not the AKE method implementation.
- `visedit` contains experiments based on the published VisEdit method by other authors. It is a separate third-party-method track and may contain project-specific modifications.
- This `akedit` branch is the implementation of our own AKE method.

## Attribution

AKE is the method developed in this project. The model backbones and supporting libraries used by the implementation (including BLIP-2, LLaVA, Qwen-VL utilities, PyTorch, and Transformers) are third-party components and should be acknowledged according to their respective licenses and citation instructions. This branch does not claim ownership of those pretrained models or libraries.

No external paper is cited here as the source of the AKE method. When the AKE method is published or documented in a paper, add its canonical paper citation and DOI/arXiv link here.

## Reproducibility and scope

Use a dedicated environment for each model family where necessary. Dependencies and model-loading interfaces should be verified in the target environment before a full run. Repository maintenance should not change the AKE model structure, loss definitions, optimization logic, data selection, or experiment defaults.
