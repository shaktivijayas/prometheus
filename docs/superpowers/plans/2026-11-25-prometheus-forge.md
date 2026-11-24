# PROMETHEUS Forge Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** You give PROMETHEUS a software task. A Creator network we train picks a team plan, a team of local coding models builds the project in a sandboxed folder, and the Creator learns from every outcome.

**Architecture:**
- A new package `engine/prometheus/forge/`:
  - a small Ollama client, plus a fake model for tests
  - a structured board that the role-children read and write
  - a sandbox that runs only fixed harness commands, with time limits
  - an orchestrator that runs plan → debate → write → test → review/fix → integrate
- **The Creator.** An ensemble of small PyTorch networks predicts each team plan's score from task features. It picks a plan with an upper-confidence bonus and retrains after every task and every rating (a contextual bandit).
- **Evidence.** A practice suite with hidden tests compares the trained Creator with default and random plans.
- **Using it.** `prometheus serve` (stdlib HTTP server, 127.0.0.1 only) hosts the dashboard with live Forge pages.

**Tech Stack:**
- Python ≥3.11, numpy, torch (already dependencies); stdlib `urllib`, `http.server`, `subprocess`, `xml.etree`; pytest.
- Ollama (MIT), with Qwen2.5-Coder 1.5B/7B Instruct (Apache-2.0) and nomic-embed-text v1.5 (Apache-2.0).
- The existing React + Vite dashboard.

**Spec:** `docs/superpowers/specs/2026-11-25-prometheus-forge-design.md`

## Global Constraints

- **Completely free and local.** Only Apache-2.0 / MIT model weights. No API keys, accounts or paid services. The only network endpoint the engine talks to is `http://127.0.0.1:11434` (Ollama).
- **Model tags:**
  - defaults: `small = "qwen2.5-coder:1.5b"`, `large = "qwen2.5-coder:7b"`, `embed = "nomic-embed-text"`
  - override with env `PROMETHEUS_FORGE_MODELS` (JSON object)
  - never add Qwen2.5-Coder 3B (it has a research licence)
- **Everything lives on D:.**
  - `PROMETHEUS_FORGE_HOME` defaults to `<repo>/forge_home/`, which is gitignored because it holds the owner's personal projects
  - the generated-project runtime venv is `<forge_home>/runtime-venv`
- **No new Python dependencies for the engine.** Generated projects run in the separate runtime venv (pytest, fastapi, httpx, uvicorn, numpy, scikit-learn), which `forge-setup` creates.
- **Sandbox.** Children never run commands they wrote. Only these fixed harness commands run, with `cwd` = the task project folder:
  - pytest
  - py_compile
  - the entry-point smoke start
  - `node --check`
  - node for hidden JS tests
- **Paths.** Nothing is written outside the task folder. Every model-provided path goes through `safe_path`.
- **Tests never call a real model.** They use `FakeLLM`. Live tests carry `@pytest.mark.live` and are skipped unless `FORGE_LIVE=1`.
- **Personal tasks never go to the public site.** `export-dashboard --forge` exports practice results and the Creator's learning curve only. Task transcripts are exported only with `--include-tasks`.
- **Commits:** many small commits, and **no AI co-author or attribution trailer** in commit messages.
- **Files and messages:** LF line endings, UTF-8. Every JSON written with `allow_nan=False` through `jsonutil.jsonable`.

## Review Focus

1. **Malformed model output.** Paths like `../x`, `C:\x`, `/etc/x`, or empty paths are rejected and nothing is written outside the folder; unclosed fences are ignored. *Test: Task 1.*
2. **Generated code that hangs or spawns children.** A server that never exits, or an infinite loop, has its whole process tree killed at the timeout, and the task still finishes with a score. *Test: Task 2.*
3. **Ollama not running, or a model missing.** The user sees a one-line message naming the fix (`ollama serve` / `ollama pull <tag>`) instead of a traceback, and `serve` shows it. *Tests: Tasks 1 and 5.*
4. **A Creator with 0–2 experiences, identical scores, or NaN features.** It returns `DEFAULT_PLAN` or finite predictions, never NaN. *Test: Task 6.*
5. **Two tasks submitted at once to `serve`.** They queue and run one at a time (one GPU), and both finish. *Test: Task 8.*

---

### Task 1: Foundations: config, model client, file blocks, safe paths

