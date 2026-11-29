"""Render strict AK-EDIT source/counterfactual CLEVR pairs with Blender 2.79.

Each scene is initialized exactly once. The source frame is rendered first;
then only the selected object is replaced and the modified frame is rendered.
Camera, lights, background, and every non-target object therefore remain fixed.
"""

from __future__ import print_function

import argparse
import copy
import json
import math
import os
import sys

import bpy
from mathutils import Vector

# Blender 2.79 does not always include the launch directory in sys.path when
# --python is given an absolute script path. CLEVR's helper module lives in the
# image_generation directory, which is the working directory used by the runner.
sys.path.insert(0, os.getcwd())
import utils


def extract_args():
    return sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--scenes-root", required=True)
    parser.add_argument("--output-root", required=True)
    parser.add_argument("--source-output-root", required=True)
    parser.add_argument("--base-scene", default="data/base_scene.blend")
    parser.add_argument("--properties-json", default="data/properties.json")
    parser.add_argument("--shape-dir", default="data/shapes")
    parser.add_argument("--material-dir", default="data/materials")
    parser.add_argument("--width", type=int, default=480)
    parser.add_argument("--height", type=int, default=320)
    parser.add_argument("--samples", type=int, default=64)
    parser.add_argument("--denoise", type=int, default=0)
    parser.add_argument("--start", type=int, default=0)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--skip-existing", type=int, default=1)
    return parser.parse_args(extract_args())


def load_json(path):
    with open(path, "r") as handle:
        return json.load(handle)


def load_scene_maps(root):
    maps = {}
    for split in ("valA", "valB", "trainA"):
        path = os.path.join(root, "CLEVR_%s_scenes.json" % split)
        if os.path.exists(path):
            payload = load_json(path)
            maps[split] = {scene["image_index"]: scene for scene in payload["scenes"]}
    return maps


def configure_render(args, path):
    render = bpy.context.scene.render
    render.engine = "CYCLES"
    render.filepath = path
    render.resolution_x = args.width
    render.resolution_y = args.height
    render.resolution_percentage = 100
    render.tile_x = 32
    render.tile_y = 32
    render.image_settings.file_format = "PNG"
    bpy.context.scene.cycles.samples = args.samples
    bpy.context.scene.cycles.blur_glossy = 2.0
    bpy.context.scene.cycles.transparent_min_bounces = 8
    bpy.context.scene.cycles.transparent_max_bounces = 8
    render_layer = bpy.context.scene.render.layers.get("RenderLayer")
    if render_layer is not None and hasattr(render_layer, "cycles"):
        render_layer.cycles.use_denoising = bool(args.denoise)


def projection_error(camera, scene):
    total = 0.0
    for obj in scene["objects"]:
        predicted = utils.get_camera_coords(camera, Vector(obj["3d_coords"]))
        expected = obj["pixel_coords"]
        total += (predicted[0] - expected[0]) ** 2 + (predicted[1] - expected[1]) ** 2
    return total / max(1, len(scene["objects"]))


def fit_camera(scene):
    camera = bpy.data.objects["Camera"]
    base = camera.location.copy()
    best = (0.0, 0.0, 0.0)

    def evaluate(offset):
        camera.location = base + Vector(offset)
        bpy.context.scene.update()
        return projection_error(camera, scene)

    best_error = evaluate(best)
    for step in (0.25, 0.125, 0.0625, 0.03125, 0.015625):
        improved = True
        while improved:
            improved = False
            current = best
            for dx in (-step, 0.0, step):
                for dy in (-step, 0.0, step):
                    for dz in (-step, 0.0, step):
                        candidate = (current[0] + dx, current[1] + dy, current[2] + dz)
                        if any(abs(value) > 0.55 for value in candidate):
                            continue
                        error = evaluate(candidate)
                        if error + 1e-9 < best_error:
                            best, best_error, improved = candidate, error, True
            evaluate(best)
    return best_error


def add_scene_object(raw, properties, override=None):
    shape_map = properties["shapes"]
    material_map = properties["materials"]
    size_map = properties["sizes"]
    color_map = properties["colors"]
    obj = copy.deepcopy(raw)
    if override:
        obj[override[0]] = override[1]
    rgba = [float(value) / 255.0 for value in color_map[obj["color"]]] + [1.0]
    utils.add_object(
        os.path.abspath(ARGS.shape_dir),
        shape_map[obj["shape"]],
        size_map[obj["size"]],
        tuple(obj["3d_coords"][:2]),
        theta=obj["rotation"],
    )
    blender_obj = bpy.context.object
    utils.add_material(material_map[obj["material"]], Color=rgba)
    return blender_obj


def add_scene_objects(scene, properties):
    blender_objects = []
    for raw in scene["objects"]:
        blender_objects.append(add_scene_object(raw, properties))
    return blender_objects


def render_pair(scene, record, source_path, counter_path):
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(ARGS.base_scene))
    utils.load_materials(os.path.abspath(ARGS.material_dir))
    configure_render(ARGS, source_path)
    camera_error = fit_camera(scene)
    objects = add_scene_objects(scene, PROPERTIES)

    # First frame: the unmodified source scene. Several edits may share a
    # source; since reconstruction is deterministic, render that frame once.
    if not (ARGS.skip_existing and os.path.exists(source_path)):
        bpy.ops.render.render(write_still=True)

    # Second frame: replace only the selected object. Nothing else in the
    # Blender scene is rebuilt or randomized between the two renders.
    target_index = record["target_object_index"]
    # Add before deleting to avoid Blender 2.79 reusing a still-resident object
    # datablock when the target is the only instance of its shape.
    add_scene_object(
        scene["objects"][target_index],
        PROPERTIES,
        override=(record["attribute_type"], record["alt"]),
    )
    utils.delete_object(objects[target_index])
    configure_render(ARGS, counter_path)
    bpy.ops.render.render(write_still=True)
    return camera_error


def ensure_parent(path):
    directory = os.path.dirname(path)
    if not os.path.isdir(directory):
        os.makedirs(directory)


def main():
    manifest = load_json(ARGS.manifest)["records"]
    selected = manifest[ARGS.start:]
    if ARGS.limit is not None:
        selected = selected[:ARGS.limit]
    scene_maps = load_scene_maps(ARGS.scenes_root)
    total = len(selected)
    for position, record in enumerate(selected, 1):
        scene = scene_maps[record["split"]][record["image_index"]]
        counter_path = os.path.join(ARGS.output_root, record["counterfactual_image"])
        source_path = os.path.join(ARGS.source_output_root, record["source_image"])
        for path in (counter_path, source_path):
            ensure_parent(path)
        if ARGS.skip_existing and os.path.exists(counter_path) and os.path.exists(source_path):
            print("[%d/%d] skip %s" % (position, total, record["counterfactual_image"]))
            continue
        camera_error = render_pair(scene, record, source_path, counter_path)
        print(
            "[%d/%d] %s target=%d camera_rmse=%.3f"
            % (
                position,
                total,
                record["counterfactual_image"],
                record["target_object_index"],
                math.sqrt(camera_error),
            )
        )


ARGS = parse_args()
PROPERTIES = load_json(ARGS.properties_json)
main()
