#!/usr/bin/env python3
"""Build a compact official-image root for one AK-EDIT split."""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

from remotezip import RemoteZip
from tqdm import tqdm


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", required=True)
    parser.add_argument("--source-root", required=True)
    parser.add_argument("--output-root", required=True)
    parser.add_argument(
        "--url",
        default="https://dl.fbaipublicfiles.com/clevr/CLEVR_CoGenT_v1.0.zip",
    )
    args = parser.parse_args()

    records = json.loads(Path(args.dataset).read_text(encoding="utf-8"))
    names = {
        name
        for record in records
        for name in (
            record.get("rephrase_image"),
            record.get("gen_img"),
            record.get("m_loc_image") or record.get("loc_img"),
        )
        if name
    }
    source_root = Path(args.source_root)
    output_root = Path(args.output_root)
    missing: list[str] = []

    for name in sorted(names):
        source = source_root / name
        target = output_root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.is_file() and target.stat().st_size:
            continue
        if source.is_file() and source.stat().st_size:
            shutil.copy2(source, target)
        else:
            missing.append(name)

    if missing:
        with RemoteZip(args.url) as archive:
            for name in tqdm(missing, desc="Downloading official images"):
                member = f"CLEVR_CoGenT_v1.0/images/{name}"
                target = output_root / name
                with archive.open(member) as source, target.open("wb") as output:
                    shutil.copyfileobj(source, output)

    print(f"required={len(names)} downloaded={len(missing)} output={output_root}")


if __name__ == "__main__":
    main()
