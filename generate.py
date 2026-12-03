"""Command-line entry point for VisualBench Milestone 1."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from generator.scene_generator import generate_scene
from generator.warehouse_renderer import render_scene

def main() -> None:
    parser = argparse.ArgumentParser(description="Generate a synthetic VisualBench warehouse scene.")
    parser.add_argument("--seed", type=int, default=12345)
    parser.add_argument("--count", type=int, default=1, help="Number of scenes to generate.")
    parser.add_argument("--output", type=Path, default=Path("dataset"))
    parser.add_argument("--shelves", type=int, default=3)
    args = parser.parse_args()

    if args.count < 1:
        parser.error("--count must be at least 1")

    image_dir = args.output / "images"
    metadata_dir = args.output / "metadata"
    image_dir.mkdir(parents=True, exist_ok=True)
    metadata_dir.mkdir(parents=True, exist_ok=True)

    for offset in range(args.count):
        seed = args.seed + offset
        scene = generate_scene(seed=seed, shelf_count=args.shelves)
        image_path = image_dir / f"{scene['scene_id']}.png"
        metadata_path = metadata_dir / f"{scene['scene_id']}.json"

        render_scene(scene, image_path)
        scene["image"] = str(image_path.as_posix())
        metadata_path.write_text(json.dumps(scene, indent=2), encoding="utf-8")
        print(f"Generated {image_path} and {metadata_path} ({len(scene['objects'])} objects)")

if __name__ == "__main__":
    main()