**Files:**
- Create: `engine/prometheus/forge/__init__.py`, `forge/config.py`, `forge/llm.py`, `forge/fileblocks.py`
- Modify: `.gitignore` (add `/forge_home/`)
- Test: `engine/tests/forge/test_llm.py`, `engine/tests/forge/test_fileblocks.py`, `engine/tests/forge/__init__.py`

**Interfaces:**
- Produces:
  - `config.forge_home() -> Path`
  - `config.models() -> dict[str, str]` (keys `small`, `large`, `embed`)
  - `config.runtime_python() -> Path`
- Produces `llm.LLM` (a Protocol):
  - `complete(system: str, messages: list[dict], model: str, temperature: float, max_tokens: int = 2048) -> str`
  - `embed(text: str, model: str) -> np.ndarray` (float32, 1-D)
- Produces `llm.OllamaClient(base_url="http://127.0.0.1:11434", timeout=600)`:
  - uses `/api/chat` with `stream: false` and `/api/embed`
  - `.check(required: list[str]) -> None` raises `ForgeSetupError` with a one-line fix
- Produces `llm.FakeLLM(script: Callable[[str, list[dict]], str], dim=768)`:
  - records `.calls`
  - `embed` is deterministic: a sha256-seeded normal vector
- Produces `llm.ForgeSetupError(Exception)`
- Produces from `fileblocks`:
  - `parse_files(text: str) -> dict[str, str]`, for blocks of the form `### FILE: <path>` followed by a fenced block
  - `safe_path(root: Path, rel: str) -> Path`, which raises `UnsafePath`
  - `write_files(root: Path, files: dict[str, str]) -> list[str]`, which returns the written relative paths and skips unsafe ones

- [ ] **Step 1: Write the failing tests**
  - `test_parse_files_reads_multiple_blocks`
    - input: two `### FILE:` blocks with ```python and ```html fences
    - expect: a dict with both paths and exact contents, no trailing fence
  - `test_parse_files_ignores_unclosed_fence_and_prose`
  - `test_safe_path_rejects_escape`
    - inputs: `"../x.py"`, `"..\\x.py"`, `"C:\\x.py"`, `"/etc/x"`, `""`, `"a/../../x"`
    - expect: each raises `UnsafePath`
    - also: `"src/app.py"` resolves inside root
  - `test_write_files_skips_unsafe`
    - expect: an unsafe path is not created anywhere under `tmp_path.parent`
  - `test_ollama_check_reports_fix_when_unreachable`
    - point `base_url` at an unused port
    - expect: `ForgeSetupError`, with "ollama serve" in the message
  - `test_ollama_check_reports_missing_model`
    - monkeypatch the `/api/tags` reply to `{"models": []}`
    - expect: the message contains `ollama pull qwen2.5-coder:1.5b`
  - `test_fake_llm_embed_deterministic`: same text → same vector; different text → a different one
  - `test_models_env_override`: `PROMETHEUS_FORGE_MODELS='{"small":"x"}'` → `models()["small"] == "x"`, other keys keep their defaults

- [ ] **Step 2: Run them and confirm they fail**
  - Run: `cd engine && .venv/Scripts/python -m pytest tests/forge -q`
  - Expected: FAIL with `ModuleNotFoundError: prometheus.forge`

- [ ] **Step 3: Implement the four modules to the interfaces above** (`urllib.request` only)

- [ ] **Step 4: Run them and confirm they pass**
  - Run: `.venv/Scripts/python -m pytest tests/forge -q`
  - Expected: all pass. Then run `.venv/Scripts/python -m pytest -q`. Expected: all pass (132 existing tests plus the new ones).

- [ ] **Step 5: Commit**: `git commit -m "Forge foundations: local model client, file blocks, safe paths"`

### Task 2: Sandbox: fixed commands, timeouts, process-tree kill, test parsing

**Files:**
- Create: `engine/prometheus/forge/sandbox.py`
- Test: `engine/tests/forge/test_sandbox.py`

**Interfaces:**
- Produces `RunResult(returncode: int | None, stdout: str, stderr: str, timed_out: bool, seconds: float)`:
  - outputs are truncated to 20,000 chars each
- Produces `run(args: list[str], cwd: Path, timeout: float) -> RunResult`:
  - Windows: `CREATE_NEW_PROCESS_GROUP`, and `taskkill /F /T /PID` on timeout
  - POSIX: `start_new_session`, and `killpg` on timeout
- Produces `TestReport(passed: int, failed: int, errors: int, total: int, output: str)`
- Produces `run_pytest(project: Path, python: Path, timeout=300, tests: Path | None = None) -> TestReport`:
  - runs `python -m pytest -q -p no:cacheprovider --junitxml=<tmp>/r.xml [tests]` and parses the junit XML
  - if there is no XML, reports `total=0`
