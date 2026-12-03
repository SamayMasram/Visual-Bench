import json
from pathlib import Path

from generator.scene_generator import generate_scene
from generator.warehouse_renderer import render_scene
from question_engine.question_generator import generate_questions
from ground_truth.answer_engine import compute_answer
from ground_truth.validators import validate_task


def make_scene(tmp_path: Path, seed: int = 2026):
    scene = generate_scene(seed=seed)
    image_path = render_scene(scene, tmp_path / f"{scene['scene_id']}.png")
    return scene, image_path


def test_generates_all_five_categories(tmp_path):
    scene, image_path = make_scene(tmp_path)
    tasks = generate_questions(scene)
    categories = {task["category"] for task in tasks}
    assert categories == {
        "counting", "attribute_recognition", "spatial_reasoning", "ocr", "multi_step_reasoning"
    }
    assert all(not validate_task(scene, task, image_path) for task in tasks)


def test_answers_are_recomputed_from_metadata(tmp_path):
    scene, image_path = make_scene(tmp_path)
    for task in generate_questions(scene):
        answer, object_ids, shelf_ids = compute_answer(scene, task["query"])
        assert task["answer"] == answer
        assert task["evidence_object_ids"] == object_ids
        assert task["evidence_shelf_ids"] == shelf_ids
        assert validate_task(scene, task, image_path) == []


def test_validator_detects_tampered_answer(tmp_path):
    scene, image_path = make_scene(tmp_path)
    task = generate_questions(scene)[0]
    task["answer"] = 999
    errors = validate_task(scene, task, image_path)
    assert any("reference answer mismatch" in error for error in errors)


def test_question_ids_are_unique(tmp_path):
    scene, _ = make_scene(tmp_path)
    tasks = generate_questions(scene)
    ids = [task["task_id"] for task in tasks]
    assert len(ids) == len(set(ids))
