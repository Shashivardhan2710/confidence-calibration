---
name: workspace-organizer
description: >-
  Enforce directory boundaries, immutable benchmark assets, append-only results,
  write-up placement, and per-stage STATUS.md checkpoints in the KOVA project
  (C:\D_Drive\Projects\kova-option1). Use before creating, moving, or editing
  any file or running any stage in the KOVA workspace.
---

# KOVA Workspace Organizer

Follow these strict workspace boundaries for every task and stage in `C:\D_Drive\Projects\kova-option1` so benchmark ground truth stays intact and progress remains resumable.

## Directory & File Rules

| Path | Policy | Enforcement |
| :--- | :--- | :--- |
| `kova/` | **Code edits only** | Place all KOVA implementation/code changes inside `kova/`. Do not scatter new source modules into root or protected benchmark folders. |
| `tasks.json` | **Immutable — NEVER move or edit** | Read-only benchmark task specification. Never modify, reformat, rename, or move it. |
| `tests/` | **Immutable — NEVER move or edit** | Read-only hidden evaluation tests (`tests/*.java`). Never alter, rename, move, or leak test logic into prompts or patches. |
| `seeds/` | **Immutable — NEVER move or edit** | Read-only seeded bug diffs (`seeds/*.diff`). Never modify, delete, rename, or relocate seed files. |
| `results/` | **Append-only** | Never overwrite, truncate, or delete existing outputs in `results/` (`results.csv`, `results.json`, `replies/`, `patches/`). Always append new runs or write to uniquely named/timestamped run outputs. |
| `docs/` | **Write-up & documentation** | Place all write-ups, experiment notes, analysis summaries, and report drafts in `docs/`. |
| `STATUS.md` | **Checkpoint after every stage** | Update `STATUS.md` at the project root immediately after completing every stage. |

## Pre-Edit Verification Checklist

Before writing, editing, or moving any file:

1. Confirm the target path is **not** `tasks.json`, inside `tests/`, or inside `seeds/`. If a change touches any of those paths, **abort immediately**.
2. If writing to `results/`, verify existing files/rows are preserved and only new data is appended.
3. Keep code modifications scoped to `kova/` and write-up artifacts scoped to `docs/`.
4. Keep `config.json` and API keys out of `results/` and `docs/`.

## Stage Checkpoint Protocol (`STATUS.md`)

After every stage (setup, pilot, full run, analysis, write-up, review):

1. Create or update `STATUS.md` in the project root (`C:\D_Drive\Projects\kova-option1\STATUS.md`).
2. Record:
   - **Stage name & timestamp**
   - **Status** (`completed` / `blocked` / `in_progress`)
   - **What was done & verified** (commands run, counts/outputs observed)
   - **Files created or modified** (confirming `tasks.json`, `tests/`, `seeds/` are untouched)
   - **Next stage / pending manual actions**
3. Never delete historical stage entries from `STATUS.md`; append or update the current status section cleanly while preserving stage history.