- Produces `RunCheck(ok: bool, detail: str)`
- Produces `check_runs(project: Path, python: Path, node: str | None) -> RunCheck`:
  - all `.py` files compile (`py_compile`)
  - if `main.py` or `app.py` exists, it is started for 8 s; exit 0 or still running = ok, a crash = not ok
  - `.js` files pass `node --check` when node is available
  - an `index.html` must parse with `html.parser`

- [ ] **Step 1: Write the failing tests**
  - `test_run_timeout_kills_tree`
    - script: starts a child `python -c "import time; time.sleep(60)"`, then sleeps
    - `timeout=2`
    - expect: `timed_out` is true, the call returns in under 10 s, and the child pid no longer exists (checked with `os.kill(pid, 0)` / `tasklist`)
  - `test_run_pytest_counts`
    - project with 2 passing tests and 1 failing
    - expect: `passed == 2`, `failed == 1`, `total == 3`
  - `test_run_pytest_no_tests_total_zero`
  - `test_check_runs_server_that_keeps_running_is_ok`: `app.py` with `while True: sleep`
  - `test_check_runs_crash_is_not_ok`: `main.py` raises → `ok` is false, and "Traceback" is in `detail`
  - `test_check_runs_bad_js_fails_when_node_present`: skip if `shutil.which("node")` is None

- [ ] **Step 2:** Run `pytest tests/forge/test_sandbox.py -q`. Expected: FAIL (module missing).
- [ ] **Step 3:** Implement `sandbox.py`. Tests use `sys.executable` as `python`.
- [ ] **Step 4:** Run the same command. Expected: PASS. Then the full suite: green.
- [ ] **Step 5:** Commit: `"Forge sandbox: fixed harness commands with timeouts and test reports"`

### Task 3: Team plans

**Files:**
- Create: `engine/prometheus/forge/plan.py`
- Test: `engine/tests/forge/test_plan.py`

**Interfaces:**
- Produces role constants:
  - `ROLES = ("planner","architect","frontend","backend","tester","reviewer","integrator")`
  - `REQUIRED = ("planner","tester","integrator")`
  - `OPTIONAL = ("architect","frontend","backend","reviewer")`
- Produces `TEMPS = (0.2, 0.5, 0.8)`
- Produces `TeamPlan(roles: tuple[str,...], model: dict[str,str], rounds: int, debate: bool, temp: dict[str,int])`, a frozen dataclass:
  - `model` values are `"small"` or `"large"`
  - `rounds` is 0–3
  - `temp` values are indices into `TEMPS`
  - methods: `.validated()`, `.to_vector() -> np.ndarray`, `.to_dict()`, `.from_dict()`
  - `PLAN_DIM = 23`, made of:
    - 4 bits for the optional roles
    - 7 bits for large-model use (0 for absent roles)
    - 4 bits one-hot for the rounds
    - 1 bit for debate
    - 7 values for temp/2 (0 for absent roles)
- Produces `DEFAULT_PLAN`:
  - roles planner, backend, tester, reviewer, integrator
  - all models small
  - `rounds = 1`, `debate = False`
  - temps: planner 1, everyone else 0
- Produces `random_plan(rng) -> TeamPlan`
- Produces `candidate_plans(rng, n=256) -> list[TeamPlan]`: unique plans, with `DEFAULT_PLAN` always first

- [ ] **Step 1: Write the failing tests**
  - `test_required_roles_always_present`
    - `validated()` adds any missing required roles and drops unknown ones
    - roles come out in `ROLES` order
  - `test_vector_dim_and_roundtrip`
    - `len(to_vector()) == PLAN_DIM`
    - `from_dict(to_dict()) == plan` for 50 random plans
  - `test_rounds_clamped`: `rounds = 9` → 3, `-1` → 0
  - `test_candidates_unique_and_start_with_default`
  - `test_absent_role_has_no_model_bit`

- [ ] **Step 2:** Run the tests. FAIL (module missing).
- [ ] **Step 3:** Implement `plan.py`.
- [ ] **Step 4:** Run the tests. PASS. Full suite: green.
- [ ] **Step 5:** Commit: `"Forge team plans: role library, encoding, default plan"`

### Task 4: Board, roles and the team run

**Files:**
- Create: `engine/prometheus/forge/board.py`, `forge/roles.py`, `forge/team.py`
- Test: `engine/tests/forge/test_board.py`, `engine/tests/forge/test_team.py`

