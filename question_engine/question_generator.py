"""Generate image-grounded questions from scene metadata."""
from __future__ import annotations

from typing import Any
from ground_truth.answer_engine import build_object_index, compute_answer


def generate_questions(scene: dict[str, Any]) -> list[dict[str, Any]]:
    tasks: list[dict[str, Any]] = []
    object_index = build_object_index(scene)

    def add(category: str, difficulty: str, question: str, query: dict[str, Any], method: str) -> None:
        answer, object_ids, shelf_ids = compute_answer(scene, query, object_index)
        tasks.append({
            "task_id": f"{scene['scene_id']}_Q{len(tasks) + 1:03d}",
            "scene_id": scene["scene_id"],
            "image": scene["image"],
            "category": category,
            "difficulty": difficulty,
            "question": question,
            "answer": answer,
            "answer_type": "integer" if isinstance(answer, int) else "string",
            "query": query,
            "evidence_object_ids": object_ids,
            "evidence_shelf_ids": shelf_ids,
            "verification_method": method,
        })

    shelf_ids = [s["id"] for s in scene["shelves"]]
    colors = sorted({o["color"] for o in scene["objects"]})

    # Counting: one task per shelf, using a color actually present in the scene.
    for shelf_id in shelf_ids:
        shelf_objects = object_index.get(shelf_id, [])
        if shelf_objects:
            color = sorted(o["color"] for o in shelf_objects)[0]
            add("counting", "easy",
                f"How many {color} packages are visible on shelf {shelf_id}?",
                {"op": "count_color_on_shelf", "shelf_id": shelf_id, "color": color},
                "integer_exact_match")

    # Attribute recognition: refer to the leftmost visible package on each shelf.
    for shelf_id in shelf_ids:
        if object_index.get(shelf_id):
            add("attribute_recognition", "easy",
                f"What color is the leftmost package on shelf {shelf_id}?",
                {"op": "leftmost_color", "shelf_id": shelf_id},
                "normalized_string_exact_match")

    # Spatial reasoning: shelves are ordered top-to-bottom and visibly labelled.
    for index in range(1, len(shelf_ids)):
        shelf_id = shelf_ids[index]
        add("spatial_reasoning", "medium",
            f"Which shelf is immediately above shelf {shelf_id}?",
            {"op": "shelf_above", "shelf_id": shelf_id},
            "normalized_string_exact_match")

    # OCR: labels are rendered from the SKU metadata on each visible package.
    for shelf_id in shelf_ids:
        if object_index.get(shelf_id):
            add("ocr", "medium",
                f"Read the SKU printed on the leftmost package on shelf {shelf_id}.",
                {"op": "sku_leftmost", "shelf_id": shelf_id},
                "normalized_string_exact_match")

    # Multi-step: identify shelves containing blue, then count red packages on them.
    add("multi_step_reasoning", "hard",
        "Consider only shelves that contain at least one blue package. How many red packages are on those shelves in total?",
        {"op": "count_red_on_shelves_with_blue"},
        "integer_exact_match")

    return tasks
