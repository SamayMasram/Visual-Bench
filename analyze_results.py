"""Summarize prediction files by model and visual task category."""
import argparse, json
from collections import defaultdict
from pathlib import Path

def main():
    p=argparse.ArgumentParser(); p.add_argument("files", nargs="+", help="prediction JSON files"); a=p.parse_args()
    print("model,category,successful,accuracy_percent,mean_latency_ms")
    for file in a.files:
        d=json.loads(Path(file).read_text(encoding="utf-8")); groups=defaultdict(list)
        for r in d["results"]:
            if r["status"] == "success": groups[r["category"]].append(r)
        for cat, rows in sorted(groups.items()):
            acc=sum(x["correct"] for x in rows)/len(rows)*100
            latency=sum(x["latency_ms"] for x in rows)/len(rows)
            print(f"{d['model']},{cat},{len(rows)},{acc:.1f},{latency:.0f}")
if __name__ == "__main__": main()