**Interfaces:**
- Consumes:
  - `LLM`, `parse_files`, `write_files` (Task 1)
  - `run_pytest`, `check_runs` (Task 2)
  - `TeamPlan`, `TEMPS` (Task 3)
- Produces `Issue(id: int, author: str, file: str, text: str)`
- Produces `Board`, with fields:
  - `task: str`
  - `plan_text: str`
  - `assignments: dict[str,str]` (path → role)
  - `files: dict[str,str]`
  - `tests: TestReport | None`
  - `issues: list[Issue]`
  - `log: list[dict]`, where each entry is `{round, role, kind, content}`
  - plus `.to_dict()`, and `.context(max_chars=12000) -> str`, which shows the plan, the file list and the most relevant file contents, truncated
- Produces parsing helpers in `roles`:
  - `parse_assignments(plan_text) -> dict[str,str]`, which reads lines `- <path> | <role> | <purpose>` under `## Files`
  - `parse_issues(text) -> list[tuple[str,str]]`, which reads lines `ISSUE: <file> | <problem>`
- Produces `roles.system_prompt(role: str) -> str`. Each prompt states the exact output format:
  - the planner returns a `## Plan` section and a `## Files` section
  - authors return `### FILE:` blocks
  - the reviewer returns `ISSUE:` lines, or `NO ISSUES`
- Produces `TeamResult(board: Board, run_check: RunCheck, tests: TestReport, open_issues: int, seconds: float, calls: int)`
- Produces `run_team(task: str, plan: TeamPlan, llm: LLM, project: Path, python: Path, node: str | None, on_event: Callable[[dict], None] = lambda e: None) -> TeamResult`. It runs the team in this order:
  1. The planner writes the plan.
  2. If `debate` is on, each optional role in the team critiques the plan once, and the planner revises it.
  3. Every assigned file is written by its role. Files with an unknown role, or a role not in the team, go to the integrator. One call per role covers all of that role's files.
  4. The tester writes `tests/test_*.py`, and the harness runs `run_pytest`.
  5. This review-and-fix step repeats `plan.rounds` times:
     - The reviewer raises issues from the code plus the failing tests. If the team has no reviewer, the issues are just the failing test names.
     - Each owning role rewrites its files that have issues.
     - The tests are re-run.
  6. The integrator does a final pass that adds `README.md` and an entry point if missing, then `check_runs` and a final `run_pytest` run.
  - `open_issues` is the number of issues from the last review, or the number of failing tests when the team has no reviewer.

- [ ] **Step 1: Write the failing tests** (all of them with a scripted `FakeLLM` that answers by role, detected from the system prompt)
  - `test_parse_assignments_and_issues` (exact strings)
  - `test_team_builds_passing_project`
    - script: the planner assigns `calc.py` to backend; backend writes `add(a, b)`; the tester writes a test for it; the reviewer says `NO ISSUES`
    - expect: `tests.passed == tests.total == 1`, `run_check.ok`, `open_issues == 0`, and `calc.py` exists in the project
  - `test_review_round_fixes_bug`
    - backend first writes `return a - b`, and on the fix call writes `return a + b`
    - `rounds = 1`
    - expect: the final tests pass, and the log contains `kind == "fix"`
  - `test_unassigned_files_go_to_integrator`
  - `test_debate_adds_critique_calls`: the call count with `debate = True` is greater than without
  - `test_unsafe_paths_from_model_never_written` (Review Focus 1)
  - `test_events_emitted_in_order`
    - expect: kinds go `plan` → `write` → `tests` → (`review` → `fix` → `tests`)* → `final`
  - `test_board_context_truncates`: `len(context(1000)) <= 1000`

- [ ] **Step 2:** Run `pytest tests/forge/test_board.py tests/forge/test_team.py -q`. FAIL.
- [ ] **Step 3:** Implement the three modules.
- [ ] **Step 4:** Run the same tests. PASS. Full suite: green.
- [ ] **Step 5:** Commit as two commits:
  - `"Forge board and role prompts"`
  - `"Forge team run: plan, debate, write, test, review and fix"`

### Task 5: Scoring, task store and the `forge` commands

**Files:**
- Create: `engine/prometheus/forge/scoring.py`, `forge/store.py`, `forge/service.py`
- Modify: `engine/prometheus/cli.py`
- Test: `engine/tests/forge/test_scoring.py`, `engine/tests/forge/test_store.py`, `engine/tests/forge/test_forge_cli.py`

