#!/usr/bin/env python3
"""Build a deduplicated AK-EDIT counterfactual rendering manifest.

The AK-EDIT metadata stores the counterfactual filename in ``image``.  The
corresponding CLEVR source filename is obtained by removing the
``_<pred>_<alt>_`` infix.  This script resolves the edited object against the
official CLEVR-CoGenT scene graphs and fails loudly when the target is not
unique.
"""

import argparse
import glob
import json
import os
import re
from collections import Counter, defaultdict


VALUES = {
    "shape": {"cube", "sphere", "cylinder"},
    "color": {"gray", "red", "blue", "green", "brown", "purple", "cyan", "yellow"},
    "material": {"rubber", "metal"},
    "size": {"small", "large"},
}


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset-root", required=True)
    parser.add_argument("--scenes-root", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--models", nargs="*", default=["llava", "blip2", "qwen"])
    parser.add_argument("--splits", nargs="*", default=["valA", "valB"])
    return parser.parse_args()


def load_scenes(root):
    result = {}
    for split in ("valA", "valB", "trainA"):
        path = os.path.join(root, "CLEVR_%s_scenes.json" % split)
        if not os.path.exists(path):
            continue
        with open(path, "r", encoding="utf-8") as handle:
            payload = json.load(handle)
        result[split] = {scene["image_index"]: scene for scene in payload["scenes"]}
    return result


def contains_word(text, word):
    return re.search(r"\b%s\b" % re.escape(word), text) is not None


def resolve_target(scene, item):
    attr = item["attribute_type"]
    pred = item["pred"].lower()
    question = item["src"].lower()
    candidates = [
        idx for idx, obj in enumerate(scene["objects"])
        if str(obj.get(attr, "")).lower() == pred
    ]
    for key, allowed in VALUES.items():
        if key == attr:
            continue
        mentioned = [value for value in allowed if contains_word(question, value)]
        if mentioned:
            candidates = [
                idx for idx in candidates
                if str(scene["objects"][idx].get(key, "")).lower() in mentioned
            ]
    if len(candidates) != 1:
        raise ValueError(
            "Could not uniquely resolve target for %s: candidates=%s question=%r"
            % (item["image"], candidates, item["src"])
        )
    return candidates[0]


def pair_names(item):
    raw_name = item["image"]
    marker = "_%s_%s_" % (item["pred"], item["alt"])
    if marker in raw_name:
        return raw_name.replace(marker, "_", 1), raw_name
    folder = raw_name.split("/", 1)[0]
    legacy_marker = "%s_%s_%s_" % (folder, item["pred"], item["alt"])
    counter_name = raw_name.replace(folder + "_", legacy_marker)
    if counter_name == raw_name:
        raise ValueError("Cannot construct counterfactual name from %r" % raw_name)
    return raw_name, counter_name


def main():
    args = parse_args()
    scenes = load_scenes(args.scenes_root)
    records = {}
    provenance = defaultdict(set)
    stats = Counter()

    for model in args.models:
        pattern = os.path.join(args.dataset_root, model, "val*_dataset.json")
        for dataset_path in sorted(glob.glob(pattern)):
            with open(dataset_path, "r", encoding="utf-8") as handle:
                items = json.load(handle)
            for item in items:
                source_rel, counter_rel = pair_names(item)
                split = counter_rel.split("/", 1)[0]
                if split not in args.splits:
                    continue
                if split not in scenes:
                    raise KeyError("Missing scene split %s" % split)
                match = re.search(r"_(\d{6})\.png$", source_rel)
                if not match:
                    raise ValueError("Cannot parse image index from %s" % source_rel)
                image_index = int(match.group(1))
                scene = scenes[split][image_index]
                target_index = resolve_target(scene, item)
                key = (split, counter_rel)
                record = {
                    "split": split,
                    "image_index": image_index,
                    "source_image": source_rel,
                    "counterfactual_image": counter_rel,
                    "attribute_type": item["attribute_type"],
                    "pred": item["pred"],
                    "alt": item["alt"],
                    "target_object_index": target_index,
                }
                if key in records and records[key] != record:
                    raise ValueError("Conflicting definitions for %s" % (counter_rel,))
                records[key] = record
                provenance[key].add(model)
                stats[(model, split)] += 1

    output = []
    for key in sorted(records):
        record = dict(records[key])
        record["models"] = sorted(provenance[key])
        output.append(record)

    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as handle:
        json.dump({"records": output}, handle, indent=2, ensure_ascii=False)

    print("Wrote %d unique counterfactual requests to %s" % (len(output), args.output))
    for (model, split), count in sorted(stats.items()):
        print("  %-6s %-6s %d metadata rows" % (model, split, count))


if __name__ == "__main__":
    main()
