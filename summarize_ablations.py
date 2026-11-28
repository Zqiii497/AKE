#!/usr/bin/env python3
"""Collect nested AK-EDIT average-result JSON files into one flat CSV."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Any


def flatten(value: Any, prefix: str = "") -> dict[str, Any]:
    if not isinstance(value, dict):
        return {prefix: value}
    flattened: dict[str, Any] = {}
    for key, child in value.items():
        name = f"{prefix}.{key}" if prefix else str(key)
        flattened.update(flatten(child, name))
    return flattened


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input_root", default="results/ablations")
    parser.add_argument("--output", default="results/ablations/summary.csv")
    args = parser.parse_args()

    root = Path(args.input_root)
    rows: list[dict[str, Any]] = []
    for path in sorted(root.rglob("avg_result_*.json")):
        payload = json.loads(path.read_text(encoding="utf-8"))
        rows.append({
            "experiment": str(path.parent.relative_to(root)),
            "source": str(path),
            **flatten(payload),
        })
    if not rows:
        raise FileNotFoundError(f"No avg_result_*.json files found below {root}")

    columns = ["experiment", "source"] + sorted(
        set().union(*(row.keys() for row in rows)) - {"experiment", "source"}
    )
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} experiments to {output}")


if __name__ == "__main__":
    main()
