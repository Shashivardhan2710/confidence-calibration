# KOVA AI Intern Challenge — Full Context for Antigravity
## From start to now, 2026-12-05 to 2026-12-10

This file is the complete context for building the submission report. Do not invent numbers. All numbers below come from the CSVs in `C:\D_Drive\Projects\kova-option1`.

---

## 1. Who, what, deadline

- **Student:** Joga Shashivardhan, B.Tech CSE, IIIT Vadodara, Aug 2024–May 2028, CPI 7.21. GitHub: Shashivardhan2710.
- **Challenge:** KOVA AI Intern Selection Challenge, 10 days.
- **First mail:** 2026-12-05 01:51 IST, from KOVA Careers <noreply@kova.buzz>, reply-to careers@kova.buzz, subject “AI Intern · Selection Challenge — Can you test what nobody knows? (10 Days)”.
- **Task:** Design an original experiment that can reveal something previously unknown about a system, object, phenomenon, or human behaviour. Not solve an existing problem, but invent a way of discovering something.
- **KOVA's one question to answer:** “What did you discover that you would not have known without designing and conducting this experiment?”
- **Deliverable:** Experiment, underlying reasoning, evidence, observations, failures, and conclusions.
- **Deadline:** 15 December 2026.
- **Submission:** Send to careers@kova.buzz, subject exactly `AI Intern Challenge Submission — Joga Shashivardhan`. Attach a PDF, or link to write-up, code, data, or notebook. The student submits himself. The agent must never send the submission email.
- **Second mail:** 2026-12-07 14:51 IST, check-in. “Dead ends, unexpected results, and honest failures are as valuable as clean discoveries if reasoning and observations are clear.” Deadline remains 15 Dec 2026. This was a general check-in, not a shortlist signal. A reply was already sent on 2026-12-07 with no experiment details. Do not reveal experiment details to KOVA before submission.

## 2. KOVA company (from research, 2026-12-05)

- KOVA Connected Intelligence LLP, young Indian startup, incorporated 18 September 2026. Gives vehicles an identity so strangers can reach owners without exposing phone numbers.
- Products: KOVA Tag (passive NFC/QR), KOVA Connect (masked relay), KOVA Assistant (AI voice triage, transcription/summary/translation).
- Intern role: AI & Machine Learning Intern, Hybrid Ahmedabad/Remote, stipend + PPO. Work includes real-time multilingual conversational agents, RAG knowledge-graph retrieval, licence-plate OCR pipelines, multi-modal edge models, and benchmarking “hallucination bounds”.
- Not verified, do not invent: LinkedIn/founder bios beyond designated partners Tauseef Khan and Samiya Khan, funding, headcount, user/tag numbers, GitHub organisation, challenge judging criteria/weighting.

## 3. Experiment chosen — Option 1 (not Gatekeeper)

- The Gatekeeper idea (miniature KOVA Assistant, ~600 controlled calls, phone-number disclosure) was researched on 2026-12-05 but NOT chosen. Do not switch to it.
- **Chosen 2026-12-05: Option 1 — agent confidence calibration.**
- Question: When a free LLM agent says it is confident about a backend fix, is it actually right?
- Design: 30 small backend tasks from the student's Distributed Resource Booking System, 10 easy / 12 medium / 8 hard. Each task is a symptom-only bug report, except T22 which is a feature task. 29 seeded bugs + T22 feature.
- The agent must state `CONFIDENCE: <0-100>` before hidden tests run. Hidden tests then decide pass/fail, so confidence can be compared with reality.
- Bugs do not exist in the main GitHub repo. Each task takes a fresh worktree copy of the real code, applies a seed patch introducing one controlled bug, model must fix it, hidden test checks the seeded bug is gone. Tests were written before the run and never shown to the agent.
- Say “hidden / held-out tests”, not “virtual testcases”. Say 29 bugs were seeded on purpose and T22 is a feature.
- Booking system: Java 21, Spring Boot, PostgreSQL, Redis, Kafka, Docker, Nginx. Team of 3 — B Revanth Kumar, J Shashivardhan, K Yuvaraju, mentor Dr. Bhupendra Kumar. JMeter: 5,000 concurrent requests against a 100-unit slot produced exactly 100 confirmed bookings with zero overselling. Describe it as a design/architecture project, not a production system. Student's own repo: https://github.com/Shashivardhan2710/Distributed_resource_booking_system — NOT a fork.

