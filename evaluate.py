"""Run model predictions and compare with benchmark reference answers."""
from __future__ import annotations
import argparse, json, re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from dotenv import load_dotenv
from models import OllamaVision, OpenAICompatibleVision


def normalize(value):
    if isinstance(value, str): return re.sub(r"\s+", " ", value.strip().lower())
    return value

def score(task, prediction):
    return normalize(task["answer"]) == normalize(prediction)

def main():
    load_dotenv()
    p = argparse.ArgumentParser()
    p.add_argument("--benchmark", default="dataset/questions/benchmark.json")
    p.add_argument("--provider", choices=["ollama", "api"], required=True)
    p.add_argument("--model", default=None)
    p.add_argument("--base-url", default=None)
    p.add_argument("--limit", type=int, default=0, help="0 means all tasks")
    p.add_argument("--output", default="results/predictions.json")
    p.add_argument("--workers", type=int, default=1, help="Number of parallel model requests (default: 1)")
    a = p.parse_args()
    if a.workers < 1:
        p.error("--workers must be at least 1")
    if a.provider == "ollama":
        model = OllamaVision(model=a.model, base_url=a.base_url)
    else:
        model = OpenAICompatibleVision(model=a.model, base_url=a.base_url)
    data = json.loads(Path(a.benchmark).read_text(encoding="utf-8"))
    tasks = data["tasks"][:a.limit] if a.limit else data["tasks"]
    results = []

    def predict_task(task):
        image = Path(task["image"])
        if not image.is_absolute() and not image.exists():
            image = Path.cwd() / image
        pred = model.predict(str(image), task["question"])
        record = {
            "task_id": task["task_id"],
            "scene_id": task["scene_id"],
            "category": task["category"],
            "question": task["question"],
            "reference_answer": task["answer"],
            **pred,
        }
        record["correct"] = (
            score(task, pred["prediction"])
            if pred["status"] == "success"
            else False
        )
        return record

    if a.workers == 1:
        predictions = (predict_task(task) for task in tasks)
    else:
        executor = ThreadPoolExecutor(max_workers=a.workers)
        predictions = executor.map(predict_task, tasks)

    try:
        for i, (task, record) in enumerate(zip(tasks, predictions), 1):
            results.append(record)
            print(
                f"[{i}/{len(tasks)}] {record['task_id']} "
                f"{record['status']} correct={record['correct']}"
            )
    finally:
        if a.workers > 1:
            executor.shutdown(wait=True)
    output = Path(a.output); output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps({"model": model.name, "task_count": len(results), "results": results}, indent=2), encoding="utf-8")
    ok = [r for r in results if r["status"] == "success"]
    accuracy = sum(r["correct"] for r in ok) / len(ok) * 100 if ok else 0
    print(f"Saved: {output}\nSuccessful: {len(ok)}/{len(results)} | Accuracy among successful calls: {accuracy:.1f}%")

if __name__ == "__main__": main()
