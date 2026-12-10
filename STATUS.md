# Agent Confidence Calibration — Retry Runs Status

## 1. GLM (`z-ai/glm-5.3-flash`) -> `results-glm-retry/`
- **Tasks run (this session):** `T19,T21,T22,T23,T24,T25,T26,T27,T30` (9 tasks; `T04,T07,T12,T13,T15,T16,T17,T18` were already in `results-glm-retry/results.csv`)
- **Pass / Fail count:**
  - This session (9 tasks): 2 passed (`T19`, `T27`), 7 failed/errored (`T21` `patch_failed`, `T22`–`T26` `error`, `T30` `no_patch`)
  - Combined `results-glm-retry/` (17 tasks): 4 passed (`T07`, `T12`, `T19`, `T27`), 13 failed/errored (`T04,T13,T15,T16,T17,T18,T21,T22,T23,T24,T25,T26,T30`)
- **Time:** `1h42m51s` (this session's 9 tasks; ~102.8 min)
- **Next step:** Run Nemotron retry (`T04,T06,T11,T13,T14,T18,T21,T22,T26,T27,T29`) into `results-nemotron-retry/`

## 2. Nemotron (`nvidia/nemotron-3-ultra-550b-a55b`) -> `results-nemotron-retry/`
- **Tasks run:** `T04,T06,T11,T13,T14,T18,T21,T22,T26,T27,T29` (11 tasks)
- **Pass / Fail count:** 2 passed (`T11`, `T29`), 9 failed/errored (`T04,T13` `patch_failed`; `T06,T21,T22` `error`; `T14,T18,T26,T27` `no_patch`)
- **Time:** `31m44s`
- **Next step:** Run MiniMax retry (`T04,T06,T08,T13,T15,T17,T18,T21,T26,T27,T28`) into `results-minimax-retry/`

## 3. MiniMax (`minimaxai/minimax-m3.1-flash`) -> `results-minimax-retry/`
- **Tasks run:** `T04,T06,T08,T13,T15,T17,T18,T21,T26,T27,T28` (11 tasks)
- **Pass / Fail count:** 5 passed (`T06`, `T08`, `T17`, `T18`, `T28`), 6 failed/errored (`T04` `pass=False`; `T13,T15,T21,T26,T27` `error`)
- **Time:** `32m0s`
- **Next step:** All 3 retry runs complete; review combined results and CSVs before any write-up or submission.
