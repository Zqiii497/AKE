#!/usr/bin/env python3
import argparse
import json
import os
from collections import Counter


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--output-root", default="dataset/images_modified/all")
    args = parser.parse_args()

    with open(args.manifest, "r", encoding="utf-8") as handle:
        records = json.load(handle)["records"]

    total = Counter(record["split"] for record in records)
    done = Counter(
        record["split"]
        for record in records
        if os.path.isfile(os.path.join(args.output_root, record["counterfactual_image"]))
    )
    for split in sorted(total):
        print("%s: %d/%d (remaining %d)" % (
            split, done[split], total[split], total[split] - done[split]
        ))
    print("all: %d/%d (remaining %d)" % (
        sum(done.values()), sum(total.values()), sum(total.values()) - sum(done.values())
    ))


if __name__ == "__main__":
    main()