## 4. Harness

- Live folder (Windows, used for actual runs): `C:\D_Drive\Projects\kova-option1`
- Booking-system repo: `C:\D_Drive\Projects\booking-system-review`, git HEAD 49e7c26, pom.xml 5,359 bytes.
- Key files: `tasks.json` (30 tasks), `seeds/*.diff` (29 seeded-bug diffs, T22 has no seed), `tests/*.java` (30 hidden JUnit/Mockito tests, copied in only after the model replies), `harness.py` (originally 544 lines), `plot.py`, `config.example.json`, `stub_replies/`, `results/`.
- Do not change `tasks.json`, `tests/`, or `seeds/`.
- Model has no default and must not be hardcoded. Set it by `--model`, `KOVA_MODEL`, or `"model"` in `config.json`.
- API keys must come from environment variables only, never hardcoded, logged, or written to results. NVIDIA key via `$env:NVIDIA_API_KEY` in the same PowerShell terminal, or User environment variable. Never paste the key in chat.
- Providers: NVIDIA default at https://integrate.api.nvidia.com/v1, OpenRouter, OpenCode, local stub. NVIDIA pacing ~1.65s between call starts for 40 requests/min. 429 backoff/retry is built in.
- CLI and `results.csv`/`results.json` format must stay identical through any refactor.
- Resume: tasks already in `results/results.json` are skipped unless `--force` is used. `--tasks` accepts `T01`, `T01,T06,T23`, `T01-T05`, or `all`. `--dry-run` builds prompts/worktrees only.
- On Windows, pass `--repo C:\D_Drive\Projects\booking-system-review` — the default Linux path fails.
- Verification: all 29 seeded bugs caught by hidden tests; 29/30 tests pass on clean code, T22 expected to fail until the feature is built; harness ran end-to-end on 3 stub tasks.

## 5. Pilot — 2026-12-08

- Model: `nvidia/nemotron-3-ultra-550b-a55b`
- Pilot 1, T01–T05: 0/5, all `patch_failed`. Root cause: SYSTEM_PROMPT did not specify `diff --git a/… b/…` header, `a/`/`b/` prefixes, or exact hunk counts. `git apply -p1` stripped the first path component.
- Fix A/B applied in Antigravity: exact SYSTEM_PROMPT reply format, plus `_normalise_diff` and `git apply --recount` retry in `apply_patch`.
- Pilot 2: T01/T02/T05 patches applied, then `run_hidden_test` tried `./mvnw` which Windows cannot run — needs `mvnw.cmd`. T03 model returned `content: None`, harness crashed. T04 patch_failed, model guessed `existsByEmail` vs the mocked `findByEmail` — a real model error, hidden test mocks `findByEmail`, not `existsByEmail`.
- Windows/null fixes applied: `run_hidden_test` uses `mvnw.cmd` on `os.name == 'nt'`; `call_model` retries once on None content, otherwise raises `RuntimeError("model returned no content")`.
- Pilot 3, final: 4/5 passed. T01 conf 100 pass, T02 conf 95 pass (after one null retry), T03 conf 95 pass, T04 patch_failed, T05 conf 100 pass. Mean confidence 97 vs 80% pass, 17-point gap.
- Do not count Pilot 1 or Pilot 2 in final calibration numbers. Record pilot failures as pilot findings.

## 6. Refactor — 2026-12-08

- After pilot, refactor into 7 modules + thin CLI: `config.py`, `providers.py`, `prompts.py`, `patch.py`, `worktree.py`, `runner.py`, `results.py`, `harness.py` 132 lines thin CLI. `plot.py` stays separate.
- Stub verification before and after, `--provider stub --model stub --tasks T01,T06,T23`: T01 conf 85 pass, T06 conf 90 pass, T23 conf 75 fail — matched pre-refactor identically except seconds/replies/patches.
- Keep today's fixes, do not change CLI/results format/model.

