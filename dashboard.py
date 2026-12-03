
"""Streamlit dashboard for inspecting VisualBench data and evaluation results."""

import json
from pathlib import Path

import pandas as pd
import streamlit as st


st.set_page_config(page_title="VisualBench", layout="wide")

st.title("VisualBench | Visual Understanding Benchmark")
st.caption(
    "Synthetic warehouse scenes • independently computed references "
    "• multimodal model evaluation"
)

# --------------------------------------------------
# Dataset
# --------------------------------------------------

benchmark_path = Path("dataset/questions/benchmark.json")

if not benchmark_path.exists():
    st.warning("Benchmark not found. Run python build_benchmark.py first.")
    st.stop()

bench = json.loads(benchmark_path.read_text(encoding="utf-8"))
tasks = bench.get("tasks", [])

c1, c2, c3 = st.columns(3)

c1.metric("Scenes", bench.get("source_scene_count", 0))
c2.metric("Validated tasks", len(tasks))
c3.metric("Validation failures", bench.get("validation_failure_count", 0))


# --------------------------------------------------
# Dataset explorer
# --------------------------------------------------

st.subheader("Dataset explorer")

if tasks:
    selected = st.selectbox(
        "Select task",
        tasks,
        format_func=lambda x: f"{x['task_id']} · {x['category']}"
    )

    left, right = st.columns([1, 1])

    img = Path(selected["image"])

    if not img.exists():
        img = Path.cwd() / img

    if img.exists():
        left.image(str(img), width="stretch")
    else:
        left.error(f"Image missing: {img}")

    right.markdown(f"**Question:** {selected['question']}")

    with right.expander("Reference answer (for dataset inspection)"):
        st.write(selected["answer"])
        st.write(
            "Evidence objects:",
            selected.get("evidence_object_ids", [])
        )
        st.write(
            "Verification:",
            selected.get("verification_method")
        )

    st.dataframe(
        pd.DataFrame(tasks)[
            ["task_id", "category", "difficulty", "question"]
        ],
        width="stretch"
    )


# --------------------------------------------------
# Model evaluation results
# --------------------------------------------------

st.subheader("Model evaluation results")

results_dir = Path("results")

result_files = (
    sorted(results_dir.glob("*.json"))
    if results_dir.exists()
    else []
)

if not result_files:
    st.info(
        "No model results yet. Run evaluate.py with an API or Ollama model."
    )

else:
    frames = []

    for file in result_files:
        try:
            data = json.loads(file.read_text(encoding="utf-8"))
            frames.extend(data.get("results", []))
        except (json.JSONDecodeError, OSError) as error:
            st.warning(f"Could not read {file.name}: {error}")

    if frames:
        df = pd.DataFrame(frames)

        # Ensure expected columns exist
        required_columns = {
            "status",
            "model",
            "category",
            "correct",
            "latency_ms",
            "task_id"
        }

        missing = required_columns - set(df.columns)

        if missing:
            st.error(
                "Evaluation results are missing columns: "
                + ", ".join(sorted(missing))
            )
            st.stop()

        successful = df[df["status"] == "success"].copy()

        if not successful.empty:
            summary = (
                successful
                .groupby(["model", "category"])
                .agg(
                    accuracy=("correct", "mean"),
                    mean_latency_ms=("latency_ms", "mean"),
                    n=("task_id", "count")
                )
                .reset_index()
            )

            summary["accuracy_percent"] = (
                summary["accuracy"] * 100
            ).round(1)

            summary["mean_latency_ms"] = (
                summary["mean_latency_ms"]
            ).round(1)

            st.markdown("**Model performance summary**")

            st.dataframe(
                summary[
                    [
                        "model",
                        "category",
                        "accuracy_percent",
                        "mean_latency_ms",
                        "n"
                    ]
                ],
                width="stretch"
            )

            # IMPORTANT:
            # Keep model names as values, not pivoted column names.
            # This avoids Altair interpreting names such as "7b"
            # as encoding shorthand.

            st.markdown("**Accuracy by category and model**")

            chart_data = summary[
                ["category", "model", "accuracy_percent"]
            ].copy()

            st.bar_chart(
                data=chart_data,
                x="category",
                y="accuracy_percent",
                color="model",
                width="stretch"
            )

        else:
            st.info("No successful model evaluations found.")

        # --------------------------------------------------
        # Incorrect answers and provider errors
        # --------------------------------------------------

        st.subheader("Incorrect answers and provider errors")

        bad = df[
            (df["status"] != "success")
            | (
                (df["status"] == "success")
                & (~df["correct"].fillna(False).astype(bool))
            )
        ]

        if bad.empty:
            st.success("No incorrect answers or provider errors found.")
        else:
            st.dataframe(bad, width="stretch")

    else:
        st.info("The result files do not contain any evaluation records.")
