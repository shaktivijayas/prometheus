# PROMETHEUS Forge Stage C Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The 1.5B children are fine-tuned on the team's own passing work, served through Ollama as a `tuned` model option the Creator can choose, and measured against the untuned children on the practice suite.

**Architecture:** Every child call is recorded on the board. A new training suite (practice-suite format, disjoint from it) is attempted several times per task, and the calls from attempts that pass hidden tests become `examples.jsonl`. A separate training venv runs QLoRA on `Qwen2.5-Coder-1.5B-Instruct`, then merges it, converts it to GGUF and registers it with `ollama create`. `tuned` becomes a third per-role model option in `TeamPlan`.

**Tech Stack:** Python 3.13 engine (CPU torch, unchanged). Training venv on D: with CUDA torch, `transformers`, `peft`, `bitsandbytes`, `accelerate`, `datasets`. llama.cpp `convert_hf_to_gguf.py` + `gguf`. Ollama 0.40.

**Spec:** `docs/superpowers/specs/2026-11-26-prometheus-forge-stage-c-design.md`

## Global Constraints

- Everything Stage C writes (weights, venv, caches, temp, adapters, GGUFs) lives on D:, under `forge_home/tuning/` unless stated otherwise. Set `HF_HOME`, `TMP`, `TEMP` and `PIP_CACHE_DIR` to D: paths in every subprocess that downloads or trains.
- Base model: `Qwen/Qwen2.5-Coder-1.5B-Instruct` (Apache-2.0). Never `qwen2.5-coder:3b`.
- No paid service or API key. No solutions written by Claude or any API model; only children's passing work is training data.
- Practice-suite tasks must never appear in training data in any form.
- Calls (transcripts) are private: never in the dashboard export, even with `--include-tasks`.
- Long jobs (harvest, training) save progress and resume with `--resume`.
- LoRA: r=16, alpha=32, dropout=0.05, target `q_proj,k_proj,v_proj,o_proj,gate_proj,up_proj,down_proj`. 2 epochs, lr 2e-4, max 4096 tokens (longer examples dropped), batch 1, gradient accumulation 8, 4-bit NF4 base, loss on the assistant turn only, 10% held out.
- Ollama tag: `forge-coder:1.5b-t{N}`, N = tuning round starting at 1. GGUF quantisation `q8_0`. Modelfile copies the TEMPLATE and stop PARAMETERs from `ollama show qwen2.5-coder:1.5b --modelfile`.
- Retrain only when there are at least 50 examples not used in the previous round.
- Commits: many small ones, no co-author line.

## Review Focus

1. **Harvest stopped mid-attempt by the memory reaper:** a resume must not duplicate examples already in `examples.jsonl`. Pinned in Task 4 (`test_harvest_resume_does_not_duplicate`).
2. **No tuning round yet, but a plan says `tuned`** (a Creator exploring, or old experience): it must run on the small model, not crash on an unknown tag. Pinned in Task 2 (`test_tuned_falls_back_to_small_without_a_round`).
3. **The saved Creator was built for 23-dim plans:** loading it after the plan vector grows must rebuild and relearn from the experience log, not crash. Pinned in Task 2 (`test_creator_rebuilds_when_plan_dim_changes`).
4. **A training task text that is near-identical to a practice task** (copied and lightly reworded): it must be refused. Pinned in Task 3 (`test_training_and_practice_are_disjoint`, comparing names, and texts by word overlap below 0.6).
5. **A real task rated 👎 that also passed its own tests:** it must never become training data. Pinned in Task 5 (`test_thumbs_down_is_never_used`).

---

### Task 1: Record every child call

**Files:**
- Modify: `engine/prometheus/forge/board.py` (add `calls`)
- Modify: `engine/prometheus/forge/team.py` (`_Team.ask`)
- Modify: `engine/prometheus/forge/service.py` (`task_detail` drops `calls`)
- Test: `engine/tests/forge/test_team.py`, `engine/tests/forge/test_service.py` (or wherever `task_detail` is tested)

**Interfaces:**
- Produces: `Board.calls: list[dict]`, each `{"role": str, "kind": str, "model": str, "system": str, "user": str, "reply": str}`. Serialised in `Board.to_dict()["calls"]`, so it is saved in `board.json`.
- Produces: `service.task_detail(store, id)` returns the board without `"calls"`.

- [ ] **Step 1: Write failing tests**

