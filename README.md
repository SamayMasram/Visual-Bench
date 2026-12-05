# VisualBench

**A reproducible synthetic visual-understanding benchmark for warehouse inventory scenes.**

VisualBench generates synthetic warehouse images, creates questions about their visible contents, computes reference answers independently of the evaluated vision models, validates benchmark records, and evaluates local or API-based multimodal models.

> **Project status:** The benchmark-generation and validation pipeline has been run successfully on the included project snapshot. The recorded verification was 9 passing automated tests, 6 scenes, 72 generated tasks, and 0 validation failures. Actual evaluations against external frontier models or local vision models must be run separately; no model-accuracy result is implied by these checks.

## 1. Features

- Deterministic procedural warehouse-scene generation using numeric seeds.
- JSON scene metadata paired with rendered PNG images.
- Five question categories:
  - **Counting:** count objects matching a condition.
  - **Attribute recognition:** identify visible object properties.
  - **Spatial reasoning:** reason about relative shelf order.
  - **OCR:** read synthetic SKU labels.
  - **Multi-step reasoning:** combine more than one condition or operation.
- Python reference-answer engine that computes answers from generated scene metadata.
- Validators that recompute answers and check evidence IDs, visibility, image dimensions, and rendered evidence regions.
- Evaluation adapters for Ollama vision models and OpenAI-compatible vision APIs.
- Saved predictions, answer scoring, category summaries, and a Streamlit dashboard.

## 2. Project structure

```text
VisualBench/
├── generator/
│   ├── scene_generator.py       # Creates structured warehouse scenes
│   └── warehouse_renderer.py    # Renders scenes as PNG images
├── question_engine/
│   └── question_generator.py    # Creates benchmark questions
├── ground_truth/
│   ├── answer_engine.py         # Computes reference answers
│   └── validators.py            # Validates answers and evidence
├── dataset/
│   ├── images/                  # Rendered warehouse scenes
│   ├── metadata/                # Scene metadata JSON files
│   └── questions/
│       └── benchmark.json       # Generated benchmark tasks
├── results/                     # Model evaluation output files
├── tests/                       # Automated tests
├── generate.py                  # Scene-generation CLI
├── build_benchmark.py           # Question and validation pipeline
├── models.py                    # Vision-model provider adapters
├── evaluate.py                  # Model evaluation CLI
├── analyze_results.py           # Result summaries
├── dashboard.py                 # Streamlit dashboard
├── requirements.txt
└── .env.example
```

## 3. Requirements

