#!/usr/bin/env python3
"""Run reproducible AK-EDIT component and layer ablations.

This wrapper only composes existing ``main.py`` command-line flags. It does not
change the editing algorithm or the model-specific YAML defaults.
"""

from __future__ import annotations

import argparse
import json
import shlex
import subprocess
import sys
from pathlib import Path


COMPONENT_PRESETS: dict[str, list[str]] = {
    "answer_only": [
        "--feature_loss_weight", "0",
        "--token_locality_loss_weight", "0",
    ],
    "without_feature": ["--feature_loss_weight", "0"],
    "without_locality": ["--token_locality_loss_weight", "0"],
    "full": [],
    "without_projection": ["--no-restrict_rank"],
}

# Keep the existing loss-only suite as the default. Projection is opt-in.
DEFAULT_COMPONENTS = ("answer_only", "without_feature", "without_locality", "full")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run AK-EDIT component and/or vision-layer ablations."
    )
    parser.add_argument("--config", default="config/llava.yaml")
    parser.add_argument(
        "--suite", choices=("components", "layers", "all"), default="all"
    )
    parser.add_argument(
        "--components",
        nargs="+",
        choices=tuple(COMPONENT_PRESETS),
        help="Run selected component presets (default: four loss settings).",
    )
    parser.add_argument(
        "--layers", type=int, nargs="+", default=(3, 8, 13, 18, 23),
        help="Zero-based vision-encoder layers for the layer sweep.",
    )
    parser.add_argument("--output_root", default="results/ablations")
    parser.add_argument("--sample_limit", type=int)
    parser.add_argument("--dry_run", action="store_true")
    parser.add_argument(
        "--keep_going", action="store_true",
        help="Continue after a failed experiment instead of stopping immediately.",
    )
    parser.add_argument(
        "extra", nargs=argparse.REMAINDER,
        help="Extra main.py arguments after '--'.",
    )
    return parser.parse_args()


def build_experiments(args: argparse.Namespace) -> list[tuple[str, list[str]]]:
    experiments: list[tuple[str, list[str]]] = []
    if args.suite in ("components", "all"):
        selected = set(args.components or DEFAULT_COMPONENTS)
        experiments.extend(
            (f"components/{name}", flags)
            for name, flags in COMPONENT_PRESETS.items()
            if name in selected
        )
    if args.suite in ("layers", "all"):
        for layer in args.layers:
            if layer < 0:
                raise ValueError(f"Layer indices must be non-negative, got {layer}")
            # Force an automatically named, layer-specific ZM-K cache. This is
            # important for configs that otherwise pin a cache from layer 13.
            flags = [
                "--edit_layers", str(layer),
                "--zm_k_path", "",
            ]
            experiments.append((f"layers/layer_{layer}", flags))
    return experiments


def main() -> int:
    args = parse_args()
    repo_root = Path(__file__).resolve().parent
    config = Path(args.config)
    if not config.is_absolute():
        config = repo_root / config
    if not config.is_file():
        raise FileNotFoundError(f"Configuration not found: {config}")

    output_root = Path(args.output_root)
    if not output_root.is_absolute():
        output_root = repo_root / output_root
    model_root = output_root / config.stem
    extra = args.extra[1:] if args.extra[:1] == ["--"] else args.extra

    failures: list[str] = []
    for name, flags in build_experiments(args):
        output_dir = model_root / name
        command = [
            sys.executable,
            str(repo_root / "main.py"),
            "--config", str(config),
            "--output_dir", str(output_dir),
            *flags,
        ]
        if args.sample_limit is not None:
            command.extend(("--sample_limit", str(args.sample_limit)))
        command.extend(extra)

        print(f"[{name}] {shlex.join(command)}", flush=True)
        if args.dry_run:
            continue

        output_dir.mkdir(parents=True, exist_ok=True)
        (output_dir / "command.json").write_text(
            json.dumps(command, indent=2) + "\n", encoding="utf-8"
        )
        result = subprocess.run(command, cwd=repo_root, check=False)
        if result.returncode:
            failures.append(name)
            if not args.keep_going:
                return result.returncode

    if failures:
        print("Failed experiments: " + ", ".join(failures), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
