# VisualBench – Final Integrated Track 2 Project

VisualBench is a reproducible synthetic visual-task factory for evaluating multimodal models on warehouse inventory scenes.

## What is included

- Procedural warehouse image generation with deterministic seeds (Milestone 1).
- Structured scene metadata and five task categories: counting, attribute recognition, shelf-order spatial questions, synthetic SKU reading, and multi-step counting (Milestone 2).
- Deterministic reference-answer computation and task validation independent of evaluated models.
- Model adapters for local Ollama vision models and OpenAI-compatible frontier vision APIs.
- Prediction storage, exact/normalized answer scoring, category-level analysis, and a Streamlit dashboard.
- Automated tests for generator, task factory, and scoring helpers.

## Requirements

Python 3.10+. For frontier API evaluation, obtain an API key and check the provider's current vision model/API format and usage limits. For local evaluation, install Ollama and pull a compatible vision model.

## Windows setup (PowerShell)

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env`. Keep real credentials private and never commit `.env`.

## Generate images and tasks

```powershell
python generate.py --seed 1000 --count 100
python build_benchmark.py
python -m pytest -q
```

The generator writes `dataset/images/` and `dataset/metadata/`. The task factory writes `dataset/questions/benchmark.json`.

## Evaluate a local Ollama vision model

In another terminal, start Ollama and pull a compatible vision model, for example:

```powershell
ollama pull llava:7b
```

Set `OLLAMA_VISION_MODEL=llava:7b` in `.env`, then run:

```powershell
python evaluate.py --provider ollama --limit 20 --output results/ollama_llava.json
```

Model availability, image support, memory requirements and model names depend on your Ollama installation. A 7B vision model may be too large for a low-VRAM machine; choose a smaller compatible model if necessary.

## Evaluate a frontier API

Set `VISION_API_KEY`, `VISION_API_BASE_URL`, and `VISION_API_MODEL` in `.env`. The included adapter uses the OpenAI-compatible Chat Completions format with image data URLs. For a provider that does not support this format, implement a provider-specific adapter in `models.py` rather than assuming compatibility.

```powershell
python evaluate.py --provider api --limit 20 --output results/frontier.json
```

Do not put API keys in source code or upload `.env`. API calls may incur charges.

## Compare results and dashboard

```powershell
python analyze_results.py results/ollama_llava.json results/frontier.json
streamlit run dashboard.py
```

Open the local Streamlit URL shown in the terminal.

## Reproducible experiment protocol

1. Generate a fixed benchmark once and preserve its seed, metadata and benchmark JSON.
2. Use exactly the same image files and questions for every model.
3. Keep prompts, model identifiers, image sizes and generation parameters fixed and document them.
4. Separate provider errors from incorrect model answers. Report accuracy over successful calls and report failure rate separately.
5. Do not expose reference answers or scene metadata to evaluated models.
6. Preserve raw responses, timestamps if added, model versions and evaluation outputs.
7. Use a held-out test seed range that was not used while designing question templates.

## Ground truth and limitations

Reference answers are calculated by Python from scene metadata, which is authored by the procedural generator and used to render the corresponding image. Evaluated models do not create or validate their own references. Validators recompute answers, check evidence IDs, visibility flags and image evidence regions.

This is a synthetic benchmark, not proof of warehouse deployment readiness. Current spatial tasks concern shelf ordering, not general 3D spatial reasoning. OCR reference strings come from renderer source metadata; the current validator does not independently guarantee human-readable OCR for every image. Add an OCR engine/human audit before making strong OCR claims. Current scenes do not yet model realistic occlusion or complex camera geometry. Document these limitations in findings.

## Project structure

```text
VisualBench/
├── generator/             # Scene metadata and image renderer
├── question_engine/       # Task generation
├── ground_truth/          # Reference answer engine and validators
├── models.py              # Ollama and OpenAI-compatible adapters
├── evaluate.py            # Run and score model predictions
├── analyze_results.py     # Category-level summaries
├── dashboard.py           # Streamlit dataset/results explorer
├── dataset/               # Images, metadata, benchmark JSON
├── results/                # Created when model runs are saved
└── tests/                  # Automated tests
```
