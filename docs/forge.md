# PROMETHEUS Forge

You give Forge a task in plain words, for example "build me a pomodoro timer page". The **Creator** reads the task and decides which team should build it:

- which roles to staff (planner, architect, frontend, backend, tester, reviewer, integrator)
- whether each role uses the small or the large model
- how hot each role runs
- whether the plan is argued over before anyone writes code
- how many review-and-fix rounds the team gets

The team then writes the project on a shared board. The tester writes tests and the harness runs them. The reviewer files issues, the owners of the code fix them, and the cycle repeats. The integrator finishes the job.

The Creator is **our own neural network** (a small ensemble in PyTorch). It is not Claude or any API. It learns from every finished task: did the code run, did the tests pass, and your 👍/👎. Everything runs on your own machine, for free.

## Setup (Windows, everything on D:)

1. **Install Ollama** (MIT) from [ollama.com](https://ollama.com/download).
   - Keep models off C: by setting a user variable before the first pull: `OLLAMA_MODELS=D:\ollama\models`.
   - The installer can go elsewhere too: `OllamaSetup.exe /DIR="D:\Ollama"`.
2. **Pull the models.** All three are Apache-2.0.

   ```
   ollama pull qwen2.5-coder:1.5b     # ~1 GB, small children (fast, runs on a 4 GB GPU)
   ollama pull qwen2.5-coder:7b       # ~4.7 GB, large children (slower, partly on CPU)
   ollama pull nomic-embed-text       # ~0.3 GB, how the Creator reads a task
   ```

   Do **not** swap in `qwen2.5-coder:3b`: it is under a research licence, not Apache-2.0.
3. **Create the runtime venv and check everything:**

   ```
   prometheus forge-setup --create-runtime
   ```

   This creates `forge_home/runtime-venv`, the Python that generated projects run in. It has pytest, fastapi, httpx, uvicorn, numpy and scikit-learn, kept apart from the engine's own venv. The command ends with `all set: ...` when Ollama answers and every model is present.

Other models can be chosen with `PROMETHEUS_FORGE_MODELS='{"small": "...", "large": "...", "embed": "..."}'`. Check each model's licence first. Forge keeps its data in `forge_home/` in the repo by default; set `PROMETHEUS_FORGE_HOME` to move it. That folder is gitignored.

## Using it

| What | Command |
|---|---|
| Build something | `prometheus forge "build me a ..." --out D:/Projects/<name>` |
| Rate it (the Creator learns from this) | `prometheus forge-rate T0001 up` or `down` |
| List your tasks | `prometheus forge-list` |
| Dashboard with a task box, live progress and ratings | `prometheus serve`, then open http://127.0.0.1:5190 |
| Measure the Creator on the practice suite | `prometheus forge-practice --arms creator,default,random --seeds 0,1` |

`prometheus serve` listens on 127.0.0.1 only and runs one task at a time. Each task page shows:

- the team the Creator picked, and why
- every step of how they built it: the plan, the argument, each round of review and fixes
- the files, with a viewer
- the final test output
- 👍/👎 buttons

To try the pages without models, run `PROMETHEUS_FORGE_FAKE=1 prometheus serve` for a scripted demo team.

**Your tasks stay private.** The public GitHub Pages site only shows learning results: the Creator's predicted-vs-actual curve and practice scores, never your task text or code. `export-dashboard --forge forge_home` exports those results. Task text and code are added only if you pass `--include-tasks` on purpose.

## How the Creator learns

- **Reading the task:** an embedding of the task text from `nomic-embed-text`, plus keyword flags (web, api, ml, test...) and the task's length.
- **Choosing a team:** it scores 256 candidate team plans and picks the best by *predicted score + uncertainty*. Trying plans it is unsure about is how it explores. For its first 3 tasks it uses a sensible default team, because it has nothing to learn from yet.
- **Scoring an attempt:**
  - 0.35 × the code runs
  - \+ 0.45 × the test pass rate
  - \+ 0.20 × few open review issues
  - − a small time penalty

  Your 👍 pulls the score halfway to 1; 👎 halves it.
- **Learning:** after every task and every rating it retrains on all its experience (`forge_home/creator/experience.json`) and saves a new version (`creator_vNNN.pt`).
- **Proof, not vibes:** the practice suite is 20 small tasks (scripts, APIs, AI helpers, web pages, apps) with **hidden** tests the team never sees. It compares the Creator's teams against a fixed default team and random teams. Practice runs never feed back into the Creator, so the evidence stays clean.

## Safety

**Generated code runs on your machine.** Forge limits what can happen:

- Children never run commands they wrote themselves. The harness only runs fixed commands: compile checks, the project's tests through pytest, a short start of `main.py`/`app.py`, `node --check`, and parsing `index.html`.
- Everything runs inside the task's own folder, with time limits. When a limit is hit, the whole process tree is killed.
- File paths from the models are checked. Absolute paths, drive letters and `..` are refused, so nothing is written outside the task folder.
- The server binds to 127.0.0.1, so other machines cannot reach it.

On Windows this is light isolation, not a sandbox. The generated code itself can still do anything a Python program can when its tests run. Read what it built before you use it for anything important. A container sandbox (Docker or WSL) is a possible later add-on.

## Licences

Ollama is MIT. Qwen2.5-Coder 1.5B and 7B Instruct are Apache-2.0, and so is nomic-embed-text. The runtime packages are MIT or BSD. Nothing is paid, and nothing needs an API key.

## First live results

Practice suite (20 tasks, 5 kinds, hidden tests), seed 0, 2026-11-26. Hidden-test pass rate, mean ± std over tasks:

| Arm | Pass rate |
|---|---|
| creator | 0.508 ± 0.389 (n=20) |
| default | 0.575 ± 0.363 (n=20) |
| random | 0.533 ± 0.433 (n=20) |

With one seed and spreads this wide, the three arms are not distinguishable yet.

## Stage C results (2026-11-29)

**Training data.** 471 examples, all harvested from the separate 60-task training set (none from real tasks yet), kept only from attempts whose hidden tests passed. By role: tester 134, integrator 109, reviewer 83, planner 78, frontend 41, backend 22, architect 4. By writer: 325 from the 7B model, 146 from the 1.5B model. 352 fit the 2048-token cap (317 train, 35 eval).

**Tuning.** QLoRA (r=16) on Qwen2.5-Coder-1.5B-Instruct, 2 epochs, 80 steps, about 31 minutes on the 4 GB RTX 3050. Eval loss 0.173 after epoch 1 and 0.177 after epoch 2, while train loss fell to 0.07: epoch 2 mostly memorised. Registered as `forge-coder:1.5b-t1` (GGUF Q8_0).

**Measurement.** Practice suite, arms `default` (every role on the base 1.5B) and `default-tuned` (every role on the tuned 1.5B), seeds 0 and 1, 40 builds per arm.

| Kind | default | default-tuned |
|---|---|---|
| script | 0.563 ± 0.363 | 0.688 ± 0.428 |
| backend | 0.000 ± 0.000 | 0.250 ± 0.250 |
| ai | 0.438 ± 0.390 | 0.188 ± 0.242 |
| web | 0.750 ± 0.250 | 0.625 ± 0.217 |
| app | 0.875 ± 0.217 | 0.875 ± 0.217 |
| **all** | **0.525 ± 0.413** (n=40) | **0.525 ± 0.386** (n=40) |

Per-seed means: default 0.533 / 0.517, default-tuned 0.500 / 0.550. Task by task (mean over seeds), the tuned team was better on 5 tasks, worse on 4 and the same on 11. The biggest moves were `kmeans_helper` 1.0 → 0.0 (both seeds), and `todo_api` and `url_shortener` 0.0 → 0.5.

**Verdict: no gain in pass rate.** The gap is 0.000, well inside the spread across seeds and tasks. The per-kind differences rest on 8 builds each and are not evidence either way. So the default team stays on `small`, as the design requires.

**One real difference: speed.** The tuned team finished a build in 24.9 s on average against 61.6 s, about 2.5× faster in every kind. That happened even though the tuned GGUF is Q8_0 and the base is Q4_K_M, so it is slower per token. The likely cause is shorter, more to-the-point replies, but that is not measured yet. It also ran more projects without errors (37 of 40 against 34 of 40).


## What's next

- **Stage C, round 2:** more harvested examples and real tasks, 1 epoch instead of 2, and a check of why `kmeans_helper` regressed. Then let the Creator pick `tuned` per role from outcomes, since it is equally good and much faster.