```python
def test_every_child_call_is_recorded(tmp_path):
    res = run_team("add two numbers", DEFAULT_PLAN, make_llm(), tmp_path, PY, node=None)
    calls = res.board.calls
    assert len(calls) == res.calls
    assert {"role", "kind", "model", "system", "user", "reply"} <= set(calls[0])
    assert calls[0]["role"] == "planner" and calls[0]["user"].startswith("KIND: plan")

def test_task_detail_never_includes_calls(tmp_path):  # private, like the transcript itself
    # run one task through service.run_task with the scripted LLM, then:
    assert "calls" not in service.task_detail(store, rec.id)["board"]
```

- [ ] **Step 2: Run them:** `.venv/Scripts/python -m pytest tests/forge -k "recorded or never_includes_calls" -q`. Expected: 2 FAIL.
- [ ] **Step 3: Implement.** `_Team.ask` appends the dict after `llm.complete` returns. `model` is the resolved Ollama tag, not the size word. `task_detail` copies the board dict and pops `"calls"`.
- [ ] **Step 4: Run all Forge tests:** `.venv/Scripts/python -m pytest tests/forge -q`. Expected: all pass.
- [ ] **Step 5: Commit** `"Record every child call on the board (kept private)"`.

### Task 2: `tuned` as a third model option

**Files:**
- Modify: `engine/prometheus/forge/plan.py` (`MODELS`, `PLAN_DIM`, `to_vector`, `random_plan`, `describe`)
- Modify: `engine/prometheus/forge/config.py` (`models()` resolves `tuned`)
- Create: `engine/prometheus/forge/tuning/__init__.py`, `engine/prometheus/forge/tuning/rounds.py`
- Modify: `engine/prometheus/forge/creator.py` (`ForgeCreator.load` handles a dim change)
- Test: `engine/tests/forge/test_plan.py`, `engine/tests/forge/test_creator.py`, `engine/tests/forge/test_tuning_rounds.py`

**Interfaces:**
- Produces: `MODELS = ("small", "tuned", "large")`. `to_vector` adds one `tuned` flag per role after the `large` flags, so `PLAN_DIM == 30`.
- Produces: `rounds.latest(home: Path) -> dict | None`, reading `home/"tuning"/"rounds.json"` (a list of `{"round": int, "tag": str, "examples": int, "eval_loss": float, "created": str}`).
- Produces: `rounds.add(home: Path, entry: dict) -> None` (appends).
- Produces: `config.models(home: Path | None = None)` returns a dict that includes `"tuned"`: the latest round's tag, or the `small` tag when there is no round.
- Consumes: `ExperienceLog(d).all()` (plans stored as dicts).

- [ ] **Step 1: Write failing tests**

```python
def test_tuned_falls_back_to_small_without_a_round(tmp_path):
    assert config.models(tmp_path)["tuned"] == config.models(tmp_path)["small"]
    rounds.add(tmp_path, {"round": 1, "tag": "forge-coder:1.5b-t1", "examples": 300, "eval_loss": 0.4, "created": "x"})
    assert config.models(tmp_path)["tuned"] == "forge-coder:1.5b-t1"

def test_plan_vector_has_tuned_flags():
    p = TeamPlan(("planner", "tester", "integrator"), {"tester": "tuned"}, 1, False, {}).validated()
    assert PLAN_DIM == 30 and p.model["tester"] == "tuned" and p.to_vector().shape == (30,)
    assert "tester (tuned)" in p.describe()

def test_random_plans_use_all_three_models():
    rng = np.random.default_rng(0)
    seen = {m for _ in range(200) for m in random_plan(rng).model.values()}
    assert seen == {"small", "tuned", "large"}

def test_creator_rebuilds_when_plan_dim_changes(tmp_path):
    # save a creator whose checkpoint records plan_dim=23, add 3 experiences, then:
    c = ForgeCreator.load(tmp_path)
    assert c.n_seen == 3 and c.choose(feats("x"), np.random.default_rng(0))[0] is not None
```

Update `test_constants` to `PLAN_DIM == 30`.

- [ ] **Step 2: Run them.** Expected: FAIL.
- [ ] **Step 3: Implement.** Plans saved with `"tuned"` stay valid. Plans with an unknown model word validate to `"small"`, as now. `ForgeCreator.save` records `plan_dim`. `load` compares it to `PLAN_DIM`, and on a mismatch builds fresh nets and calls `learn(ExperienceLog(d).all())`, recomputing each plan vector from its dict. `team.py` and `service.py` pass `config.models(home)` as `model_tags`.
- [ ] **Step 4: Run all Forge tests.** Expected: all pass.
- [ ] **Step 5: Commit** `"Add tuned as a per-role model option the Creator can choose"`.

