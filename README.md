# VisualBench – Milestone 1

A reproducible procedural warehouse-scene generator for the Innodata AI Hackathon, Track 2.

## Requirements
- Python 3.10+
- Windows, macOS, or Linux

## Windows setup (PowerShell)

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

If PowerShell blocks activation, use:
```powershell
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Generate one scene

```powershell
python generate.py --seed 12345 --count 1
```

Outputs:
- `dataset/images/VB_00012345.png`
- `dataset/metadata/VB_00012345.json`

Generate 100 reproducible scenes:
```powershell
python generate.py --seed 1000 --count 100
```

## Run tests

```powershell
pytest -q
```

## Current scope and limitations

- The renderer uses simple 2D procedural graphics.
- Objects are placed in separate horizontal slots to avoid unintended overlap.
- Metadata is the source of truth and is used directly by the renderer.
- This milestone does not yet generate questions, simulate occlusion, or call vision models.
- SKU labels are small synthetic text; OCR benchmark tasks will require a dedicated legibility check in a later milestone.

## Reproducibility

The same seed and configuration produce the same scene metadata and arrangement.
Use distinct seed ranges for development, validation, and held-out test sets.
