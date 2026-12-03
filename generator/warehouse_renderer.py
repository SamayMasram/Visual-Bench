"""Render warehouse scene metadata to a PNG image."""
from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

BACKGROUND = (238, 242, 246)
DARK = (65, 72, 82)
SHELF = (105, 115, 125)

def render_scene(scene: dict, output_path: str | Path) -> Path:
    width = scene["image_width"]
    height = scene["image_height"]
    image = Image.new("RGB", (width, height), BACKGROUND)
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default()

    # Warehouse header and wall details.
    draw.rectangle((0, 0, width, 92), fill=(225, 231, 237))
    draw.text((36, 30), "VISUALBENCH  |  WAREHOUSE INVENTORY", fill=DARK, font=font)
    draw.rectangle((35, 112, width - 35, height - 45), outline=(205, 212, 220), width=3)

    # Shelf uprights.
    if scene["shelves"]:
        left = min(s["platform_bbox"][0] for s in scene["shelves"])
        right = max(s["platform_bbox"][2] for s in scene["shelves"])
        top = min(s["platform_bbox"][1] for s in scene["shelves"]) - 125
        bottom = max(s["platform_bbox"][3] for s in scene["shelves"])
        draw.rectangle((left - 12, top, left + 4, bottom), fill=SHELF)
        draw.rectangle((right - 4, top, right + 12, bottom), fill=SHELF)

    for shelf in scene["shelves"]:
        x1, y1, x2, y2 = shelf["platform_bbox"]
        draw.rectangle((x1, y1, x2, y2), fill=SHELF, outline=DARK, width=2)
        draw.rectangle((x1 - 12, y1 + 18, x2 + 12, y1 + 26), fill=(85, 94, 104))
        draw.rounded_rectangle((38, y1 - 25, 78, y1 + 2), radius=5, fill=(48, 58, 70))
        draw.text((52, y1 - 18), shelf["id"], fill="white", font=font)

    for obj in scene["objects"]:
        x1, y1, x2, y2 = obj["bbox"]
        base = tuple(obj["color_rgb"])
        darker = tuple(max(0, c - 35) for c in base)
        lighter = tuple(min(255, c + 28) for c in base)

        # Main package body, top face and right face.
        draw.rectangle((x1, y1, x2, y2), fill=base, outline=(45, 48, 52), width=2)
        draw.polygon([(x1, y1), (x1 + 12, y1 - 9), (x2 + 12, y1 - 9), (x2, y1)],
                     fill=lighter, outline=(45, 48, 52))
        draw.polygon([(x2, y1), (x2 + 12, y1 - 9), (x2 + 12, y2 - 9), (x2, y2)],
                     fill=darker, outline=(45, 48, 52))
        draw.line((x1 + (x2-x1)//2, y1 + 4, x1 + (x2-x1)//2, y2 - 4),
                  fill=darker, width=2)

        # High-contrast label makes SKU tasks inspectable.
        label_w = min(58, x2 - x1 - 8)
        label_y = y1 + 12
        draw.rectangle((x1 + 4, label_y, x1 + 4 + label_w, label_y + 18),
                       fill=(250, 250, 245), outline=(65, 65, 65))
        draw.text((x1 + 7, label_y + 5), obj["sku"], fill=(25, 25, 25), font=font)

    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    image.save(output, format="PNG")
    return output