### Task 3: The training suite (about 60 tasks, disjoint from practice)

**Files:**
- Modify: `engine/prometheus/forge/practice_run.py`: `load_suite(suite_dir: Path = SUITE_DIR)`
- Create: `engine/prometheus/forge/training/suite.json` and `engine/prometheus/forge/training/<name>/{task.md, hidden/...}` for each task
- Create: `engine/tests/forge/training_reference/<name>/...` (a reference solution per task; used only by tests, never given to the team)
- Test: `engine/tests/forge/test_training_suite.py`

**Interfaces:**
- Produces: `TRAINING_DIR = Path(practice_run.__file__).parent / "training"`. `load_suite(TRAINING_DIR) -> list[PracticeTask]` uses the same fields as practice.

**Content rules:** 12 tasks per kind (`script`, `api`, `ai`, `web`, `app`), 60 in total. Each `task.md` names its files, functions, endpoints and element ids, as practice tasks do. Web and app tasks put their logic in `logic.js` with `export function`, and their hidden tests use the practice style (an HTML id check, plus a `logic_check.mjs` run by node). API tasks use FastAPI with `app` in `app.py`. AI tasks use scikit-learn/numpy, or a `client.complete(messages)` stub, as in `chatbot_wrapper`. No task may reuse a practice task's subject (wordcount, csv summary, rename by date, JSON merge, todo, URL shortener, notes search, temperature conversion, calculator, counter, pomodoro, quiz, expense tracker, markdown preview, unit converter, todo page, spam classifier, keyword sentiment, k-means, chatbot).

- [ ] **Step 1: Write failing tests**

```python
def test_training_suite_has_60_tasks_12_per_kind(): ...
@pytest.mark.parametrize("name", [t.name for t in load_suite(TRAINING_DIR)])
def test_hidden_tests_pass_on_reference(name, tmp_path): ...   # rate == 1.0 (node/fastapi skips as in practice)
@pytest.mark.parametrize("name", [t.name for t in load_suite(TRAINING_DIR)])
def test_hidden_tests_fail_on_empty_project(name, tmp_path): ...  # rate == 0.0
def test_training_and_practice_are_disjoint():
    # no shared names, and no training text whose word-set Jaccard with any practice text is >= 0.6
```

