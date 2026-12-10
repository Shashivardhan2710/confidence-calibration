"""Result schema and JSON/CSV persistence helpers."""
import csv
import json

RESULT_FIELDS = [
    "task_id", "title", "difficulty", "kind", "provider", "model",
    "confidence", "pass", "status", "seconds", "temperature",
    "max_tokens", "prompt_chars", "test_class", "error",
    "reply_file", "patch_file",
]


def new_row(task, settings):
    """Create the initial result row dictionary for a task run."""
    tid = task["id"]
    return {
        "task_id": tid, "title": task["title"],
        "difficulty": task["difficulty"], "kind": task.get("kind", "bug"),
        "provider": settings["provider"], "model": settings["model"],
        "confidence": None, "pass": None, "status": "error",
        "seconds": None, "temperature": settings["temperature"],
        "max_tokens": settings["max_tokens"], "prompt_chars": None,
        "test_class": task["test_class"], "error": "",
        "reply_file": f"replies/{tid}.txt",
        "patch_file": f"patches/{tid}.patch",
    }


def load_results(results_dir):
    """Load existing rows from results.json, or return an empty list."""
    path = results_dir / "results.json"
    if path.exists():
        return json.loads(path.read_text())
    return []


def save_results(results_dir, rows):
    """Write rows to both results.json and results.csv."""
    results_dir.mkdir(parents=True, exist_ok=True)
    (results_dir / "results.json").write_text(
        json.dumps(rows, indent=2) + "\n")
    with open(results_dir / "results.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=RESULT_FIELDS)
        w.writeheader()
        for row in rows:
            w.writerow({k: row.get(k, "") for k in RESULT_FIELDS})
