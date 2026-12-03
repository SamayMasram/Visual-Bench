import json
from pathlib import Path

from PIL import Image

from generator.scene_generator import generate_scene
from generator.warehouse_renderer import render_scene

def test_scene_is_reproducible():
    assert generate_scene(seed=77) == generate_scene(seed=77)

def test_object_ids_are_unique_and_boxes_inside_image():
    scene = generate_scene(seed=12)
    ids = [obj["id"] for obj in scene["objects"]]
    assert len(ids) == len(set(ids))
    for obj in scene["objects"]:
        x1, y1, x2, y2 = obj["bbox"]
        assert 0 <= x1 < x2 <= scene["image_width"]
        assert 0 <= y1 < y2 <= scene["image_height"]
        assert obj["visible"] is True

def test_renderer_creates_png_and_metadata_matches(tmp_path: Path):
    scene = generate_scene(seed=99)
    path = render_scene(scene, tmp_path / "scene.png")
    assert path.exists()
    with Image.open(path) as image:
        assert image.size == (scene["image_width"], scene["image_height"])
        assert image.format == "PNG"
    metadata = json.loads(json.dumps(scene))
    assert len(metadata["objects"]) > 0
