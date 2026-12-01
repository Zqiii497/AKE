"""Identify context matrices by the inputs that produce them."""

import hashlib
import json
from pathlib import Path


def _files_signature(paths, root):
    root = Path(root).resolve()
    digest = hashlib.sha256()
    for path in sorted(map(Path, paths)):
        stat = path.stat()
        resolved = path.resolve()
        name = str(resolved.relative_to(root)) if resolved.is_relative_to(root) else str(resolved)
        digest.update(json.dumps((name, stat.st_size, stat.st_mtime_ns)).encode())
    return digest.hexdigest()


def zm_cache_spec(config, loader, layer, image_processor=None):
    dataset = loader.dataset
    indices = getattr(dataset, "indices", None)
    if indices is not None:
        dataset = dataset.dataset
    paths = dataset.paths if hasattr(dataset, "paths") else [p for p, _ in dataset.samples]
    paths = paths if indices is None else [paths[i] for i in indices]

    def model_files(path):
        root = Path(path).resolve()
        files = [p for p in root.iterdir() if p.is_file()] if root.is_dir() else []
        return {"path": str(root), "files": _files_signature(files, root)}

    spec = {
        "schema": 1,
        "model": config.model_name,
        "model_checkpoint": model_files(config.model_path),
        "layer": layer,
        "context_dir": str(Path(config.image_direction_dataset_dir).resolve()),
        "context_count": len(paths),
        "context_files": _files_signature(paths, config.image_direction_dataset_dir),
        "processor": json.loads(image_processor.to_json_string()) if image_processor is not None else None,
        "image_aspect_ratio": getattr(getattr(config, "llava_model_config", None), "image_aspect_ratio", None),
        "preprocessing": "model-image-processor-v1",
    }
    if getattr(config, "vision_model_path", None):
        spec["vision_checkpoint"] = model_files(config.vision_model_path)
    fingerprint = hashlib.sha256(json.dumps(spec, sort_keys=True).encode()).hexdigest()[:16]
    path = Path(config.zm_k_path or f"zm_k/{config.model_name}/Vzm_k_{layer}_{fingerprint}.pt")
    return path, spec
