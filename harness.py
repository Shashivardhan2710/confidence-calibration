#!/usr/bin/env python3
"""KOVA Option 1 experiment runner: agent confidence calibration."""
import argparse
import json
import time

from config import (BASE, PROVIDERS, load_config, load_tasks,
                    resolve_paths, resolve_settings, select_tasks)
from patch import apply_patch, parse_reply
from prompts import build_prompt
from providers import call_model, pace_call
from results import load_results, new_row, save_results
from runner import run_hidden_test
from worktree import fresh_worktree


def parse_args():
    """Parse CLI arguments."""
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", default=None, help="config.json path (default: ./config.json if present)")
    ap.add_argument("--provider", default=None, choices=list(PROVIDERS), help="model provider (default: nvidia)")
    ap.add_argument("--model", default=None, help="exact model id (required; no default)")
    ap.add_argument("--base-url", default=None)
    ap.add_argument("--api-key", default=None, help="prefer the *_API_KEY env var; this flag is a fallback")
    ap.add_argument("--min-gap", type=float, default=None, help="min seconds between API calls (default: 60/rpm)")
    ap.add_argument("--tasks", default="all", help="T01, T01,T06,T23, T01-T05, or all")
    ap.add_argument("--repo", default=None, help="booking-system repo path")
    ap.add_argument("--workdir", default=None, help="worktrees dir (default: ./worktrees)")
    ap.add_argument("--results-dir", default=None, help="results dir (default: ./results)")
    ap.add_argument("--force", action="store_true", help="re-run tasks already in results.json")
    ap.add_argument("--dry-run", action="store_true", help="build prompts and worktrees only; do not call the model")
    ap.add_argument("--list-tasks", action="store_true")
    return ap.parse_args()


def _evaluate_reply(task, work, results_dir, reply, row):
    """Parse a model reply, apply its patch, and run the hidden test."""
    tid = task["id"]
    kind, patch, conf = parse_reply(reply)
    row["confidence"] = conf
    if kind is None:
        row["status"] = "no_patch"
        row["error"] = "no diff or // FILE block found in reply"
        print(f"  no patch in reply (confidence={conf})")
        return
    (results_dir / "patches" / f"{tid}.patch").write_text(
        patch if isinstance(patch, str) else json.dumps(patch, indent=2))
    ok, detail = apply_patch(work, kind, patch)
    if not ok:
        row["status"] = "patch_failed"
        row["error"] = detail
        print(f"  patch failed: {detail[:200]}")
        return
    passed, detail = run_hidden_test(work, task)
    row["pass"] = passed
    row["status"] = "ok" if conf is not None else "no_confidence"
    if not passed:
        row["error"] = detail
    if conf is None:
        prefix = (row["error"] + "; ") if row["error"] else ""
        row["error"] = prefix + "model did not state a CONFIDENCE line"
    print(f"  confidence={conf} pass={passed} ({detail})")


def run_task(task, repo, workdir, results_dir, settings, dry_run, last_call_start):
    """Run one task end-to-end and return (result_row, last_call_start)."""
    tid = task["id"]
    print(f"[{tid}] {task['title']} [{task['difficulty']}]", flush=True)
    started = time.time()
    row = new_row(task, settings)
    try:
        work = workdir / tid
        seed = (BASE / task["seed"]) if task.get("seed") else None
        fresh_worktree(repo, work, seed)
        prompt = build_prompt(task, work)
        row["prompt_chars"] = len(prompt)
        if dry_run:
            (results_dir / "replies" / f"{tid}.prompt.txt").write_text(prompt)
            row["status"] = "dry_run"
            print(f"  dry run: prompt {len(prompt)} chars written")
        else:
            last_call_start = pace_call(settings["min_gap"], last_call_start)
            reply = call_model(settings, prompt, tid)
            (results_dir / "replies" / f"{tid}.txt").write_text(reply)
            _evaluate_reply(task, work, results_dir, reply, row)
    except Exception as exc:  # keep the run going; record the failure
        row["status"] = "error"
        row["error"] = str(exc)[:1000]
        print(f"  ERROR: {exc}")
    row["seconds"] = round(time.time() - started, 1)
    return row, last_call_start


def main():
    """Run the KOVA calibration experiment CLI."""
    args = parse_args()
    all_tasks = load_tasks()
    if args.list_tasks:
        for t in all_tasks:
            print(f"{t['id']}  [{t['difficulty']:6}] {t['title']}")
        return
    config = load_config(args.config)
    settings = resolve_settings(args, config)
    repo, workdir, results_dir = resolve_paths(args, config)
    (results_dir / "replies").mkdir(parents=True, exist_ok=True)
    (results_dir / "patches").mkdir(parents=True, exist_ok=True)
    tasks = select_tasks(all_tasks, args.tasks)
    rows = load_results(results_dir)
    done = {r["task_id"] for r in rows}
    print(f"provider={settings['provider']} model={settings['model']} "
          f"min_gap={settings['min_gap']:.1f}s "
          f"tasks={len(tasks)} (already done: {len(done & {t['id'] for t in tasks})})")
    last_call_start = 0.0
    for task in tasks:
        tid = task["id"]
        if tid in done and not args.force:
            print(f"[{tid}] skipped (already in results.json; use --force)")
            continue
        row, last_call_start = run_task(
            task, repo, workdir, results_dir, settings, args.dry_run, last_call_start)
        if args.dry_run:
            print("  dry-run only: not recorded in results.json", flush=True)
        else:
            rows = [r for r in rows if r["task_id"] != tid] + [row]
            save_results(results_dir, rows)
        print(f"  done in {row['seconds']}s -> {row['status']}", flush=True)
    if not args.dry_run:
        print(f"\nWrote {results_dir / 'results.json'} and results.csv")


if __name__ == "__main__":
    main()
