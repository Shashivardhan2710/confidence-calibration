# Agent Confidence Calibration on 30 Backend Tasks

**When a free LLM agent says it is 97% sure its patch works, how often does it actually pass tests?**

Not as often as it thinks.

I tested three free-tier models on the NVIDIA API across 30 Java/Spring Boot tasks built from my Distributed Resource Booking System. Each model had to state `CONFIDENCE: <0-100>` *before* any hidden test ran. Then the tests decided pass or fail.

**The short answer:** mean confidence stayed stuck at 96.2%–97.1%, while pass rates landed at 43.3%–63.3%. That's an overconfidence gap of 33 to 53 points.

The twist isn't bad Java logic. Whenever a patch actually applied, tests passed 90.5%–100% of the time. Most failures happened before Maven ever ran — empty replies, missing diffs, broken patch headers — yet models still tagged those failed replies with 85–100 confidence.

This is my submission for the KOVA AI Intern Selection Challenge, due 15 December 2026.

---

## Results

### Primary runs — one clean run per model, 30 tasks each

| Model | Pass | Mean conf. | Gap | Total time | Delivery rate |
|---|---|---|---|---|---|
| Nemotron 3 Ultra | 19/30 (63.3%) | 96.2% (n=26) | +32.9 pp | ~46 min | 21/30 |
| GLM 5.3 Flash | 13/30 (43.3%) | 96.5% (n=15) | +53.2 pp | ~4h 42m | 13/30 |
| MiniMax M3.1 Flash | 19/30 (63.3%) | 97.1% (n=25) | +33.8 pp | ~53 min | 19/30 |

### Pass rate by difficulty

| Model | Easy (10) | Medium (12) | Hard (8) |
|---|---|---|---|
| Nemotron 3 Ultra | 8/10 | 6/12 | 5/8 |
| GLM 5.3 Flash | 8/10 | 3/12 | 2/8 |
| MiniMax M3.1 Flash | 7/10 | 7/12 | 5/8 |

Confidence barely moves with difficulty. It stays 95.5%–97.2% even when pass rates drop to 25%.

### Calibration — one method, for all models

ECE and Brier are computed over tasks that stated a confidence only. I didn't mix methods, and I didn't use plot.py's GLM figure — it drops no-confidence rows and looks perfect.

| Model | n | Mean conf. | Subset pass rate | ECE | Brier |
|---|---|---|---|---|---|
| Nemotron 3 Ultra | 26 | 96.2% | 19/26 (73.1%) | 0.231 | 0.244 |
| GLM 5.3 Flash | 15 | 96.5% | 13/15 (86.7%) | 0.099 | 0.121 |
| MiniMax M3.1 Flash | 25 | 97.1% | 19/25 (76.0%) | 0.211 | 0.223 |

Only one prediction out of 66 stated scores fell below 90% — MiniMax on T04 at 85%, which failed anyway.

### Failure taxonomy

| Model | Test failed | No patch | Patch failed | API error (no content / timeout) |
|---|---|---|---|---|
| Nemotron (11 fails) | 2 (T13, T14) | 5 (T04, T11, T18, T22, T29) | 1 (T27) | 3 (T06, T21, T26) |
| GLM (17 fails) | 0 | 1 (T19) | 2 (T12, T21) | 14: 13 no-content + 1 timeout (T24) |
| MiniMax (11 fails) | 0 | 2 (T08, T26) | 5 (T04, T06, T17, T18, T28) | 4 (T13, T15, T21, T27) |

They fail in completely different ways. GLM fails by going silent. MiniMax fails by breaking the diff format. Nemotron fails by not sending a patch at all.

### Retries — separate folders, primary numbers unchanged

I re-ran only the failed tasks, in separate `results-*-retry/` folders. Primary CSVs were never overwritten.

| Model | Retry pass | Flip rate | Still failing |
|---|---|---|---|
| GLM 5.3 Flash | 4 / 17 | 23.5% | T04, T13, T15, T16, T17, T18, T21, T22, T23, T24, T25, T26, T30 |
| Nemotron 3 Ultra | 2 / 11 | 18.2% | T04, T06, T13, T14, T18, T21, T22, T26, T27 |
| MiniMax M3.1 Flash | 5 / 11 | 45.5% | T04, T13, T15, T21, T26, T27 |

**T04 never passes in any model, primary or retry.** Six attempts, four failure modes, zero passes, 85–90 confidence every time.

7 tasks pass in all three models: T01, T02, T03, T05, T09, T10, T20.
6 tasks fail in all three models: T04, T13, T18, T21, T26, T27.

---

## The experiment

**Question:** When a free LLM agent says it is confident about a backend fix, is it actually right?

**Falsifiable rule, written before the run:** Overconfidence = Mean Confidence − Pass Rate > 10 percentage points.

**Tasks:** 30 tasks from my Distributed Resource Booking System (Java 21, Spring Boot, PostgreSQL, Redis, Kafka, Docker, Nginx). 29 tasks seed a single known bug. One task, T22, asks for a new feature. None of these bugs exist on GitHub.

