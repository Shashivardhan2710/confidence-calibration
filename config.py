"""Configuration loading, provider defaults, and task selection."""
import json
import os
import re
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
TASKS_FILE = BASE / "tasks.json"
DEFAULT_CONFIG = BASE / "config.json"
DEFAULT_REPO = "/home/hatch/workspace/booking-system-review"

# Provider defaults. base_url None means the user must supply it.
# rpm = published/assumed requests-per-minute; used only to pace calls.
PROVIDERS = {
    "nvidia": {
        "base_url": "https://integrate.api.nvidia.com/v1",
        "api_key_env": "NVIDIA_API_KEY",
        "rpm": 40,
        "extra_headers": {},
        "note": "NVIDIA free API, 40 requests/min.",
    },
    "openrouter": {
        "base_url": "https://openrouter.ai/api/v1",
        "api_key_env": "OPENROUTER_API_KEY",
        "rpm": 20,
        "extra_headers": {
            "HTTP-Referer": "https://github.com/Shashivardhan2710/Distributed_resource_booking_system",
            "X-Title": "Agent confidence calibration experiment",
        },
        "note": "OpenRouter free tier; rate limits vary by model.",
    },
    "opencode": {
        "base_url": None,
        "api_key_env": "OPENCODE_API_KEY",
        "rpm": 20,
        "extra_headers": {},
        "note": "OpenCode free: set base_url in config.json or OPENCODE_BASE_URL "
                "to the OpenAI-compatible endpoint your OpenCode free setup uses.",
    },
    "stub": {
        "base_url": None,
        "api_key_env": None,
        "rpm": 0,
        "extra_headers": {},
        "note": "Local canned replies from stub_replies/<task>.txt; no network.",
    },
}


def load_tasks():
    """Load the task definitions from tasks.json."""
    data = json.loads(TASKS_FILE.read_text())
    return data["tasks"]


def load_config(path):
    """Load configuration from an explicit path or ./config.json if present."""
    if path and Path(path).exists():
        return json.loads(Path(path).read_text())
    if DEFAULT_CONFIG.exists():
        return json.loads(DEFAULT_CONFIG.read_text())
    return {}


def resolve_settings(args, config):
    """Resolve provider, model, base URL, API key, and pacing. Model has NO default."""
    provider = (args.provider or config.get("provider")
                or os.environ.get("CALIBRATION_PROVIDER") or "nvidia")
    if provider not in PROVIDERS:
        sys.exit(f"Unknown provider {provider!r}. Choose from: "
                 + ", ".join(PROVIDERS))
    pdef = PROVIDERS[provider]
    pconf = (config.get("providers", {}) or {}).get(provider, {})

    model = (args.model or config.get("model")
             or os.environ.get("CALIBRATION_MODEL"))
    if provider != "stub" and not model:
        sys.exit(
            "No model configured. The harness does not hardcode a model: "
            "pass --model <model-id>, set CALIBRATION_MODEL, or set \"model\" in "
            "config.json. Use the exact model id your provider serves "
            "(for NVIDIA, the model you use in Hermes).")
    if provider == "stub" and not model:
        model = "stub"

    base_url = (args.base_url or pconf.get("base_url")
                or os.environ.get(f"{provider.upper()}_BASE_URL")
                or pdef["base_url"])
    if provider not in ("stub",) and not base_url:
        sys.exit(
            f"No base URL for provider {provider!r}. Set it in config.json "
            f"under providers.{provider}.base_url, or via "
            f"{provider.upper()}_BASE_URL.")

    api_key = None
    if pdef["api_key_env"]:
        api_key = (args.api_key or os.environ.get(pdef["api_key_env"])
                   or pconf.get("api_key"))
    if provider not in ("stub",) and not api_key:
        sys.exit(
            f"No API key for provider {provider!r}. Export "
            f"{pdef['api_key_env']}=<your key> (never put the key in a file "
            f"you share).")

    rpm = pconf.get("rpm", pdef["rpm"])
    min_gap = (args.min_gap if args.min_gap is not None
               else config.get("min_gap_seconds"))
    if min_gap is None and rpm:
        # 60/rpm seconds between call starts, plus a 10% safety margin.
        min_gap = 60.0 / rpm * 1.1
    min_gap = float(min_gap or 0)

    return {
        "provider": provider,
        "model": model,
        "base_url": base_url,
        "api_key": api_key,
        "rpm": rpm,
        "min_gap": min_gap,
        "temperature": config.get("temperature", 0),
        "max_tokens": config.get("max_tokens", 4096),
        "extra_headers": {**pdef["extra_headers"],
                          **(pconf.get("extra_headers") or {})},
    }


def resolve_paths(args, config):
    """Resolve and validate the target repo, workdir, and results directory."""
    repo = Path(args.repo or config.get("repo") or DEFAULT_REPO)
    if not (repo / "pom.xml").exists():
        sys.exit(f"repo not found at {repo} (no pom.xml)")
    workdir = Path(args.workdir or config.get("workdir") or BASE / "worktrees")
    results_dir = Path(args.results_dir or config.get("results_dir")
                       or BASE / "results")
    return repo, workdir, results_dir


def select_tasks(all_tasks, spec):
    """Filter tasks by an ID list/range specification (or 'all')."""
    if not spec or spec == "all":
        return all_tasks
    wanted = []
    for part in spec.split(","):
        part = part.strip()
        m = re.fullmatch(r"(T\d+)-(T\d+)", part)
        if m:
            a, b = int(m.group(1)[1:]), int(m.group(2)[1:])
            wanted += [f"T{n:02d}" for n in range(a, b + 1)]
        elif re.fullmatch(r"T\d+", part):
            wanted.append(part)
        else:
            sys.exit(f"Bad --tasks spec {part!r}. Use T01, T01,T06 or T01-T05.")
    by_id = {t["id"]: t for t in all_tasks}
    missing = [w for w in wanted if w not in by_id]
    if missing:
        sys.exit(f"Unknown task id(s): {', '.join(missing)}")
    return [by_id[w] for w in wanted]
