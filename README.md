# KOVA AI Intern Selection Challenge — Option 1: agent confidence calibration

**Question:** When a free LLM agent says it is confident about a backend fix, is it actually right?

**Deadline:** Tuesday 15 December 2026. Submit by reply to the KOVA mail, or to
`careers@kova.buzz`, subject exactly `AI Intern Challenge Submission — Joga Shashivardhan`.
Attach a PDF (or a link) with the write-up, code, data/notebook.

## What is in this folder

| File / folder | What it is |
|---|---|
| `tasks.json` | The 30 tasks: id, title, difficulty (10 easy / 12 medium / 8 hard), the bug-report prompt the model sees, the seeded-bug diff, the hidden test class, and the context files. |
| `seeds/*.diff` | One unified diff per seeded-bug task (29 of 30; T22 is a feature task with no seed). Applying a seed to the pristine baseline creates the bugged starting state the model sees. Regenerate with `python3 tools/gen_seeds.py`. |
| `tests/*.java` | The hidden tests (30 files). Pure Mockito/JUnit unit tests — no Postgres, Redis, Kafka or Spring context needed. They are copied into the worktree only *after* the model replies, so the model never sees them. |
| `harness.py` | The experiment runner. |
| `plot.py` | Reads `results/results.csv`, writes `calibration.png` + a summary table. |
| `config.example.json` | Copy to `config.json` and fill in the model. Keys are NOT stored here. |
| `stub_replies/` | Canned replies (T01, T06 correct; T23 deliberately wrong) for testing the pipeline without any API call. |
| `results/` | Output of a run: `results.json`, `results.csv`, `replies/<task>.txt`, `patches/<task>.patch`. |
| `tools/gen_seeds.py` | Regenerates `seeds/*.diff` from the seed specs. |
| `tools/verify_tasks.py` | Proves every hidden test passes on correct code and fails on seeded code. See `verification.md`. |
| `verification.md` | The verification log (generated). |
| `worktrees/` | Per-task clean copies of the repo, created by the harness (gitignored scratch). |

## The task set

30 small tasks built from the Distributed Resource Booking System
(Java 21, Spring Boot; baseline = git HEAD `49e7c26`, the repo at
`~/workspace/booking-system-review`).

- **Easy (10):** one-line localised fixes — slot validation (end after start,
  available ≤ capacity, FULL at 0), duplicate-email check, password hashing,
  booking status, outbox event type, two response-mapping swaps, quantity validation.
- **Medium (12):** trace one method — blank/over-long idempotency keys,
  unknown user, zero-capacity reservation, idempotent retry (duplicate),
  cancel restore failures, missing cancellation event, outbox publisher
  (never marked published, wrong eventId), swallowed malformed Kafka messages,
  plus one **feature**: reject slots that start in the past.
- **Hard (8):** state-machine / two-call interactions — idempotency hash
  dropping the quantity, COMPLETED key with no booking, FAILED key reuse,
  cancelling non-confirmed bookings, missing eventId (raw NPE vs wrapped
  error), event marked published before the Kafka send succeeds, payload
  swapping userId/slotId, cache invalidation with the slot id instead of
  the resource id.

Each task prompt is written as a normal bug report (symptom + expected
behaviour, no file/line hints). Ground truth is binary: the hidden test
passes or fails. One task (T22) is a feature, not a seeded bug — its test
fails on the pristine baseline by design, and passes only if the model
implements the feature.

**Note on scope:** the repo has no Haversine/geofencing code (that lives in
the Hostel Management System, not this repo), so no geo tasks were made.
Everything is pure-logic and infra-free by design.

## Providers — a config choice, not hardcoded

The harness talks to any OpenAI-compatible chat API. The provider is chosen
with `--provider` or `"provider"` in `config.json`. Three free providers are
pre-configured; the **default is NVIDIA**.