**Interfaces:**
- Produces `score_attempt(runs_ok: bool, passed: int, total: int, open_issues: int, seconds: float, rating: int | None = None) -> float`. The formula:
  - `base = 0.35*runs + 0.45*(passed/total if total else 0) + 0.20*(1 - min(open_issues, 5)/5) - 0.05*min(seconds/1800, 1)`
  - then `rating = +1` → `0.5*base + 0.5`, `rating = -1` → `0.5*base`
  - the result is clamped to [0, 1]
- Produces `TaskRecord`: `id, created, text, plan, prediction, parts{runs_ok, passed, total, open_issues, seconds}, score, rating, creator_version, out_dir`
- Produces `TaskStore(home: Path)`:
  - `.new(text) -> TaskRecord` (id `T0001`…)
  - `.save(rec, board)`, which writes `tasks/<id>/task.json` and `board.json`
  - `.get(id)`, `.all()`, `.rate(id, +1|-1) -> TaskRecord`, which recomputes the score
  - `.project_dir(id)`
- Produces `service.run_task(text: str, store: TaskStore, llm: LLM, chooser: Callable[[str], tuple[TeamPlan, dict]], out: Path | None, on_event) -> TaskRecord`. When `out` is given, the project is copied there and must not already exist.
- CLI subcommands:
  - `forge "<task>" [--out DIR] [--plan default|random|creator]`. The default is `creator`, which falls back to `default` until Task 6 exists. It prints the team, rounds, tests and score.
  - `forge-rate <id> up|down`
  - `forge-list`
  - `forge-setup`, which:
    - checks Ollama and the models with `OllamaClient.check`
    - prints the exact install/pull commands for anything missing
    - creates the runtime venv only with `--create-runtime`

- [ ] **Step 1: Write the failing tests**
  - `test_score_bounds_and_weights`, with exact values:
    - `(True, 1, 1, 0, 0) == 1.0`
    - `(False, 0, 0, 5, 1800) == 0.0`
    - `(True, 0, 2, 0, 0) == 0.55`
    - `rating=-1` on 1.0 → 0.5
  - `test_store_ids_increment_and_roundtrip`
  - `test_rate_recomputes_score`
  - `test_forge_cli_runs_with_fake_llm`
    - monkeypatch the `OllamaClient` factory to `FakeLLM`
    - expect: the task folder has `task.json`, the project files and a printed summary
  - `test_forge_cli_setup_error_is_one_line`
    - monkeypatch `check` to raise `ForgeSetupError("start it: ollama serve")`
    - expect: exit code 2, the stderr message, and no traceback (Review Focus 3)
  - `test_out_dir_must_not_exist`

- [ ] **Step 2:** Run the tests. FAIL.
- [ ] **Step 3:** Implement the modules and the CLI.
- [ ] **Step 4:** Run the tests. PASS. Full suite: green.
- [ ] **Step 5:** Commit as two commits:
  - `"Forge scoring and task store"`
  - `"Forge CLI: forge, forge-rate, forge-list, forge-setup"`

### Task 6: The Forge Creator (a learning contextual bandit)

**Files:**
- Create: `engine/prometheus/forge/features.py`, `forge/creator.py`
- Modify: `forge/service.py` (learn after each task), `forge/store.py` (rate → learn), `cli.py` (`--plan creator` uses it)
- Test: `engine/tests/forge/test_creator.py`

**Interfaces:**
- Produces from `features`:
  - `KEYWORDS = ("web","html","page","api","server","database","cli","script","ai","model","chat","data")`
  - `TASK_DIM = 256 + 12 + 1`
  - `task_features(text, llm) -> np.ndarray`:
    - the first 256 values of the L2-normalised nomic embedding (it is Matryoshka-trained, so truncation is valid)
    - keyword flags
    - `log1p(len(text))/10`
    - NaN and inf are replaced by 0
- Produces `Experience(task_id: str, features: list[float], plan: dict, score: float)`
- Produces `ForgeCreator(k=5, hidden=64, beta=1.0, seed=0)`:
  - `.choose(features, rng, explore=True) -> tuple[TeamPlan, dict]`
    - the dict holds `{pred_mean, pred_std, ucb, version, reason}`
    - scoring: UCB = mean + beta·std over `candidate_plans(rng)` when `explore` is true, mean only when false
    - with fewer than 3 experiences it returns `DEFAULT_PLAN`, with reason "learning: default plan"
  - `.learn(experiences: list[Experience]) -> dict`
    - each ensemble member trains on a bootstrap resample: MSE on a sigmoid output, Adam 1e-3, 200 epochs, full batch
    - returns `{loss, n}`
  - `.save(dir)`, `.load(dir)`
    - checkpoints go to `<forge_home>/creator/creator_vNNN.pt` plus `index.json`
    - the version increments on every learn
