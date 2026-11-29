# PROMETHEUS Forge, Stage C round 2: a clear gain from tuning

## Why

Round 1 tuned the 1.5B child on 471 harvested examples and gained nothing: 0.525 against 0.525 on the practice suite. The owner wants a **clear, measured gain** in hidden-test pass rate. Up to about 2 days of laptop time is fine.

What round 1 showed (2026-11-29):

- **The failures are coding ability.** Hidden tests fail on wrong logic, such as calculator precedence, unconverted markdown and NaN unit conversion. Both arms fail the same way, so formatting is not the problem.
- **The teacher is much stronger.** On the 60 training tasks, the default team fully passed 35 with the 7B model against 11 with the 1.5B model. Distillation has real room to help.
- **Round 1 data was thin where it counts.** Backend had 22 examples and frontend 41. About 25% of the examples were dropped by the 2048-token cap, mostly long code replies. 83 of the examples are reviewer replies of just "NO ISSUES". All of the teacher data comes from 7B teams, whose board differs from the one the 1.5B team works with in practice.
- **Training overfit in epoch 2.** Eval loss went 0.173 to 0.177 while train loss fell to 0.07.

## Goals

1. Measure the ceiling: the default team on the 7B model, on the practice suite.
2. Harvest a lot more teacher data: more 7B-team attempts per training task, kept only when they pass.
3. Harvest on-policy data: the tuned 1.5B team attempts each training task many times and keeps its own passing work.
4. Train better: 1 epoch, train from the base each round on all the data, hold out the eval set by task, and filter out examples that teach nothing.
5. Judge each round with one fixed **clear-gain test**, decided in advance (below).

## Non-goals

- New practice tasks, or any training on practice tasks. The existing guard stays.
- Changing the Creator. It already has `tuned` as a model option.
- Paid or API models. The teacher is the local `qwen2.5-coder:7b`.

## Anti-goals

- **Tuning against the test.** No hyperparameter search scored on the practice suite. The schedule below is fixed now, and every round is judged by the same rule.
- Claiming a gain that sits inside the noise.
- Freezing the laptop. The VRAM cap stays, and the trainer and Ollama never hold the GPU at the same time.

## The clear-gain test (decided now)

- **Arms:** `default` (base 1.5B) and `default-tuned` (latest round), 3 seeds each (0, 1, 2), on all 20 practice tasks. `default` seeds 0 and 1 already exist from round 1, so only seed 2 is new.
- **Statistic:** for each task, the tuned arm's mean rate over seeds minus the base arm's. The headline is the mean of those 20 paired differences.
- **Uncertainty:** a 95% bootstrap interval over tasks, with 10,000 resamples and a fixed seed.
- **Verdict:** **clear gain** if the mean is at least +0.10 **and** the lower end of the interval is above 0. **No gain** if the interval contains 0. **Worse** if the upper end is below 0.
- A new command, `prometheus forge-compare`, prints the verdict from the saved practice results. Rows may come from several result files, so the base arm is not re-run every round.

## Approaches considered

1. **More teacher data only.** Strong data, but about 15–20 h of 7B builds, and it leaves the board-mismatch problem.
2. **Self-improvement only.** Cheap (about 30 s per build), but it can only sharpen what the 1.5B team can almost do already.
3. **Both: teacher first, then self-improvement. Chosen by the owner.** Teacher data teaches what the student can't do yet. The student's own passing runs then fix the mismatch, because those examples carry the student's own board.

## Design

### Ceiling arm

Add the practice arm `default-large`: the default plan with every role on `large`. It runs once, on seed 0 (about 1.6 h). It is only a reference: if the 7B team itself scores near 0.525, no amount of distillation can give a clear gain, and the report says so.

### Harvest modes

`forge-harvest --mode mixed|teacher|self` (`mixed` is today's behaviour and stays the default).

- **teacher:** 3 attempts per training task, each with the default plan on `large`. The attempts differ only in temperature: every role is set to temperature index 0, then 1, then 2. That gives 180 builds, about 14 h.
- **self:** 8 attempts per training task with the default plan on `tuned`, which means the latest round. Each attempt draws its role temperatures from a seeded random generator (`crc32(f"self:{round}:{task}:{i}")`). At most **3 passing attempts per task** are kept, so easy tasks don't dominate. That gives 480 builds, about 5 h.
- Each mode keeps its own resume state: `harvest-teacher.json`, and `harvest-self-r{N}.json` where N is the round of the `tuned` model used. All examples go to the shared `examples.jsonl` (already de-duplicated by id). The source tags are `teacher:<task>:<i>` and `self:r<N>:<task>:<i>`.
- Only full passes count, as now.

### Training changes

- **Epochs:** a `--epochs` flag on `train_lora.py`, default 1.
- **Eval split by task:** examples are grouped by their source task, and about 10% of the training tasks go to eval. Eval loss is then measured on unseen tasks.
- **Filter:** reviewer replies that are only "NO ISSUES" are left out of the training data. They are kept in `examples.jsonl`, but `build_dataset` skips them. *(My call: they teach the reviewer to approve everything, which weakens the fix loop.)*
- **Token cap:** probe 3072 under a 0.95 VRAM fraction with the chunked loss. Keep 3072 if a training step fits with headroom (peak at most 3.7 GB), otherwise stay at 2048. *(My call; it is decided once by the probe, not by practice results.)*
- **From the base every round**, on all eligible data. No continuing from the previous adapter.
- **GPU hand-off:** before training, `forge-tune` unloads any running Ollama models (`ollama stop` for each model listed by `ollama ps`).

### Schedule

| Step | What | Time |
|---|---|---|
| 1 | Code changes and tests | — |
| 2 | Ceiling: practice `default-large`, seed 0 | ~1.6 h |
| 3 | Baseline: practice `default`, seed 2 | ~20 min |
| 4 | Teacher harvest | ~14 h |
| 5 | Tune round 2 (round 1 data + teacher data) | ~1 h |
| 6 | Practice `default-tuned` seeds 0–2, then `forge-compare` | ~30 min |
| 7 | Self harvest with the round 2 child | ~5 h |
| 8 | Tune round 3 (all data) | ~1.5 h |
| 9 | Practice `default-tuned` seeds 0–2, then `forge-compare` | ~30 min |
| 10 | Optional: one more self round, only if round 3 beat round 2 on the paired difference and time remains | ~7 h |
| 11 | Write the results into `docs/forge.md` | — |

The total is about 25 h, or 32 h with step 10. Long steps run in the owner's terminal and resume after a stop.

### Report

For each round: example counts by source, role and writer; eval loss; per-kind rates; and the paired-difference verdict with its interval. Plus the ceiling, a look at the `kmeans_helper` regression, and build speed. The report states plainly whether the clear-gain test passed.

## Left to the builder

- How the per-attempt temperatures are applied to the plan (`TeamPlan.temp`).
- The exact output format of `forge-compare`.
- Where the task grouping for the eval split comes from: the `source` field already holds `<kind>:<task>:<i>`.