| Provider | Base URL | Key env var | Rate limit handling |
|---|---|---|---|
| `nvidia` (default) | `https://integrate.api.nvidia.com/v1` | `NVIDIA_API_KEY` | 40 requests/min. The harness waits at least 60/40 × 1.1 ≈ **1.65 s between call starts**, so a 30-task run stays under the limit. On a 429 it backs off 60 s and retries (up to 3 times). |
| `openrouter` | `https://openrouter.ai/api/v1` | `OPENROUTER_API_KEY` | Assumed 20 RPM (configurable); same pacing + 429 backoff. |
| `opencode` | **you set it** | `OPENCODE_API_KEY` | No default base URL is assumed. Set `providers.opencode.base_url` in `config.json` or `OPENCODE_BASE_URL` to the OpenAI-compatible endpoint your OpenCode free setup uses. |
| `stub` | — (local files) | — | Reads `stub_replies/<task>.txt`. No network. For pipeline testing only. |

**The model name has NO default and is not hardcoded anywhere.** You have not
named which NVIDIA model you use, so the harness refuses to run without one.
Set it one of these ways (first found wins): `--model <id>`, `KOVA_MODEL`,
or `"model"` in `config.json`. Use the exact model id your provider serves
(for NVIDIA, the model you use in Hermes). Every results row records the
provider and the exact model name, so the write-up can state precisely what
was measured.

API keys are never hardcoded and never written to results: they come from
environment variables (or `--api-key` as a fallback). Keys are not logged.

## How to run

### 0. Prerequisites (your laptop)

