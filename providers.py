"""Model provider clients, pacing, retries, and stub replies."""
import time

import requests

from config import BASE
from prompts import SYSTEM_PROMPT


def pace_call(min_gap, last_call_start):
    """Sleep if needed to preserve min_gap between call starts; return start time."""
    wait = min_gap - (time.time() - last_call_start)
    if wait > 0:
        print(f"  pacing: waiting {wait:.1f}s", flush=True)
        time.sleep(wait)
    return time.time()


def call_model(settings, prompt, task_id):
    """Return the model's raw reply text, retrying transient 429/empty replies."""
    if settings["provider"] == "stub":
        reply_file = BASE / "stub_replies" / f"{task_id}.txt"
        if not reply_file.exists():
            raise RuntimeError(f"no stub reply for {task_id} "
                               f"(expected {reply_file})")
        return reply_file.read_text()

    url = settings["base_url"].rstrip("/") + "/chat/completions"
    headers = {"Authorization": f"Bearer {settings['api_key']}",
               "Content-Type": "application/json"}
    headers.update(settings["extra_headers"])
    body = {
        "model": settings["model"],
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        "temperature": settings["temperature"],
        "max_tokens": settings["max_tokens"],
    }
    last_error = None
    retried_empty = False
    for attempt in range(4):
        try:
            resp = requests.post(url, headers=headers, json=body, timeout=300)
        except requests.RequestException as exc:
            last_error = f"request error: {exc}"
            time.sleep(10)
            continue
        if resp.status_code == 429:
            wait = 60 * (attempt + 1)
            print(f"  rate limited (429); waiting {wait}s and retrying",
                  flush=True)
            time.sleep(wait)
            continue
        if resp.status_code != 200:
            raise RuntimeError(
                f"API error {resp.status_code}: {resp.text[:500]}")
        data = resp.json()
        try:
            content = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError):
            raise RuntimeError(f"unexpected API response: {resp.text[:500]}")
        if content is None:
            if not retried_empty and attempt < 3:
                retried_empty = True
                print("  model returned no content; retrying once", flush=True)
                time.sleep(max(settings["min_gap"], 2.0))
                continue
            raise RuntimeError("model returned no content")
        return content
    raise RuntimeError(f"model call failed after retries: {last_error}")