- Python 3.10 or newer.
- Windows 10/11, macOS, or Linux.
- Internet access to install Python packages.
- For local model evaluation: [Ollama](https://ollama.com/) and a compatible vision model.
- For API evaluation: an API key and a vision model endpoint compatible with the adapter's OpenAI-style Chat Completions request format.

A local vision model's memory requirements depend on its size, quantization, image resolution, and context settings. A 7B model may not fit comfortably on a computer with 4 GB of GPU VRAM. Choose a smaller compatible vision model or use CPU inference if supported by your setup.

## 4. Installation on Windows

Open PowerShell in the `VisualBench` project directory.

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

If PowerShell prevents virtual-environment activation, run the environment's Python directly:

```powershell
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Copy the example environment file:

```powershell
Copy-Item .env.example .env
```

Edit `.env` only for the provider you intend to use. Never commit or share a real API key.

## 5. Generate warehouse scenes

Generate one scene:

```powershell
python generate.py --seed 12345 --count 1
```

Generate 100 scenes with reproducible consecutive seeds:

```powershell
python generate.py --seed 1000 --count 100
```

Optional generator arguments:

- `--seed`: starting random seed (default: `12345`).
- `--count`: number of scenes (default: `1`).
- `--output`: output directory (default: `dataset`).
- `--shelves`: number of shelves (default: `3`).

The generated files are written to:

```text
dataset/images/<scene_id>.png
dataset/metadata/<scene_id>.json
```

The same seed and configuration are intended to reproduce the same scene arrangement and metadata. Use separate seed ranges for development and held-out evaluation data.

## 6. Build and validate the benchmark

After generating scenes, run:

```powershell
python build_benchmark.py
```

The generated task dataset is saved to:

```text
dataset/questions/benchmark.json
```

Each task contains a question, reference answer, category, scene identifier, and supporting evidence information. The reference-answer engine uses the scene metadata; it does not ask an evaluated vision model to produce the answer.

Run the automated test suite:

```powershell
python -m pytest -q
```

## 7. Evaluate a local Ollama vision model

Install and start Ollama, then pull a vision model that your machine can run. For example:

```powershell
ollama pull llava:7b
```

Set the following values in `.env` to match the model you installed:

```dotenv
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_VISION_MODEL=llava:7b
```

Run a small evaluation first:

```powershell
python evaluate.py --provider ollama --limit 20 --output results/ollama_results.json
```

Run the full benchmark by omitting `--limit` or setting it to `0`:

```powershell
python evaluate.py --provider ollama --output results/ollama_full.json
```

For providers that support concurrent requests, parallel evaluation can be enabled
with `--workers`:

```powershell
python evaluate.py --provider ollama --workers 4 --output results/ollama_parallel.json
```

You can override the model or server URL from the command line. Check `python evaluate.py --help` for the available options.

## 8. Evaluate a frontier vision API

The included API adapter expects an OpenAI-compatible Chat Completions endpoint that accepts image data URLs. Set the provider details in `.env`:

```dotenv
VISION_API_KEY=your_api_key_here
VISION_API_BASE_URL=https://api.openai.com/v1
VISION_API_MODEL=your_vision_model_name
VISION_API_NAME=frontier-vision
```

Use the endpoint and model name required by your provider. Then run:

```powershell
python evaluate.py --provider api --limit 20 --output results/frontier_results.json
```

For a full run:

```powershell
python evaluate.py --provider api --output results/frontier_full.json
```

**Cost and compatibility:** API calls may incur charges. The adapter is not a universal integration for every model provider. If a provider uses a different request or image format, add a provider-specific adapter in `models.py`. Do not put API keys directly in Python source code.

## 9. Analyze results

Pass one or more result JSON files to the analysis script:

```powershell
python analyze_results.py results/ollama_results.json results/frontier_results.json
```

The evaluation output stores each task's model prediction, status, latency, reference answer, and correctness result. Accuracy is calculated over successful calls; provider errors should be reported separately rather than treated as ordinary incorrect visual answers.

## 10. Launch the dashboard

Run:

```powershell
streamlit run dashboard.py
```

Open the local URL printed in the terminal. The dashboard provides:

- Scene and benchmark validation totals.
- A dataset explorer for images, questions, reference answers, and evidence details.
- Model result summaries by category.
- Accuracy and latency information.
- A chart comparing model accuracy by category.
- A table of incorrect answers and provider errors.

If you update the dashboard, use Streamlit's current `width="stretch"` argument instead of the deprecated `use_container_width=True` argument. Keep model identifiers as values in chart data rather than pivoting model names into column names; identifiers such as `7b` can otherwise be interpreted as Altair encoding shorthand.

## 11. Recommended experiment protocol

For a fair and repeatable comparison:

1. Generate the benchmark once and preserve the seed, images, metadata, and benchmark JSON.
2. Give every model exactly the same images and questions.
3. Keep prompts, image dimensions, model identifiers, and generation settings fixed where possible.
4. Do not provide reference answers or scene metadata to the evaluated model.
5. Preserve raw model responses and evaluation JSON files.
6. Record provider, model/version, date, configuration, successful-call count, error count, latency, and accuracy.
7. Report accuracy over successful calls and report provider failure rate separately.
8. Reserve a seed range for held-out testing that was not used while designing question templates.
9. Review a sample of generated images and questions manually before presenting benchmark conclusions.

## 12. Ground-truth design and limitations

The reference-answer engine calculates answers from the structured scene metadata used to render each image. The evaluated model is not used to create its own reference answer. Validators recompute answers and inspect evidence identifiers and rendered image regions.

The current benchmark is synthetic and has important limits:

- Spatial questions currently test relative shelf ordering, not general 3D spatial reasoning.
- OCR reference strings come from the source SKU text in metadata. The current validator does not independently guarantee that every SKU is human-readable in the rendered image. Add an OCR legibility audit and/or human review before making strong OCR claims.
- Evidence-region checks confirm that image content exists in the selected regions; they do not prove that every detail is visually unambiguous to a person.
- Scenes do not yet model realistic warehouse complexity, complex camera geometry, or comprehensive occlusion.
- Performance on these synthetic images does not establish readiness for real warehouse deployment.

These limitations should be included in any technical report or presentation. Treat results as measurements on this benchmark's defined task distribution.

## 13. Troubleshooting

**`Benchmark not found` in the dashboard**

Run `python build_benchmark.py` from the project root and confirm that `dataset/questions/benchmark.json` exists.

**Images are missing in the dashboard**

Run the dashboard from the VisualBench project root and check that the image paths recorded in `benchmark.json` point to files under `dataset/images/`.

**Ollama connection or model error**

Confirm that Ollama is running, the model has been pulled, and `OLLAMA_BASE_URL` is correct. Verify the model name with `ollama list`.

**API authentication or request error**

Check the API key, base URL, model name, account access, and provider's image-input format. Confirm that the provider supports the OpenAI-compatible Chat Completions interface expected by this adapter.

**Dashboard chart error involving a model name such as `7b`**

Do not pivot model names into chart column names. Keep the chart data in long format and pass the category, accuracy, and model fields explicitly to `st.bar_chart`.

## 14. License and data

No license terms are specified in this project snapshot. Add an appropriate license before public redistribution. The included images and metadata are procedurally generated project data.
