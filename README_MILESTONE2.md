# VisualBench – Milestone 2: Automated Visual Question Factory

This milestone adds five deterministic task categories to the Milestone 1 warehouse scene generator:

- Counting
- Attribute recognition
- Spatial reasoning (relative shelf order)
- OCR (synthetic SKU labels)
- Multi-step reasoning

## Run

From the VisualBench project root:

```powershell
python generate.py --seed 1000 --count 100
python build_benchmark.py
python -m pytest -q
```

The task dataset is written to `dataset/questions/benchmark.json`.

## Ground-truth independence

`ground_truth/answer_engine.py` computes answers from scene metadata and a structured query. No evaluated vision model is used to create reference answers. Each task records the object and shelf IDs that support its answer.

`ground_truth/validators.py` independently recomputes each answer, checks evidence IDs, checks visibility and image dimensions, and inspects the rendered evidence regions for non-empty visual content.

## Scope notes

- Spatial questions currently concern the visible vertical ordering of labelled shelves, not arbitrary 3D object relations.
- OCR questions use SKU strings rendered by the procedural renderer. The reference text comes from the renderer's source string; a later milestone should add a separate OCR legibility audit and human-reviewed sample.
- The validator verifies that evidence regions contain rendered image content, but it does not prove human legibility for every visual detail. Keep this limitation explicit in benchmark reporting.
