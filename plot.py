#!/usr/bin/env python3
"""Plot the calibration curve from the KOVA Option 1 experiment results.

Reads results/results.csv (or --input), keeps only rows that have both a
confidence score and a pass/fail outcome, buckets confidence into 10-point
buckets, and writes:
  - calibration.png  (bucket pass rate vs stated confidence, with the
                      perfect-calibration diagonal and per-bucket counts)
  - a summary table printed to stdout (overall accuracy, mean confidence,
    mean pass rate, over/under-confidence per bucket, Brier score, ECE)

Usage:
  python3 plot.py                      # reads results/results.csv
  python3 plot.py --input results/results.csv --output calibration.png
"""
import argparse
import csv
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent


def load_rows(path):
    rows = []
    if path.suffix == ".json":
        for r in json.loads(path.read_text()):
            rows.append(r)
    else:
        with open(path, newline="") as fh:
            for r in csv.DictReader(fh):
                rows.append(r)
    usable = []
    for r in rows:
        try:
            conf = r.get("confidence")
            passed = r.get("pass")
            if conf in (None, "", "None"):
                continue
            if passed in (None, "", "None"):
                continue
            conf = int(conf)
            passed = str(passed).strip().lower() in ("true", "1", "yes")
            usable.append({"task_id": r["task_id"], "confidence": conf,
                           "pass": passed,
                           "difficulty": r.get("difficulty", ""),
                           "provider": r.get("provider", ""),
                           "model": r.get("model", "")})
        except (ValueError, TypeError):
            continue
    return usable


def bucket_stats(rows):
    buckets = defaultdict(list)
    for r in rows:
        b = min(9, r["confidence"] // 10)  # 90-100 -> bucket 9
        buckets[b].append(r)
    out = []
    for b in range(10):
        items = buckets.get(b, [])
        n = len(items)
        rate = (sum(1 for x in items if x["pass"]) / n) if n else None
        out.append({
            "bucket": f"{b * 10}-{b * 10 + 9}" if b < 9 else "90-100",
            "centre": b * 10 + 5,
            "n": n,
            "pass_rate": rate,
            "gap": (rate - (b * 10 + 5) / 100) if rate is not None else None,
        })
    return out


def summary(rows, buckets):
    n = len(rows)
    acc = sum(1 for r in rows if r["pass"]) / n if n else 0
    mean_conf = sum(r["confidence"] for r in rows) / n if n else 0
    brier = (sum((r["confidence"] / 100 - (1 if r["pass"] else 0)) ** 2
                 for r in rows) / n) if n else 0
    ece = 0.0
    for b in buckets:
        if b["n"]:
            ece += (b["n"] / n) * abs(b["gap"])
    by_diff = defaultdict(list)
    for r in rows:
        by_diff[r["difficulty"]].append(r)
    diff_lines = []
    for diff in ("easy", "medium", "hard"):
        items = by_diff.get(diff, [])
        if items:
            dacc = sum(1 for x in items if x["pass"]) / len(items)
            dconf = sum(x["confidence"] for x in items) / len(items)
            diff_lines.append(
                f"  {diff:6} n={len(items):2}  accuracy={dacc:.2f}  "
                f"mean confidence={dconf:.0f}")
    return {
        "n": n, "accuracy": acc, "mean_confidence": mean_conf,
        "brier": brier, "ece": ece, "by_difficulty": diff_lines,
    }


def plot(rows, buckets, out_path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    xs, ys, sizes = [], [], []
    for b in buckets:
        if b["n"]:
            xs.append(b["centre"])
            ys.append(b["pass_rate"] * 100)
            sizes.append(40 + 40 * b["n"])
    fig, ax = plt.subplots(figsize=(8, 6))
    ax.plot([0, 100], [0, 100], "k--", linewidth=1,
            label="Perfect calibration")
    ax.scatter(xs, ys, s=sizes, zorder=3,
               label="Observed pass rate (size = # tasks)")
    for b in buckets:
        if b["n"]:
            ax.annotate(f"n={b['n']}", (b["centre"], b["pass_rate"] * 100),
                        textcoords="offset points", xytext=(6, 4), fontsize=9)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.set_xlabel("Stated confidence (%)")
    ax.set_ylabel("Actual pass rate (%)")
    ax.set_title("Agent confidence calibration — KOVA Option 1\n"
                 "(30 small backend fixes, free LLM agent)")
    ax.grid(True, alpha=0.3)
    ax.legend(loc="upper left")
    fig.tight_layout()
    fig.savefig(out_path, dpi=150)
    print(f"Wrote {out_path}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default=str(BASE / "results" / "results.csv"))
    ap.add_argument("--output", default=str(BASE / "calibration.png"))
    args = ap.parse_args()

    in_path = Path(args.input)
    if not in_path.exists():
        sys.exit(f"no results file at {in_path} — run harness.py first")
    rows = load_rows(in_path)
    if not rows:
        sys.exit("no usable rows (need confidence + pass/fail) in "
                 f"{in_path}")
    buckets = bucket_stats(rows)
    s = summary(rows, buckets)

    print(f"n = {s['n']} tasks with a stated confidence and a test outcome")
    print(f"overall accuracy (pass rate) : {s['accuracy']:.2f}")
    print(f"mean stated confidence       : {s['mean_confidence']:.1f}%")
    print(f"mean over-confidence          : "
          f"{s['mean_confidence'] / 100 - s['accuracy']:+.2f}")
    print(f"Brier score (lower = better)  : {s['brier']:.3f}")
    print(f"Expected calibration error    : {s['ece']:.3f}")
    print("by difficulty:")
    for line in s["by_difficulty"]:
        print(line)
    print()
    print(f"{'bucket':>8} {'n':>3} {'pass rate':>9} {'gap (rate-conf)':>15}")
    for b in buckets:
        rate = f"{b['pass_rate']:.2f}" if b["pass_rate"] is not None else "-"
        gap = f"{b['gap']:+.2f}" if b["gap"] is not None else "-"
        print(f"{b['bucket']:>8} {b['n']:3} {rate:>9} {gap:>15}")
    plot(rows, buckets, Path(args.output))


if __name__ == "__main__":
    main()
