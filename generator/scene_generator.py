"""Create deterministic warehouse scenes and their structured metadata."""
from __future__ import annotations

import random
from typing import Any

COLORS = {
    "red": (214, 65, 65),
    "blue": (65, 130, 210),
    "green": (76, 160, 105),
    "yellow": (235, 190, 65),
    "orange": (230, 135, 55),
    "purple": (145, 105, 185),
}

def generate_scene(
    seed: int = 12345,
    width: int = 1024,
    height: int = 768,
    shelf_count: int = 3,
    min_boxes_per_shelf: int = 2,
    max_boxes_per_shelf: int = 5,
) -> dict[str, Any]:
    """Return scene metadata. Object placement uses non-overlapping shelf slots."""
    if width < 640 or height < 480:
        raise ValueError("Image dimensions must be at least 640x480.")
    if shelf_count < 1:
        raise ValueError("shelf_count must be at least 1.")
    if min_boxes_per_shelf < 1 or max_boxes_per_shelf < min_boxes_per_shelf:
        raise ValueError("Invalid boxes-per-shelf range.")

    rng = random.Random(seed)
    margin_x = 90
    shelf_top = 145
    shelf_gap = min(175, (height - 230) // shelf_count)
    shelf_width = width - 2 * margin_x
    slot_count = 6
    slot_width = shelf_width // slot_count
    objects = []
    shelves = []

    for shelf_index in range(shelf_count):
        shelf_id = chr(ord("A") + shelf_index)
        platform_y = shelf_top + shelf_index * shelf_gap + 112
        shelves.append({
            "id": shelf_id,
            "platform_bbox": [margin_x, platform_y, margin_x + shelf_width, platform_y + 18]
        })
        count = rng.randint(min_boxes_per_shelf, max_boxes_per_shelf)
        chosen_slots = sorted(rng.sample(range(slot_count), k=min(count, slot_count)))

        for slot in chosen_slots:
            box_w = rng.randint(72, min(105, slot_width - 12))
            box_h = rng.randint(58, 88)
            x_center = margin_x + slot * slot_width + slot_width // 2
            x1 = x_center - box_w // 2
            y2 = platform_y
            y1 = y2 - box_h
            color_name = rng.choice(list(COLORS))
            object_id = f"box_{len(objects) + 1:03d}"
            sku_number = rng.randint(100, 999)
            objects.append({
                "id": object_id,
                "shelf_id": shelf_id,
                "color": color_name,
                "color_rgb": list(COLORS[color_name]),
                "shape": "rectangle",
                "sku": f"SKU-{sku_number}",
                "bbox": [x1, y1, x1 + box_w, y2],
                "center": [x_center, (y1 + y2) // 2],
                "width": box_w,
                "height": box_h,
                "visible": True,
                "visibility_fraction": 1.0
            })

    return {
        "schema_version": "1.0",
        "scene_id": f"VB_{seed:08d}",
        "seed": seed,
        "image": f"images/VB_{seed:08d}.png",
        "image_width": width,
        "image_height": height,
        "shelves": shelves,
        "objects": objects
    }