- Learning wiring:
  - The service appends the experience after each task, then calls `learn` on all experiences and saves.
  - A rating rewrites that task's experience score and learns again.

- [ ] **Step 1: Write the failing tests**
  - `test_default_plan_until_three_experiences` (Review Focus 4)
  - `test_learns_which_plan_scores_higher`
    - synthetic data: two task clusters (keyword "web" vs "api"). Plans that include frontend score 0.9 on web tasks and 0.2 on api tasks; plans with backend score the reverse
    - after `learn` on 60 experiences, `choose(explore=False)` picks a frontend plan for a new web task and a backend plan for a new api task
  - `test_predictions_finite_with_identical_scores`: all scores 0.5 → finite predictions, and `pred_std` ≥ 0
  - `test_features_finite_and_dim`: `len == TASK_DIM`; empty text works
  - `test_save_load_same_choice`
  - `test_rating_triggers_relearn`: version increments after `store.rate` through the service hook

- [ ] **Step 2:** Run the tests. FAIL.
- [ ] **Step 3:** Implement the modules and the wiring.
- [ ] **Step 4:** Run the tests. PASS. Full suite: green.
- [ ] **Step 5:** Commit as two commits:
  - `"Forge Creator: ensemble bandit that learns team plans from outcomes"`
  - `"Forge: learn after every task and rating"`

### Task 7: Practice suite with hidden tests

**Files:**
- Create:
  - `engine/prometheus/forge/practice/` with one folder per task, each containing `task.md` and `hidden/` (pytest files; for web tasks also `hidden/test_logic.mjs`)
  - `engine/prometheus/forge/practice_run.py`
- Modify: `cli.py`
- Test: `engine/tests/forge/test_practice.py`

**Interfaces:**
- Consumes: `run_team`, `TaskStore`, `ForgeCreator`, `random_plan`, `DEFAULT_PLAN`
- Produces `load_suite() -> list[PracticeTask(name, kind, text, hidden_dir)]`
- Produces `hidden_score(project, task, python, node) -> dict`:
  - returns `{passed, total, rate, runs_ok}`
  - the hidden tests are copied into a temp folder outside the project before running, so the team never sees them
- Produces `run_practice(arms: list[str], seeds: list[int], llm, home, tasks: list[str] | None) -> dict`:
  - arms are `creator` (explore off), `default` and `random`
  - writes `<home>/practice/<timestamp>.json` with per-arm mean ± std of the hidden pass rate, and per-task results
  - practice runs never feed the Creator's experience (they are evaluation only)
- CLI: `forge-practice --arms creator,default,random --seeds 0,1 [--tasks a,b]`

**The suite** has 20 tasks. Each `task.md` states the exact interface below, because the hidden tests depend on it:

| Kind | Task | Interface the hidden tests use |
|---|---|---|
| script | wordcount | `wordcount.py: count_words(text)->int, top_words(text,n)->list[tuple[str,int]]` |
| script | csv_summary | `csv_summary.py: summarize(path)->dict` (min/max/mean per numeric column) |
| script | rename_by_date | `renamer.py: new_name(filename, date_iso)->str` (`YYYY-MM-DD_<name>`) |
| script | json_merge | `merge.py: deep_merge(a,b)->dict` |
| backend | todo_api | `app.py: FastAPI app`; `POST/GET/DELETE /todos` |
| backend | url_shortener | `app.py: POST /shorten {url}->{code}`; `GET /{code}` → 307 |
| backend | notes_search | `app.py: POST /notes`, `GET /notes?q=` |
| backend | temp_convert | `app.py: GET /convert?value=&from=&to=` (C/F/K) |
| ai | spam_classifier | `spam.py: train(texts, labels)->model, predict(model, texts)->list[int]` (sklearn) |
| ai | kmeans_helper | `clusters.py: cluster(points, k, seed)->list[int]` |
| ai | chatbot_wrapper | `bot.py: reply(history, client)->str` (calls `client.complete`; tests pass a fake) |
| ai | keyword_sentiment | `sentiment.py: score(text)->float in [-1,1]` |
| web | counter_page | `index.html` with `#count`, `#inc`, `#dec`; `logic.js` exports `step(n, op)` |
| web | todo_page | `index.html` with `#new`, `#add`, `#list`; `logic.js` exports `addItem(list, text)`, `removeItem(list, i)` |
| web | calculator | `index.html` with `#display`; `logic.js` exports `evaluate(expr)` (+ − × ÷, no eval) |
| web | unit_converter | `index.html` with `#value`, `#from`, `#to`, `#result`; `logic.js` exports `convert(v, from, to)` (m/km/mi) |
| app | pomodoro | `logic.js` exports `tick(state)`, `format(seconds)->"MM:SS"`; `index.html` with `#time`, `#start` |
| app | quiz | `logic.js` exports `grade(questions, answers)->{score,total}`; `index.html` with `#question` |
| app | expense_tracker | `logic.js` exports `total(items)`, `byCategory(items)`; `index.html` with `#amount`, `#category` |
| app | markdown_preview | `logic.js` exports `render(md)` (headings, bold, italics, links) |

