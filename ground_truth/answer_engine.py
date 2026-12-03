"""Compute reference answers from scene metadata, never from evaluated models."""
from __future__ import annotations

from typing import Any


def objects_on_shelf(scene: dict[str, Any], shelf_id: str) -> list[dict[str, Any]]:
    return [o for o in scene["objects"] if o["shelf_id"] == shelf_id and o.get("visible", True)]


def compute_answer(scene: dict[str, Any], query: dict[str, Any]) -> tuple[Any, list[str], list[str]]:
    """Return (answer, evidence_object_ids, evidence_shelf_ids)."""
    op = query["op"]

    if op == "count_color_on_shelf":
        matches = [o for o in objects_on_shelf(scene, query["shelf_id"])
                   if o["color"] == query["color"]]
        return len(matches), [o["id"] for o in matches], [query["shelf_id"]]

    if op == "leftmost_color":
        candidates = objects_on_shelf(scene, query["shelf_id"])
        if not candidates:
            raise ValueError("Cannot answer leftmost_color for an empty shelf")
        target = min(candidates, key=lambda o: (o["center"][0], o["id"]))
        return target["color"], [target["id"]], [query["shelf_id"]]

    if op == "shelf_above":
        shelf_ids = [s["id"] for s in scene["shelves"]]
        index = shelf_ids.index(query["shelf_id"])
        if index == 0:
            raise ValueError("The top shelf has no shelf above it")
        answer = shelf_ids[index - 1]
        return answer, [], [query["shelf_id"], answer]

    if op == "sku_leftmost":
        candidates = objects_on_shelf(scene, query["shelf_id"])
        if not candidates:
            raise ValueError("Cannot answer sku_leftmost for an empty shelf")
        target = min(candidates, key=lambda o: (o["center"][0], o["id"]))
        return target["sku"], [target["id"]], [query["shelf_id"]]

    if op == "count_red_on_shelves_with_blue":
        blue_shelves = {
            shelf["id"] for shelf in scene["shelves"]
            if any(o["color"] == "blue" for o in objects_on_shelf(scene, shelf["id"]))
        }
        blue_witnesses = [o for o in scene["objects"]
                          if o["shelf_id"] in blue_shelves and o["color"] == "blue"]
        red_matches = [o for o in scene["objects"]
                       if o["shelf_id"] in blue_shelves and o["color"] == "red"
                       and o.get("visible", True)]
        evidence = [o["id"] for o in blue_witnesses + red_matches]
        return len(red_matches), evidence, sorted(blue_shelves)

    raise ValueError(f"Unsupported query operation: {op}")
