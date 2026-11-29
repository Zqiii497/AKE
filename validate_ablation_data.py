#!/usr/bin/env python3
"""Validate all image inputs required by an AK-EDIT dataset split."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

import yaml


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="config/llava_vala_ablation.yaml")
    parser.add_argument("--show", type=int, default=5,
                        help="Maximum missing paths shown per category.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    repo = Path(__file__).resolve().parent
    config_path = Path(args.config)
    if not config_path.is_absolute():
        config_path = repo / config_path
    config = yaml.safe_load(config_path.read_text(encoding="utf-8"))

    def resolve(value: str) -> Path:
        path = Path(value)
        return path if path.is_absolute() else repo / path

    roots = {
        "source": resolve(config.get("edit_img_root", config["img_root"])),
        "counterfactual": resolve(config["img_root_modified"]),
        "mask": resolve(config["img_masks"]),
        "official": resolve(config["img_root"]),
    }
    records = json.loads(resolve(config["dataset_path"]).read_text(encoding="utf-8"))
    missing: dict[str, list[Path]] = {name: [] for name in roots}
    required = Counter()

    for record in records:
        edit_name = record["image"]
        checks = {
            "source": [edit_name],
            "counterfactual": [edit_name],
            "mask": [edit_name],
            "official": [
                record.get("rephrase_image"),
                record.get("gen_img"),
                record.get("m_loc_image") or record.get("loc_img"),
            ],
        }
        for category, names in checks.items():
            for name in names:
                if not name:
                    continue
                required[category] += 1
                path = roots[category] / name
                if not path.is_file() or path.stat().st_size == 0:
                    missing[category].append(path)

    print(f"records: {len(records)}")
    for category in roots:
        print(f"{category}: required={required[category]}, missing={len(missing[category])}")
        for path in missing[category][:args.show]:
            print(f"  {path}")
    return 1 if any(missing.values()) else 0


if __name__ == "__main__":
    raise SystemExit(main())