Web and app hidden tests:
- the HTML ids are checked with Python `html.parser`
- `logic.js` is tested by `node hidden/test_logic.mjs`, which imports `../project/logic.js` (ES module); if node is missing they are marked skipped
- `logic.js` must use `export function`

- [ ] **Step 1: Write the failing tests**
  - `test_suite_has_20_tasks_4_per_kind`
  - `test_every_task_states_its_interface`: every name in the table appears in its `task.md`
  - `test_hidden_tests_pass_on_reference_solution`
    - for 5 tasks, one per kind, a reference project lives in `tests/forge/reference/<task>/`
    - expect: the hidden rate is 1.0
  - `test_hidden_tests_not_copied_into_project`
  - `test_run_practice_with_fake_llm_writes_results`
    - with the default and random arms, 2 tasks and 1 seed
    - expect: the JSON has both arms with finite means, and `experience.json` is unchanged

- [ ] **Step 2:** Run the tests. FAIL.
- [ ] **Step 3:** Write the 20 tasks, the hidden tests, the 5 reference solutions and `practice_run.py`.
- [ ] **Step 4:** Run the tests. PASS. Full suite: green.
- [ ] **Step 5:** Commit as two commits:
  - `"Forge practice suite: 20 tasks with hidden tests"`
  - `"Forge practice runner and CLI"`

### Task 8: Local server: `prometheus serve`

**Files:**
- Create: `engine/prometheus/forge/server.py`
- Modify: `cli.py`
- Test: `engine/tests/forge/test_server.py`

**Interfaces:**
- Produces `make_server(home, dashboard_dist: Path, data_dir: Path, llm_factory, port=5190) -> ThreadingHTTPServer`:
  - it binds to `127.0.0.1` only
  - it runs a single worker thread that processes a FIFO job queue
- Routes:
  - `GET /` and static files from `dashboard_dist`
  - `GET /data/...` from `data_dir`
  - `GET /api/health` → `{ok, ollama: "ok"|"<fix message>", queue: n}`
  - `POST /api/forge` with `{text}` → `{id, position}`
  - `GET /api/forge/tasks` → summaries, newest first
  - `GET /api/forge/tasks/<id>` → `{record, board, events}`, where events are live while the task runs
  - `POST /api/forge/tasks/<id>/rate` with `{rating: 1|-1}`
  - `GET /api/forge/creator` → `{version, n_experiences, history: [{task, predicted, actual}]}`
  - `GET /api/forge/practice` → the latest practice JSON
- Requests with bodies over 64 KB are rejected (413). Unknown ids return 404 as JSON.
- CLI: `serve [--port 5190]`. It builds the dashboard if `dist/` is missing (`npm run build`) and prints the URL.

- [ ] **Step 1: Write the failing tests**
  - `test_health_reports_ollama_problem` (Review Focus 3)
  - `test_two_submissions_run_one_at_a_time` (Review Focus 5)
    - the `FakeLLM` records the start and end time of each task
    - expect: the intervals don't overlap, and both records end `done`
  - `test_rate_endpoint_updates_score`
  - `test_binds_localhost_only`: `server.server_address[0] == "127.0.0.1"`
  - `test_rejects_large_body_and_unknown_id`
  - `test_serves_dashboard_index`

- [ ] **Step 2:** Run the tests. FAIL.
- [ ] **Step 3:** Implement `server.py` and the CLI command.
- [ ] **Step 4:** Run the tests. PASS. Full suite: green.
- [ ] **Step 5:** Commit: `"Forge local server: task queue, live events, ratings"`