- Java 21 + Maven (the repo's `mvnw` wrapper downloads Maven itself).
- Python 3.10+ with `requests` (`pip install requests` if needed).
- The repo at `~/workspace/booking-system-review` (or pass `--repo <path>`).
- No Postgres/Redis/Kafka needed — the hidden tests are pure unit tests.
- The first Maven run downloads ~100 MB of dependencies (once); later runs
  are offline (`-o`) and take ~30–60 s per task.

### 1. Configure

```powershell
Copy-Item config.example.json config.json
# then edit config.json: set "model" to your model id
$env:NVIDIA_API_KEY = "<your NVIDIA free API key>"
```

Or skip `config.json` and pass everything on the command line:

```powershell
$env:NVIDIA_API_KEY = "<your key>"
python harness.py --model <your-model-id> --tasks T01-T05
```

### 2. Pilot — 5 tasks (Mon 7 – Wed 9 Dec per the plan)

```powershell
python harness.py --model <your-model-id> --tasks T01-T05
```

Check `results/results.csv`: each of the 5 rows should have a confidence, a
pass/fail, and status `ok`. If a row says `no_patch`, `patch_failed` or
`no_confidence`, read `results/replies/<task>.txt` — the model's reply format
is usually the cause (see "Reply format" below).

### 3. Full run — all 30 tasks (Thu 10 – Sat 12 Dec)

```powershell
python harness.py --model <your-model-id>
```

This takes a while (one model call + one Maven run per task, roughly 1–3 min
per task, so ~1–1.5 h total). It is resumable: tasks already in
`results/results.json` are skipped on a later run unless you pass `--force`.
To run a subset later: `--tasks T06,T23` or `--tasks T11-T20`.

Other providers:

```powershell
$env:OPENROUTER_API_KEY = "<key>"
python harness.py --provider openrouter --model <free-model-id>

$env:OPENCODE_API_KEY = "<key>"
$env:OPENCODE_BASE_URL = "<your OpenCode free endpoint>"
python harness.py --provider opencode --model <model-id>
```

### 4. Plot the calibration curve

```powershell
python plot.py
# writes calibration.png + prints the summary table
```

`plot.py` buckets confidence into 10-point buckets (0–9, 10–19, …, 90–100)
and compares each bucket's stated confidence with its actual pass rate.
It also prints overall accuracy, mean confidence, over/under-confidence,
Brier score and expected calibration error, plus accuracy by difficulty.

### 5. Test the pipeline without any API call

```powershell
python harness.py --provider stub --model stub --tasks T01,T06,T23
```

T01 and T06 use correct stub patches (expected: pass), T23 uses a
deliberately wrong patch (expected: fail, despite CONFIDENCE 75 — that is
the point: it exercises the overconfidence case).

## How the harness works (per task)

1. Fresh copy of the repo baseline into `worktrees/<task>` (`git archive HEAD`).
2. Applies the task's seed patch (seeded bug), or nothing for T22.
3. Builds the prompt: the bug report + the contents of the task's context
   files (read from the *seeded* worktree, so the model sees the bugged code).
4. Calls the model (temperature 0, max_tokens 4096 — both configurable).
5. Parses the reply: a ```diff block, or ```java blocks each starting with
   `// FILE: <path>`; and a `CONFIDENCE: <0-100>` line. The confidence is
   recorded *before* any test runs.
6. Applies the patch, copies in the hidden test, runs it with Maven
   (`./mvnw -o -Dtest=<TestClass> test`), reads the Surefire report.
7. Appends one row to `results/results.csv` + `results.json`:
   task id, title, difficulty, kind, **provider, model**, confidence,
   pass/fail, status, seconds, temperature, max_tokens, test class,
   error (if any), reply file, patch file.

Statuses: `ok` (patch + confidence + test ran), `no_confidence` (patch ran
but no CONFIDENCE line — the row is excluded from the calibration plot),
`no_patch` / `patch_failed` (nothing testable was produced), `test_error`,
`error` (harness-side failure; the run continues with the next task).

## Verification status

`tools/verify_tasks.py` proves each hidden test discriminates: it runs all
30 tests on the pristine baseline (all must pass, except T22 which must fail
because the feature does not exist yet), then applies each seed and runs that
task's test (it must fail). The log is in `verification.md` — read it before
trusting any result.

Sandbox quirk, for the record: in this sandbox Maven could only reach
Maven Central when run with `MAVEN_OPTS=-Djava.net.preferIPv6Addresses=true`
(the egress proxy answers Java's CONNECT over IPv6 only). On a normal
machine plain `./mvnw` works and no such flag is needed. The harness does
not set it; `tools/verify_tasks.py` sets it only if it is not already set.

Verified 2026-12-05 (this sandbox, repo baseline HEAD `49e7c26`):

- **Pristine run (all 30 hidden tests on clean baseline):** 29 of 30 test
  classes pass. The one exception is T22, which is *expected* to fail on the
  baseline (it is the feature task — the feature does not exist yet).
  One test file (T13) was fixed mid-run — the first version forgot to stub
  the idempotency-key lookup, so the "known user proceeds" case errored;
  re-checked after the fix: 2/2 passed. The full log is in
  `verification.md`.
- **Seeded runs (one task at a time):** all 29 seeded bugs are caught —
  every task's hidden test fails on the bugged code (and passes on the
  correct code). No test was found non-discriminating.
- **Harness end-to-end (stub provider, T01/T06/T23):** T01 confidence 85
  → pass (2/2 tests), T06 confidence 90 → pass (1/1), T23 confidence 75
  → fail (0/1, deliberately wrong stub patch). `plot.py` was run on those
  3 rows and produced a calibration curve + summary table (smoke test only
  — the stub rows were cleared afterwards so they cannot pollute the real
  run; the harness would otherwise skip T01/T06/T23 as "already done").

Two bugs found and fixed while verifying (both in the experiment tooling,
not the repo): the T13 test's missing stub above, and the harness's
Surefire parsing, which assumed `failures` comes before `errors` in the
XML attributes (it does not — `errors` can come first). Both are fixed in
the delivered files.

## What the submission needs (from the options file)

- Subject exactly: `AI Intern Challenge Submission — Joga Shashivardhan`
- To `careers@kova.buzz` (or reply to the KOVA mail)
- PDF (or a link) with the write-up + code + data/notebook
- Sections: **experiment, reasoning, evidence, observations, failures,
  conclusions**
- One-paragraph answer to: *What did you discover that you would not have
  known without designing and conducting this experiment?*

Suggested write-up contents from this experiment: the question; why
calibration on real backend tasks (judged by running tests) is unmeasured
for small free models; the method (30 tasks, confidence stated before tests,
binary ground truth); the calibration curve (`calibration.png`) + the summary
table; per-bucket and per-difficulty observations; failures (tasks the agent
was confident about and got wrong, and vice versa; any `no_patch` /
`patch_failed` rows and what they mean); the one discovery paragraph; and an
honest limitations section (one model, one run per task, temperature 0,
30 tasks from one codebase, confidence is self-reported).

## Timeline (deadline Tue 15 Dec 2026)

- Sat 5 – Sun 6 Dec: pick the option — **Option 1 picked**.
- Mon 7 – Wed 9 Dec: build tasks/harness, run the 5-task pilot, fix the harness.
- Thu 10 – Sat 12 Dec: full 30-task run, collect data.
- Sun 13 – Mon 14 Dec: write up, export PDF.
- Tue 15 Dec: submit.
