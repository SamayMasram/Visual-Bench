"""Independent structural and rendered-image evidence checks for generated tasks."""
from __future__ import annotations

from pathlib import Path
from typing import Any
from PIL import Image, ImageChops

from ground_truth.answer_engine import build_object_index, compute_answer


def _non_uniform_region(image: Image.Image, bbox: list[int] | tuple[int, int, int, int]) -> bool:
    crop = image.crop(tuple(bbox)).convert("RGB")
    extrema = ImageChops.invert(ImageChops.difference(crop, Image.new("RGB", crop.size, crop.getpixel((0, 0))))).getbbox()
    # Difference from a solid patch: any non-zero pixel indicates rendered content/contrast.
    return ImageChops.difference(crop, Image.new("RGB", crop.size, crop.getpixel((0, 0)))).getbbox() is not None


def validate_task(
    scene: dict[str, Any],
    task: dict[str, Any],
    image_path: str | Path,
    image: Image.Image | None = None,
    object_index: dict[str, list[dict[str, Any]]] | None = None,
) -> list[str]:
    errors: list[str] = []
    object_by_id = {o["id"]: o for o in scene["objects"]}
    shelf_by_id = {s["id"]: s for s in scene["shelves"]}

    if task.get("scene_id") != scene.get("scene_id"):
        errors.append("scene_id does not match scene metadata")
    if not task.get("question", "").strip():
        errors.append("question is empty")

    for object_id in task.get("evidence_object_ids", []):
        obj = object_by_id.get(object_id)
        if obj is None:
            errors.append(f"unknown evidence object: {object_id}")
        elif not obj.get("visible", True) or obj.get("visibility_fraction", 1.0) <= 0:
            errors.append(f"evidence object is not visible: {object_id}")

    for shelf_id in task.get("evidence_shelf_ids", []):
        if shelf_id not in shelf_by_id:
            errors.append(f"unknown evidence shelf: {shelf_id}")

    try:
        if object_index is None:
            object_index = build_object_index(scene)
        expected, expected_objects, expected_shelves = compute_answer(
            scene,
            task["query"],
            object_index,
        )
        if task.get("answer") != expected:
            errors.append(f"reference answer mismatch: expected {expected!r}")
        if task.get("evidence_object_ids") != expected_objects:
            errors.append("evidence_object_ids do not match answer-engine evidence")
        if task.get("evidence_shelf_ids") != expected_shelves:
            errors.append("evidence_shelf_ids do not match answer-engine evidence")
    except (KeyError, ValueError, TypeError) as exc:
        errors.append(f"answer computation failed: {exc}")

    path = Path(image_path)
    if not path.exists():
        errors.append(f"image file does not exist: {path}")
        return errors

    try:
        def validate_image(rendered: Image.Image) -> None:
            rendered = rendered.convert("RGB")
            if rendered.size != (scene["image_width"], scene["image_height"]):
                errors.append("rendered image dimensions do not match metadata")
            for object_id in task.get("evidence_object_ids", []):
                obj = object_by_id.get(object_id)
                if not obj:
                    continue
                x1, y1, x2, y2 = obj["bbox"]
                if not (0 <= x1 < x2 <= rendered.width and 0 <= y1 < y2 <= rendered.height):
                    errors.append(f"evidence bbox outside image: {object_id}")
                elif not _non_uniform_region(rendered, obj["bbox"]):
                    errors.append(f"evidence region appears blank: {object_id}")
            for shelf_id in task.get("evidence_shelf_ids", []):
                shelf = shelf_by_id.get(shelf_id)
                if not shelf:
                    continue
                x1, y1, x2, y2 = shelf["platform_bbox"]
                if not _non_uniform_region(rendered, [x1, y1, x2, y2]):
                    errors.append(f"shelf evidence region appears blank: {shelf_id}")

        if image is not None:
            validate_image(image)
        else:
            with Image.open(path) as opened:
                validate_image(opened)
    except OSError as exc:
        errors.append(f"could not read image: {exc}")

    return errors