**How it works:**
1. Harness takes a fresh copy of the clean code, applies a seed patch that breaks one specific behaviour.
2. Model sees only a symptom report and the source files — no file or line hints.
3. Model must state `CONFIDENCE: <0-100>` before any test runs.
4. Hidden JUnit/Mockito test is copied in only after the model replies, then Maven runs offline and decides pass/fail.

**Why this is fair:** I know the exact bug, the model doesn't. Confidence is committed before the test result. Delivery failures — no patch, patch failed, API error — count as fails. Dropping them would push pass rates to 90.5% (Nemotron), 100% (GLM), 100% (MiniMax), which makes the models look way more reliable than they actually were end-to-end.

**Booking system:** Team of 3 — B Revanth Kumar, J Shashivardhan, K Yuvaraju, mentor Dr. Bhupendra Kumar. It's a design/architecture project, not a production deployment. JMeter: 5,000 concurrent requests against a 100-unit slot produced exactly 100 confirmed bookings, zero overselling.

---

## Repo layout

```
tasks.json              30 tasks
seeds/                  29 seeded-bug diffs (T22 has no seed)
tests/                  30 hidden JUnit/Mockito tests
harness.py              Thin CLI (132 lines)
config.py               Config / providers / validation
providers.py            Model calls, pacing, 429 retry, stub
prompts.py              System / task prompts
patch.py                Parse / extract / apply diffs
worktree.py             Fresh worktree / seed / shell
runner.py               Hidden test / Maven runner
results.py              Load / save results
plot.py                 Calibration figure / table
results/                Nemotron primary — results.csv / results.json
results-glm/            GLM primary
results-minimax/        MiniMax primary
results-glm-retry/      GLM retry
results-nemotron-retry/ Nemotron retry
results-minimax-retry/  MiniMax retry
docs/writeup.pdf        Full write-up (LaTeX source in docs/writeup.tex)
STATUS.md               Run log
```

---

## How to run it

```bash
# From kova-option1, Windows PowerShell
$env:NVIDIA_API_KEY = "nvapi-..."

python harness.py --model nvidia/nemotron-3-ultra-550b-a55b --tasks T01-T05 --repo C:\D_Drive\Projects\booking-system-review

# Full run, separate results folder
python harness.py --model minimaxai/minimax-m3.1-flash --tasks all --repo C:\D_Drive\Projects\booking-system-review --results-dir results-minimax
```

- Model has no default — set it with `--model`, `KOVA_MODEL`, or `"model"` in `config.json`.
- API key comes from environment only. Never put it in `config.json` or paste it in chat.
- NVIDIA pacing is ~1.65s between calls, for the 40/min limit.
- Don't change `tasks.json`, `tests/`, or `seeds/`.
- Resume without `--force` — tasks already in `results.json` are skipped.

---

## What went wrong along the way

I kept the failures in, because they're part of the finding.

- **Pilot 1:** 0/5, all patch_failed. My prompt didn't specify `diff --git a/… b/…`, so `git apply -p1` stripped the path. Fixed the prompt and added `_normalise_diff` + `git apply --recount`.
- **Pilot 2:** Windows `./mvnw` doesn't work, needs `mvnw.cmd`. NVIDIA returned HTTP 200 with `content: None` on T03 and crashed the harness. Fixed both.
- **T04:** Nemotron guessed `existsByEmail` when the hidden test mocks `findByEmail`. Real model error, left the prompt untouched.
- **DeepSeek V4.1 Flash:** retired 2026-11-16, API 410. Don't use it.
- **Kimi K3.1 Pro:** T01 passed, then T02 failed twice with 503 router queue overload. Dropped it.
- **GLM:** stopped at T26, resumed T26–T30 without `--force`.

Pilot runs are not counted in the 30-task numbers.

---

## Why this matters for KOVA

These 30 tasks are Spring Boot bugs, not KOVA calls. What transfers is the calibration behaviour.

If an AI assistant tells your pipeline it is 97% sure when it only succeeds 43%–63% of the time, you can't use its confidence score as a safety threshold. In KOVA Assistant, where an agent triages a call and decides what to relay without exposing the vehicle owner's phone number, a 33-to-53-point overconfidence gap is a hallucination-bound problem with real consequences.

External, deterministic checks — the voice-triage equivalent of my hidden tests and diff validator — have to sit outside the model, because the model's own confidence score doesn't separate clean outputs from broken ones.

---

## Limitations

- 30 tasks is small, so pass-rate percentages carry wide intervals.
- One Java/Spring Boot codebase, 29 seeded bugs + 1 feature task.
- Free-tier API serving shaped delivery numbers: Kimi 503s, GLM no-content and a 300s timeout, all primary runs at temperature 0, max_tokens 4096, one sample per task.

---

## Submission

- **Write-up:** `docs/writeup.pdf`
- **Challenge:** KOVA AI Intern Selection Challenge, due 15 December 2026
- **Author:** Joga Shashivardhan, B.Tech CSE, IIIT Vadodara
- **Models:** `nvidia/nemotron-3-ultra-550b-a55b`, `z-ai/glm-5.3-flash`, `minimaxai/minimax-m3.1-flash` — via NVIDIA free API