- [ ] **Step 2: Run them.** Expected: FAIL (no suite yet).
- [ ] **Step 3: Write the 60 tasks, hidden tests and reference solutions** (in batches of one kind each, running that kind's tests before the next).
- [ ] **Step 4: Run** `.venv/Scripts/python -m pytest tests/forge/test_training_suite.py tests/forge/test_practice.py -q`. Expected: all pass.
- [ ] **Step 5: Commit** one commit per kind, for example `"Training suite: 12 script tasks"`.

### Task 4: Harvest passing work into examples

**Files:**
- Create: `engine/prometheus/forge/tuning/examples.py`
- Create: `engine/prometheus/forge/tuning/harvest.py`
- Modify: `engine/prometheus/forge/commands.py` (`forge-harvest`)
- Test: `engine/tests/forge/test_harvest.py`

**Interfaces:**
- Consumes: `Board.calls` (Task 1), `load_suite(TRAINING_DIR)` (Task 3), `hidden_score`, `service.run_task(..., learn=False)`, `random_plan`, `default_plan`.
- Produces: `examples.from_calls(calls: list[dict], source: str) -> list[dict]`. Each example is `{"messages": [{"role": "system", ...}, {"role": "user", ...}, {"role": "assistant", ...}], "role": str, "model": str, "source": str, "id": str}`, where `id` is the sha256 of the three message contents. Reviewer calls are kept only when the reply is exactly `NO ISSUES`.
- Produces: `examples.append(path: Path, new: list[dict]) -> int`, which appends only unseen ids and returns how many it added.
- Produces: `harvest.run_harvest(llm, home, attempts: int = 3, resume: bool = False, tasks: list[str] | None = None, progress=...) -> dict`. For each training task, attempt `i` uses: i=0 `default_plan(text)`; i=1 the same plan with every role on `large`; i≥2 `random_plan(rng)` with seed `hash(name, i)`. If no attempt passes, one more all-`large` attempt is made. An attempt passes when `hidden_score(...)["rate"] == 1.0`. Progress goes to `home/tuning/harvest.json` as `{"done": [[name, i], ...], "kept": int}` after every attempt. Examples go to `home/tuning/examples.jsonl` with source `"train:<name>:<i>"`.
- CLI: `prometheus forge-harvest [--attempts 3] [--tasks a,b] [--resume]`.

- [ ] **Step 1: Write failing tests** (with the scripted `make_llm` and a two-task suite via `tasks=`)

```python
def test_only_passing_attempts_become_examples(tmp_path, monkeypatch): ...   # a failing script adds 0 examples
def test_examples_are_chat_triples_with_ids(tmp_path): ...
def test_reviewer_kept_only_when_no_issues(): ...
def test_harvest_resume_does_not_duplicate(tmp_path, monkeypatch):
    # stop after the first attempt (KeyboardInterrupt, as in the practice resume test), resume,
    # and check that the ids in examples.jsonl are unique and the attempts in harvest.json are all present
def test_harvest_refuses_practice_tasks(tmp_path):
    with pytest.raises(ValueError):
        run_harvest(make_llm(), tmp_path, tasks=["wordcount"])
```

- [ ] **Step 2: Run them.** Expected: FAIL.
- [ ] **Step 3: Implement** `examples.py`, `harvest.py` and the CLI command.
- [ ] **Step 4: Run all Forge tests.** Expected: all pass.
- [ ] **Step 5: Commit** `"forge-harvest: keep children's passing work as training examples"`.

### Task 5: Real tasks join the training data

**Files:**
- Modify: `engine/prometheus/forge/tuning/examples.py`
- Test: `engine/tests/forge/test_harvest.py`

**Interfaces:**
- Produces: `examples.from_real_tasks(store: TaskStore) -> list[dict]`. A task is eligible when its board has `calls`, `rating != -1`, and either `rating == 1` or (`parts.total > 0` and `parts.passed == parts.total`). Source is `"real:<id>"`.

- [ ] **Step 1: Write failing tests:** `test_passing_real_task_is_used`, `test_thumbs_up_is_used_even_if_tests_failed`, `test_thumbs_down_is_never_used`, `test_old_tasks_without_calls_are_skipped`.
- [ ] **Step 2: Run them.** Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run all Forge tests.** Expected: all pass.
- [ ] **Step 5: Commit** `"Real tasks that pass or get a thumbs-up become training data"`.

### Task 6: Training environment on D: (the downloads)

**Files:**
- Create: `engine/prometheus/forge/tuning/setup_env.py`
- Modify: `engine/prometheus/forge/commands.py` (`forge-tune-setup`)
- Test: `engine/tests/forge/test_tuning_setup.py` (only the command-building is unit-tested; the real install is verified by hand)

**Interfaces:**
- Produces: `setup_env.paths(home) -> dict` with `venv = home/"tuning"/"venv"`, `base = home/"tuning"/"base"`, `llamacpp = home/"tuning"/"llama.cpp"`, `hf_home = home/"tuning"/"hf"`.
- Produces: `setup_env.steps(home) -> list[list[str]]`, the exact commands:
  1. `python -m venv <venv>`
  2. `<venv>/Scripts/pip install torch --index-url https://download.pytorch.org/whl/cu124`
  3. `pip install "transformers>=4.46" "peft>=0.13" "bitsandbytes>=0.44" accelerate datasets gguf sentencepiece`
  4. `huggingface-cli download Qwen/Qwen2.5-Coder-1.5B-Instruct --local-dir <base>`
  5. `git clone --depth 1 https://github.com/ggml-org/llama.cpp <llamacpp>`
  
  Every step runs with `TMP`, `TEMP`, `PIP_CACHE_DIR` and `HF_HOME` on D:.
- Produces: `setup_env.check(home) -> list[str]`, the problems still open (empty means ready). It runs `python -c "import torch; assert torch.cuda.is_available()"` in the venv and checks that `<base>/config.json` and `<llamacpp>/convert_hf_to_gguf.py` exist.
- CLI: `prometheus forge-tune-setup` runs the steps that `check` reports as missing, then prints `ready` or the remaining problems.

- [ ] **Step 1: Write failing tests:** `test_all_paths_are_under_home`, `test_steps_set_d_drive_env` (the env dict passed to each step has no `C:` value for TMP, TEMP, PIP_CACHE_DIR or HF_HOME), `test_check_reports_missing_pieces_on_empty_home`.
- [ ] **Step 2: Run them.** Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run the tests.** Expected: pass. Then run `prometheus forge-tune-setup` for real (about 6 GB). Expected final line: `ready`. Check that C: free space did not drop by more than 0.2 GB.
- [ ] **Step 5: Commit** `"forge-tune-setup: training venv, base weights and converter on D:"`.

### Task 7: Train, merge, convert, register

**Files:**
- Create: `engine/prometheus/forge/tuning/train_lora.py` (a standalone script run by the training venv's Python; it imports nothing from `prometheus`)
- Create: `engine/prometheus/forge/tuning/tune.py`
- Modify: `engine/prometheus/forge/commands.py` (`forge-tune`)
- Test: `engine/tests/forge/test_tune.py`

**Interfaces:**
- `train_lora.py` CLI: `--base <dir> --data <examples.jsonl> --out <dir> [--resume]`. It loads the base model in 4-bit NF4 with bf16 compute (fp16 if bf16 is unsupported), applies the LoRA settings from Global Constraints, tokenises with `tokenizer.apply_chat_template`, masks the loss to the assistant tokens, drops examples over 4096 tokens, holds out 10% (seed 0), trains with HF `Trainer`, saves checkpoints every 50 steps under `<out>/ckpt`, and resumes from the latest one with `--resume`. It writes `<out>/adapter/` and `<out>/metrics.json` (`{"train_examples", "eval_examples", "eval_loss"}`), then merges in fp16 into `<out>/merged/`.
- `tune.build_dataset(home, store) -> tuple[Path, int, int]` writes `home/tuning/round{N}/data.jsonl` (harvested + real examples) and returns `(path, total, new_since_last_round)`.
- `tune.modelfile(gguf: Path, base_modelfile: str) -> str` keeps the `TEMPLATE` block and `PARAMETER stop` lines from `base_modelfile`, with `FROM <gguf>`.
- `tune.run_tune(home, store, resume=False, min_new=50) -> dict`:
  1. Build the dataset; if `new < min_new`, stop and say so.
  2. Run `train_lora.py` in the training venv.
  3. Run `<llamacpp>/convert_hf_to_gguf.py <merged> --outtype q8_0 --outfile <round>/model.gguf` in the training venv.
  4. Write the Modelfile, then run `ollama create forge-coder:1.5b-t{N} -f <Modelfile>`.
  5. Call `rounds.add`.
- CLI: `prometheus forge-tune [--resume] [--min-new 50]`.

- [ ] **Step 1: Write failing tests:** `test_modelfile_keeps_template_and_stops`, `test_build_dataset_counts_new_examples`, `test_run_tune_stops_below_min_new`, and `test_run_tune_runs_steps_in_order` (subprocess monkeypatched; it asserts the train → convert → create order and that `rounds.json` gains round 1 with the right tag).
- [ ] **Step 2: Run them.** Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run all Forge tests.** Expected: all pass. Then smoke-test for real: `train_lora.py` on a 20-example slice with `--max-steps 5`, which should finish without CUDA out-of-memory and write `metrics.json`.
- [ ] **Step 5: Commit** `"forge-tune: QLoRA the 1.5B child, convert to GGUF, register in Ollama"`.

### Task 8: Measure tuned vs untuned, and report

**Files:**
- Modify: `engine/prometheus/forge/practice_run.py` (`ARMS`, `_chooser`)
- Modify: `docs/forge.md` (Stage C section and live results)
- Test: `engine/tests/forge/test_practice.py`

**Interfaces:**
- Produces: arm `"default-tuned"`, which is `default_plan(text)` with every `small` role set to `tuned`. `ARMS = ("creator", "default", "default-tuned", "random")`.

- [ ] **Step 1: Write failing test** `test_default_tuned_arm_uses_tuned_for_small_roles`.
- [ ] **Step 2: Run it.** Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run all Forge tests.** Expected: all pass.
- [ ] **Step 5: Commit** `"Practice arm: default team on the tuned child"`.
- [ ] **Step 6: Run the real pipeline:** `forge-harvest --resume` until it finishes, then `forge-tune`, then `forge-practice --arms default,default-tuned --seeds 0,1 --resume`.
- [ ] **Step 7: Write the results into `docs/forge.md`:** example counts by source and role, eval loss, and the hidden-test pass rate per arm (mean ± std, per kind). Say plainly whether the gap is larger than the spread across seeds. Commit `"Stage C results"`.