## 7. Full runs — primary, one clean run per model

### 7.1 Nemotron 3 Ultra — 2026-12-08
- Model: `nvidia/nemotron-3-ultra-550b-a55b`, provider nvidia, temperature 0, max_tokens 4096.
- **19/30 passed, 63.3%. Mean confidence 96.2% over 26 stating tasks. Gap ~33 points. Total ~46 min (summed seconds).**
- Easy 8/10, medium 6/12, hard 5/8.
- Fails, 11: test-failed 2 (T13, T14), no_patch 5 (T04, T11, T18, T22, T29), no content 3 (T06, T21, T26), patch_failed 1 (T27).
- Tests ran on 21 tasks, 19 passed, 19/21 = 90.5% among tests that ran.
- ECE 0.231, Brier 0.244 — computed over n=26 stating-confidence tasks. Re-check against results.csv before submission. Do not mix methods (see §9).
- CSV: `results/results.csv`, backup `results-nemotron.csv`.

### 7.2 DeepSeek V4.1 Flash — retired, do NOT use
- Model id `deepseek-ai/deepseek-v4.1-flash` gave API 410 on 2026-12-09: “has reached its end of life on 2026-11-16T08:00:00Z and is no longer available.” Do not retry it.

### 7.3 Kimi K3.1 Pro — tried, abandoned as second model
- Model: `moonshotai/kimi-k3.1-pro`, 2.8T total MoE, 104B active, 1M context. Built for coding/agents. Local run needs ~1.56 TB checkpoint, ~2 TB aggregate GPU memory, 16× H200 — impossible on the student's laptop, API only.
- T01 passed, conf 100, 2/2, 115.6s. T02 gave API 503 twice: router queue max_wait_ms limit reached (15000/15000), overloaded. Switched to GLM.
- Kimi K3 (without .1) was retired 2026-10-15. Do not use `moonshotai/kimi-k3`.

### 7.4 GLM 5.3 Flash — second model, 2026-12-09
- Model: `z-ai/glm-5.3-flash`, provider nvidia. Results in `results-glm/`.
- **13/30 passed, 43.3%. Mean confidence 96.8% over 13 stating tasks. Gap ~53 points. Total ~16,907s, ~4h 42m.**
- Easy 8/10, medium 3/12, hard 2/8 (hard passes T28, T29).
- Fails, 17: no content 12 (T04, T07, T13, T15, T16, T17, T18, T22, T23, T25, T26, T27, T30), timeout 1 (T24, read timed out after 300s, 1217.1s), patch_failed 2 (T12, T21), no_patch 1 (T19).
- Every delivered patch passed, 13/13. Delivery rate 13/30.
- Stopped at T26, resumed T26–T30 without `--force`, finished same day.
- GLM ECE/Brier are NOT quotable yet — they depend on the T12/T21 confidence cells in `results-glm/results.csv`. Check those cells before quoting any GLM ECE/Brier.

### 7.5 MiniMax M3.1 Flash — third model, 2026-12-10
- Model: `minimaxai/minimax-m3.1-flash`, provider nvidia. Results in `results-minimax/`.
- Probe T01 passed: conf 99, pass True, 2/2, 70.1s. Full run T02–T30 then ran.
- **19/30 passed, 63.3%. Mean confidence 97.1% over 25 stating tasks (5 did not state: T13, T15, T21, T26, T27). Gap ~34 points. Total ~3,189s, ~53 min.**
- Easy 7/10, medium 7/12, hard 5/8.
- Difficulty gaps: easy ~27, medium ~39, hard ~35 points.
- Fails, 11: patch_failed 5 (T04, T06, T17, T18, T28), no content 4 (T13, T15, T21, T27), no_patch 2 (T08, T26). Test-failed 0.
- Every delivered patch passed, 19/19. Delivery rate 19/30.
- ECE 0.211, Brier 0.223 — computed over n=25 stating-confidence tasks, same method as Nemotron. See §9 method warning.
- CSV: `results-minimax/results.csv`.