### Task 9: Dashboard Forge pages

**Files:**
- Create: `dashboard/src/lib/forge.ts`, `dashboard/src/views/Forge.tsx`, `dashboard/src/lib/forge.test.ts`
- Modify: `router.ts` (routes `#/forge` and `#/forge/<id>`; `decodeURIComponent` wrapped in try/catch so a malformed hash falls back to the overview), `App.tsx` (nav item "Forge"), `types.ts`, `styles/app.css`
- Modify: `engine/prometheus/export.py` (`--forge <home>`: exports `forge/creator.json` and `forge/practice.json`; tasks only with `--include-tasks`)

**Interfaces:**
- Produces `forgeSource()`:
  - live mode when `/api/health` answers, otherwise static mode reading `data/forge/*.json`
  - `listTasks()`, `getTask(id)`, `submit(text)`, `rate(id, r)`, `creator()`, `practice()`
- The page shows:
  - live mode only: a task box (textarea + "Build it") with the queue position
  - the task list (status, score, team)
  - the task view:
    - the plan chosen, with the Creator's predicted score and the actual score
    - the team as chips
    - the board transcript grouped by round (plan → debate → write → tests → review → fix → final)
    - the file list with contents in a `<pre>`
    - test output
    - 👍/👎 buttons
    - live updates every 2 s while the task is running
  - "Is the Creator learning?": a predicted-vs-actual line over tasks, and practice results by arm (bar chart, mean ± std)
  - static mode explains: "Forge runs on your own machine: `prometheus serve`"
- Follows `PRODUCT.md` and the existing tokens, components and charts. No new colours outside the tokens.

- [ ] **Step 1: Write the failing tests** (vitest)
  - `forge.test.ts`:
    - `groupByRound` orders events
    - `forgeSource` falls back to static when health fails
    - `parse("#/forge/T0003")` gives `{page: "forge", id: "T0003"}`
    - `parse("#/runs/%E0")` gives `{page: "overview"}`
  - Python: `test_export_forge_excludes_tasks_by_default`

- [ ] **Step 2:** Run `npx vitest run` and `pytest tests/test_export.py -q`. FAIL.
- [ ] **Step 3:** Implement. Verify in Chrome against `prometheus serve`, with `FakeLLM` wired via the env `PROMETHEUS_FORGE_FAKE=1` for UI checks:
  - submit, live progress, rate
  - static mode
  - 375 px width with no horizontal overflow
- [ ] **Step 4:** `npx vitest run`, `npx tsc --noEmit`, and the full pytest suite. All green.
- [ ] **Step 5:** Commit as three commits:
  - `"Dashboard: Forge data source and routes"`
  - `"Dashboard: Forge pages"`
  - `"Export Forge evidence (tasks stay private)"`

### Task 10: Real setup, live check and docs (needs owner approval for downloads)

**Files:**
- Create: `docs/forge.md` (setup, usage, safety, licences, how learning works)
- Modify: `README.md` (Forge section)
- Test: `engine/tests/forge/test_live.py` (`@pytest.mark.live`)

- [ ] **Step 1: Ask the owner before each download.** State each one's size and source:
  - the Ollama installer for Windows (ollama.com), set up so models are stored on D: (`OLLAMA_MODELS=D:\ollama\models`)
  - `ollama pull qwen2.5-coder:1.5b` (~1 GB)
  - `ollama pull qwen2.5-coder:7b` (~4.7 GB)
  - `ollama pull nomic-embed-text` (~0.3 GB)
  - the runtime venv packages
- [ ] **Step 2:** Run `prometheus forge-setup --create-runtime`. Expected: "all set" with every model listed.
- [ ] **Step 3:** Write `test_live_wordcount_end_to_end`: run the real team on the `wordcount` practice task with `DEFAULT_PLAN` and assert the hidden rate is above 0. Run it with `FORGE_LIVE=1 pytest -m live`. Expected: PASS. Record the time taken.
- [ ] **Step 4:** Run a first practice pass: `forge-practice --arms default,random --seeds 0` on the 20 tasks. Record the timings and results in `docs/forge.md` honestly, including failures.
- [ ] **Step 5:** Build one real task end to end through `prometheus serve` in Chrome, and rate it. The Creator's version increments.
- [ ] **Step 6:** Commit as three commits:
  - `"Forge live check"`
  - `"Docs: Forge setup and usage"`
  - `"README: Forge"`

Then run the final whole-branch review, and merge to `main` with the owner's go-ahead.
