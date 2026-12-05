"""Build question/answer tasks for all generated scene metadata files."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from PIL import Image
from ground_truth.answer_engine import build_object_index

from question_engine.question_generator import generate_questions
from ground_truth.validators import validate_task


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate and validate VisualBench visual tasks.")
    parser.add_argument("--dataset", type=Path, default=Path("dataset"))
    parser.add_argument("--output", type=Path, default=Path("dataset/questions/benchmark.json"))
    args = parser.parse_args()

    metadata_files = sorted((args.dataset / "metadata").glob("*.json"))
    if not metadata_files:
        raise SystemExit("No scene metadata found. Run generate.py first.")

    all_tasks = []
    failures = []
    for metadata_path in metadata_files:
        scene = json.loads(metadata_path.read_text(encoding="utf-8"))
        image_path = Path(scene["image"])
        if not image_path.is_absolute():
            image_path = Path.cwd() / image_path
        tasks = generate_questions(scene)
        object_index = build_object_index(scene)
        if image_path.exists():
            with Image.open(image_path) as rendered:
                rendered = rendered.convert("RGB")
                for task in tasks:
                    errors = validate_task(
                        scene,
                        task,
                        image_path,
                        image=rendered,
                        object_index=object_index,
                    )
                    if errors:
                        failures.append({"task_id": task["task_id"], "errors": errors})
                    else:
                        all_tasks.append(task)
        else:
            for task in tasks:
                errors = validate_task(
                    scene,
                    task,
                    image_path,
                    object_index=object_index,
                )
                if errors:
                    failures.append({"task_id": task["task_id"], "errors": errors})
                else:
                    all_tasks.append(task)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema_version": "1.0",
        "task_count": len(all_tasks),
        "source_scene_count": len(metadata_files),
        "validation_failure_count": len(failures),
        "tasks": all_tasks,
        "validation_failures": failures,
    }
    args.output.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"Scenes processed: {len(metadata_files)}")
    print(f"Valid tasks: {len(all_tasks)}")
    print(f"Validation failures: {len(failures)}")
    print(f"Saved: {args.output}")
    if failures:
        raise SystemExit(1)

if __name__ == "__main__":
    main()