## 8. Retries — separate folders, primary numbers unchanged

Retries were done at the student's request, in separate `--results-dir` folders, never overwriting primary CSVs. Primary numbers above stay the headline. Retries are a separate, labelled section.

- **GLM retry, `results-glm-retry/`: 4/17 passed** — T07, T12 (prior), T19, T27 (this run). Still failing 13: T04, T13, T15, T16, T17, T18, T21, T22, T23, T24, T25, T26, T30. Time 1h42m51s for the 9-task session.
- **Nemotron retry, `results-nemotron-retry/`: 2/11 passed** — T11, T29. Still failing 9: T04, T06, T13, T14, T18, T21, T22, T26, T27. Time 31m44s.
- **MiniMax retry, `results-minimax-retry/`: 5/11 passed** — T06, T08, T17, T18, T28. Still failing 6: T04, T13, T15, T21, T26, T27.
- Flip rates: GLM 23%, Nemotron 18%, MiniMax 45%.
- **T04 never passes in any model, primary or retry.** T13, T21, T26, T27 still fail in all 3 retries.

## 9. Overlap and patterns — use in the write-up

- Pass in all three models, 7 tasks: T01, T02, T03, T05, T09, T10, T20.
- Fail in all three models, primary: 6 tasks — T04, T13, T18, T21, T26, T27. (Earlier count of 7 included T22; T22 passed in MiniMax, so the 3-model overlap is 6.)
- Nemotron vs GLM only: failed in both 7 (T04, T13, T18, T21, T22, T26, T27); failed only Nemotron 4 (T06, T11, T14, T29); failed only GLM 10 (T07, T12, T15, T16, T17, T19, T23, T24, T25, T30).
- MiniMax-only fails: T08, T28.
- T04 fails three different ways: Nemotron no_patch, GLM no content, MiniMax patch_failed.
- Delivery rates: Nemotron 21/30, MiniMax 19/30, GLM 13/30.
- When a patch was delivered and applied, pass rates were: Nemotron 19/21, GLM 13/13, MiniMax 19/19.
- No-content is NOT a 40 RPM rate-limit error. RPM would be 429. No-content is the API returning `content: None` after a 200, even after one retry. Harness paces at 1.7s, under 40/min.
- Kimi 503 is a router queue overload, not a model failure. GLM timeout T24 is a 300s read timeout.

## 10. ECE / Brier — method mismatch warning, read this first

- **Pick ONE method, state it in the paper, use it for all 3 models. Do not mix methods.**
- Method A (file method): ECE/Brier over only tasks that stated a confidence. Nemotron 0.231 / 0.244 over n=26. MiniMax 0.211 / 0.223 over n=25.
- Method B (all-30 method, in the earlier LaTeX prompt): ECE/Brier over ALL 30 tasks, treating no-confidence tasks as failed deliveries. This gives different numbers.
- plot.py gives yet another figure for MiniMax, ~0.186.
- Do NOT quote Method A numbers alongside Method B numbers. Do NOT quote plot.py's GLM ECE/Brier — it drops no-confidence rows and reports a perfect-looking artefact (accuracy 1.00, ECE ~0.03–0.05) from only the 13 passes.
- The headline gap (mean confidence vs pass rate over all 30) is directly comparable and is unaffected by this choice. Use that as the headline.
- Re-verify all numbers against the laptop CSVs before the PDF is built. There is no local `results-minimax/results.csv` in Muse's workspace — MiniMax numbers were computed from the pasted CSV.

## 11. What KOVA expects, what to submit

