# Forge Stage C Round 2 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Tune the 1.5B child until the practice suite shows a clear, pre-registered gain over the untuned child, or report honestly that it doesn't.

**Architecture:** There are two new harvest modes: `teacher` (the default team on 7B, three temperatures) and `self` (the latest tuned child, 8 attempts with at most 3 passes kept per task). Both feed the existing `examples.jsonl`. Training changes: 1 epoch, eval split by task, "NO ISSUES" reviewer replies filtered out, a probed token cap, and the GPU handed off from Ollama. Measurement adds a `default-large` ceiling arm and a `forge-compare` command that applies the fixed paired-bootstrap verdict.

**Tech Stack:** Python 3.13, pytest, numpy (engine venv); torch, transformers 5, peft, bitsandbytes (training venv); Ollama.

**Spec:** `docs/superpowers/specs/2026-11-29-prometheus-forge-stage-c-round2-design.md`

## Global Constraints

- Clear gain = mean paired per-task difference (tuned − base, each task's mean over seeds) **≥ +0.10** and the 95% bootstrap lower bound **> 0**; 10,000 resamples over tasks with fixed seed 0. **No gain** if the interval contains 0. **Worse** if the upper bound is below 0.
- Practice tasks are never trained on; the existing `_select` guard stays.
- Teacher: 3 attempts per training task, default plan with every role on `large`, and every role's temperature index = the attempt index (0, 1, 2).
- Self: 8 attempts per training task, default plan with every role on `tuned`. Temperatures come from `np.random.default_rng(zlib.crc32(f"self:{round}:{task}:{i}".encode()))`. Stop a task after 3 passing attempts.
- State files: `tuning/harvest-teacher.json`, `tuning/harvest-self-r{N}.json`. Source tags: `teacher:<task>:<i>`, `self:r<N>:<task>:<i>`.
- `train_lora.py --epochs` defaults to 1. Train from the base every round. The VRAM cap stays.
- No hyperparameter search against the practice suite.
- Commits: many small ones; never add Claude as co-author.

## Review Focus

- Self mode before any tuning round exists: `tuned` falls back to `small`, so the state file must be `harvest-self-r0.json` and the tags `self:r0:` (no crash). Pinned in Task 2.
- `forge-compare` given an arm with no rows, or tasks present in only one arm: compare only tasks that both arms have; with none, report a clear error. Pinned in Task 4.
- An eval split when every example comes from one source task: keep at least one task in train and at least one example in eval. Pinned in Task 3.
- A resumed teacher or self harvest must not redo saved attempts, and a self task that already has 3 passes is skipped. Pinned in Task 2.
- `ollama ps` failing or Ollama not running during the GPU hand-off: the tune continues. Pinned in Task 3.

---

### Task 1: Ceiling arm `default-large`

**Files:**
- Modify: `engine/prometheus/forge/practice_run.py` (`ARMS`, `_chooser`, add `_large`)
- Modify: `engine/prometheus/forge/commands.py` (no change if `--arms` is free text; verify)
- Test: `engine/tests/forge/test_practice.py`

**Interfaces:**
- Produces: `_large(plan: TeamPlan) -> TeamPlan` (every role in `plan.model` becomes `"large"`) and the arm `"default-large"`. `ARMS = ("creator", "default", "default-tuned", "default-large", "random")`.

- [ ] **Step 1:** Write the failing test `test_default_large_arm_uses_large_for_every_role`: `_chooser("default-large", home, FakeLLM(...), 0)("Write a Python CLI")[0].model` has every value equal to `"large"`, and `"default-large" in ARMS`.
- [ ] **Step 2:** Run `pytest tests/forge/test_practice.py -q`. Expected: FAIL.
- [ ] **Step 3:** Implement it, mirroring `_tuned`.
- [ ] **Step 4:** Run `pytest tests/forge/test_practice.py -q`. Expected: PASS.
- [ ] **Step 5:** Commit `"Practice arm: default team on the 7B model (ceiling)"`.

### Task 2: Harvest modes `teacher` and `self`

**Files:**
- Modify: `engine/prometheus/forge/tuning/harvest.py`
- Modify: `engine/prometheus/forge/commands.py` (`forge-harvest --mode mixed|teacher|self`; `--attempts` defaults to 3, 3 and 8 by mode when not given)
- Test: `engine/tests/forge/test_harvest.py`

**Interfaces:**
- Consumes: `rounds.latest(home)`, `config` model resolution (`tuned` falls back to `small`).
- Produces: `run_harvest(llm, home, attempts=None, resume=False, tasks=None, progress=..., mode="mixed") -> dict` with the same result keys as now. Helpers: `teacher_plan(text: str, i: int) -> TeamPlan`, `self_plan(text: str, name: str, i: int, round_n: int) -> TeamPlan`, and `SELF_KEEP = 3`.

- [ ] **Step 1:** Write the failing tests:
  - `test_teacher_plan_is_default_on_large_at_attempt_temperature`: for i in 0, 1, 2, every model is `"large"`, every temp is `i`, and the roles equal `default_plan(text).roles`.
  - `test_self_plan_is_default_on_tuned_with_seeded_temps`: every model is `"tuned"`; the same arguments give the same temps, and a different `i` gives different temps for at least one i in range(8).
  - `test_self_harvest_stops_task_after_three_passes`: a FakeLLM team whose builds always pass (monkeypatch `hidden_score` to rate 1.0) runs only 3 attempts per task with `attempts=8`.
  - `test_self_harvest_without_rounds_uses_r0_state_and_tags`: the state file is `harvest-self-r0.json` and the example sources start with `self:r0:`.
  - `test_teacher_resume_skips_saved_attempts`: a second run with `resume=True` makes no new `run_task` calls.
  - `test_mixed_mode_unchanged`: the existing harvest tests pass without changes.
- [ ] **Step 2:** Run `pytest tests/forge/test_harvest.py -q`. Expected: the new tests FAIL.
- [ ] **Step 3:** Implement it: pick the plan function, the state path, the source prefix and the keep-limit by mode. Use the loop already there; the "extra attempt when nothing passed" rule applies to `mixed` only.
- [ ] **Step 4:** Run `pytest tests/forge/test_harvest.py tests/forge/test_forge_cli.py -q`. Expected: PASS.
- [ ] **Step 5:** Commit `"forge-harvest: teacher and self modes"`.

### Task 3: Training changes

**Files:**
- Modify: `engine/prometheus/forge/tuning/train_lora.py` (`--epochs`, eval split by task)
- Modify: `engine/prometheus/forge/tuning/tune.py` (filter in `build_dataset`, GPU hand-off in `run_tune`, `--max-tokens` passed through)
- Test: `engine/tests/forge/test_tune.py`, plus a new `engine/tests/forge/test_train_split.py` (pure-Python split helper; must not import torch)

**Interfaces:**
- Produces: `task_of(source: str) -> str` (the middle part of `<kind>:<task>:<i>`, or the part after `self:rN:`). `split_by_task(rows: list[dict], frac: float = 0.1, seed: int = 0) -> tuple[list, list]` (train, eval). Both live in a new `engine/prometheus/forge/tuning/split.py` with no torch import; `train_lora.py` loads it by file path, because it runs in the other venv.
- `build_dataset` drops rows where `role == "reviewer"` and the assistant reply, stripped, is `"NO ISSUES"`.
- `run_tune(..., max_tokens: int | None = None)` passes `--max-tokens` when it is set. Before training, `free_gpu(runner)` runs `ollama ps` and then `ollama stop <name>` for each model listed; any error is ignored.

- [ ] **Step 1:** Write the failing tests:
  - `test_task_of_handles_all_source_kinds`: `train:slugify:2`, `teacher:slugify:0` and `self:r2:slugify:5` all map to `slugify`; `real:T0001` maps to `real:T0001`.
  - `test_split_by_task_keeps_tasks_apart`: no task appears in both lists, and the eval tasks are about 10% of the tasks.
  - `test_split_by_task_single_task_still_has_eval`: with one task, train is not empty and eval has at least one row, split by row as a fallback.
  - `test_build_dataset_drops_no_issues_reviews`: a reviewer "NO ISSUES" row is absent from data.jsonl, and a planner row is present.
  - `test_free_gpu_stops_listed_models_and_ignores_errors`: the fake runner is called with `["ollama","stop","forge-coder:1.5b-t1"]`; a runner that raises does not propagate the error.
- [ ] **Step 2:** Run `pytest tests/forge/test_tune.py tests/forge/test_train_split.py -q`. Expected: FAIL.
- [ ] **Step 3:** Implement it. In `train_lora.py`, add `--epochs` (default 1) and replace the random 10% eval with `split_by_task` on rows carrying their `source`.
- [ ] **Step 4:** Run `pytest tests/forge -q -k "tune or split or tuning"`. Expected: PASS.
- [ ] **Step 5:** Token-cap probe: run the `vram_probe2.py` pattern at 3072 under fraction 0.95 in the training venv. Keep 3072 as `MAX_TOKENS` if the fwd+bwd peak is at most 3.7 GB, otherwise keep 2048. Record the peak in the commit message.
- [ ] **Step 6:** A 2-step smoke run of `train_lora.py` on `smoke/data.jsonl` with the new flags. Expected: exit 0 and `metrics.json` written.
- [ ] **Step 7:** Commit `"Tuning: 1 epoch, eval held out by task, skip NO-ISSUES reviews, free the GPU first"` (and, if the cap changed, a separate commit `"train_lora: 3072-token cap (peak X GB)"`).

### Task 4: `forge-compare`, the clear-gain verdict

**Files:**
- Create: `engine/prometheus/forge/compare.py`
- Modify: `engine/prometheus/forge/commands.py` (`forge-compare --base default --tuned default-tuned --runs <file1,file2,...>`; `--runs` defaults to `practice/latest.json`)
- Test: `engine/tests/forge/test_compare.py`

**Interfaces:**
- Produces: `paired_verdict(rows: list[dict], base: str, tuned: str, resamples: int = 10000, seed: int = 0) -> dict` with keys `mean_diff`, `ci_low`, `ci_high`, `n_tasks`, `verdict` (one of `"clear gain"`, `"no gain"`, `"worse"`, `"gain below +0.10"`), `per_task` (task → diff), `per_kind` (kind → (base mean, tuned mean)). `load_rows(paths: list[Path]) -> list[dict]`: rows from several practice result files; for a duplicate `(arm, seed, task)`, the later file wins.

- [ ] **Step 1:** Write the failing tests:
  - `test_clear_gain_when_every_task_improves`: 20 tasks, base 0.4 and tuned 0.6 on every seed → `verdict == "clear gain"`, `mean_diff == pytest.approx(0.2)`, and `ci_low > 0`.
  - `test_no_gain_when_differences_cancel`: half the tasks +0.5 and half −0.5 → `"no gain"`.
  - `test_worse_when_tuned_drops`: every task −0.3 → `"worse"`.
  - `test_small_positive_gain_is_not_clear`: every task +0.05 → `"gain below +0.10"`.
  - `test_only_shared_tasks_are_compared`: a task present only in base is left out of `n_tasks`.
  - `test_no_shared_tasks_raises`: raises `ValueError` with "no tasks" in the message.
  - `test_load_rows_later_file_wins`.
- [ ] **Step 2:** Run `pytest tests/forge/test_compare.py -q`. Expected: FAIL.
- [ ] **Step 3:** Implement it: average each task's rate over seeds per arm, take differences, then bootstrap by resampling tasks with `np.random.default_rng(seed)`; the CI is the 2.5th and 97.5th percentiles of the resampled means. The CLI prints the verdict, the mean and CI, the per-kind table, and the tasks that moved.
- [ ] **Step 4:** Run `pytest tests/forge/test_compare.py tests/forge/test_forge_cli.py -q`. Expected: PASS.
- [ ] **Step 5:** Run the full forge suite: `pytest tests/forge -q`. Expected: all pass (the known `test_server` large-body flake may fail under load; re-run it alone).
- [ ] **Step 6:** Commit `"forge-compare: paired bootstrap verdict for tuned vs base"` and push.

### Task 5: Run the schedule (owner's terminal; Claude watches the logs)

Each command runs from `D:/Projects/prometheus/engine` with `.venv/Scripts/prometheus`. Each one resumes with `--resume`.

- [ ] **Step 1:** Ceiling: `forge-practice --arms default-large --seeds 0`. Record the mean. If it is under 0.65, tell the owner before the teacher harvest that a clear gain is unlikely.
- [ ] **Step 2:** Baseline: `forge-practice --arms default --seeds 2`.
- [ ] **Step 3:** `forge-harvest --mode teacher` (about 14 h).
- [ ] **Step 4:** `forge-tune` → round 2 (`forge-coder:1.5b-t2`).
- [ ] **Step 5:** `forge-practice --arms default-tuned --seeds 0,1,2`, then `forge-compare --runs <round-1 file>,<baseline seed-2 file>,<this file>`.
- [ ] **Step 6:** `forge-harvest --mode self` (about 5 h, with the round 2 child).
- [ ] **Step 7:** `forge-tune` → round 3, then practice and compare as in Step 5.
- [ ] **Step 8:** Only if round 3's `mean_diff` is greater than round 2's and time remains: repeat Steps 6–7 once.

### Task 6: Report

**Files:**
- Modify: `docs/forge.md` (a "Stage C round 2" section)

- [ ] **Step 1:** Write, for each round: example counts by source, role and writer; eval loss; the per-kind table; the `forge-compare` verdict with mean and CI. Also include the ceiling, the `kmeans_helper` finding, and build speed. Say plainly whether the clear-gain test passed.
- [ ] **Step 2:** Commit `"Stage C round 2 results"` and push.