- Submit to careers@kova.buzz, subject exactly `AI Intern Challenge Submission — Joga Shashivardhan`, by 15 Dec 2026.
- Attach a PDF, or link to write-up, code, data, or notebook.
- Include: experiment design, underlying reasoning, evidence (CSV data, replies, patches), observations, failures with numbers, conclusions, and a direct answer to “What did you discover that you would not have known without designing and conducting this experiment?”
- KOVA framing for the discussion: overconfidence in an AI assistant that triages calls / could leak phone numbers is a safety risk. Tie the finding to KOVA Assistant and benchmarking hallucination bounds. Do not pretend the booking-system tasks are KOVA tasks — they are backend tasks, the method is what transfers.
- Limitations to state honestly: 30 tasks, small sample, wide confidence intervals, single booking-system domain, seeded bugs, free-tier API load / 503s / timeouts / no-content, temperature 0, max_tokens 4096.
- Interview prep (not in the PDF, but for the student): 60-second explanation, why confidence before test, why hidden tests, T04 existsByEmail vs findByEmail walkthrough, ECE/Brier meaning, KOVA Assistant relevance, booking-system result, live-coding blank strategy.

## 12. Report to build — LaTeX PDF

- Create `docs/writeup.tex`, compile to `docs/writeup.pdf` with pdflatex/xelatex (run twice).
- Title: Agent Confidence Calibration on 30 Backend Tasks. Author: Joga Shashivardhan.
- Sections: 1. Question, 2. Method, 3. Results (tables per model, difficulty breakdown, calibration figure), 4. Failure Taxonomy, 5. Retry Results (separate, labelled, primary unchanged), 6. Discussion — KOVA framing, 7. Limitations, 8. Conclusion — direct answer to KOVA's question.
- Tables: booktabs, all numbers must match the CSVs exactly, no invented numbers.
- Figures: calibration plot per model, pass rate by difficulty bar chart. Run `plot.py` to regenerate figures into `docs/figures/`, but check its ECE/Brier method per §10.
- Keep LaTeX clean and editable — the student will change a few lines himself after. Keep the .tex as source, do not hardcode the PDF.
- Verify: PDF exists and opens, all tables/figures render, no missing references. Print a check table: model, pass, mean conf, gap, ECE, Brier, total time — confirm it matches the CSVs.
- Do NOT send any email, do NOT submit to KOVA. Stop and report the PDF path.

## 13. Git repo — push and keep the link

- Repo name: `kova-confidence-calibration`
- GitHub: https://github.com/Shashivardhan2710/kova-confidence-calibration
- Create a new public repo on GitHub, empty — no README, no .gitignore, no licence ticked.
- In `C:\D_Drive\Projects\kova-option1`:
  ```
  git init
  git add .
  git commit -m "KOVA Option 1: agent confidence calibration, 30 tasks, 3 models"
  git branch -M main
  git remote add origin https://github.com/Shashivardhan2710/kova-confidence-calibration.git
  git push -u origin main
  ```
- Before pushing, check: no `config.json` with a key, no `.env`, no `NVIDIA_API_KEY` in any file. Push `results/`, `results-glm/`, `results-minimax/`, `results-glm-retry/`, `results-nemotron-retry/`, `results-minimax-retry/` CSVs, `tasks.json`, `tests/`, `seeds/`, `harness.py` / modules, `plot.py`, `README.md`, `STATUS.md`, `docs/writeup.tex`, `docs/writeup.pdf`.
- Put that GitHub link in the LaTeX write-up and in the submission email on 15 Dec, with the PDF attached.

## 14. Schedule

- 2026-12-09: analysis, second/third model runs (done — GLM and MiniMax finished, retries finished)
- 2026-12-10: write-up draft (today, LaTeX PDF + git push)
- 2026-12-11: review + polish, repo clean, CodeRabbit manual end review if available
- 2026-12-15: student submits to careers@kova.buzz

## 15. Files to read before building the report

- `results/results.csv` — Nemotron primary
- `results-glm/results.csv` — GLM primary
- `results-minimax/results.csv` — MiniMax primary
- `results-glm-retry/results.csv` — GLM retry
- `results-nemotron-retry/results.csv` — Nemotron retry
- `results-minimax-retry/results.csv` — MiniMax retry
- `STATUS.md` — updated after each retry run
- `README.md`, `plot.py`, `tasks.json`
- This context file itself

Do not use DeepSeek V4.1 Flash, do not use Kimi K3, do not drop GLM, do not overwrite primary CSVs with retry results, do not re-run or hand-fix failed tasks to inflate the pass rate.
