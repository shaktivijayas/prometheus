# PROMETHEUS Forge: a trained Creator that staffs and leads a team of local coding AIs

Status: draft for approval · 2026-11-25

## Intent

The owner gives PROMETHEUS a software task ("build me a to-do web app", "write a script that renames my photos by date"). The Creator works out which roles the task needs, creates a specialist child for each (planner, frontend, backend, tester, reviewer and so on), and the children build it together. They review and argue with each other, then fix what they find. The owner gets a working project folder.

**Why:** mainly personal use, for building the owner's own projects. The second goal is evidence that a Creator we train ourselves really learns to lead a team better over time. That evidence is shown in the existing lab dashboard.

This is the stage after the core. The core showed that a Creator trained with RL can learn to design better children in a toy world. Forge keeps that idea (we train the Creator, children have identity and lineage, results are measured honestly) and applies it to real software tasks.

## Goals

1. **Useful from day one.** It ships with sensible default team plans, so the first task already produces something.
2. **The Creator is ours and is trained by use.** Every finished task becomes a training example, and the Creator gets better at staffing the owner's kind of projects.
3. **Completely free, forever.** It uses only open-source software and Apache-2.0 or MIT licensed model weights, runs locally, and needs no account, API key, subscription or network once set up.
4. **Long-term.** Model files are stored on D: and pinned by version, and nothing depends on a service that could change its terms or disappear. If a better free model appears later, swapping it in is a configuration change.
5. **Honest evidence.** A fixed practice suite of small tasks with hidden tests measures, every so often, whether the Creator is improving. The dashboard shows it the same way the core does.

## Non-goals (this stage)

- Retraining the children's models. That is **stage C**, planned next: the Creator fine-tunes children on their own successful work.
- Matching big paid models. Small local models are weaker, so large projects get built in pieces.
- Running on other people's machines or as a hosted service.
- Children that browse the web or install arbitrary software.

## Anti-goals (failure even if it "works")

- Any paid service, API key, or hidden network dependency.
- A Creator that is a fixed script dressed up as learning. Its choices must come from a network whose weights change with experience, measured against a fixed-default control.
- Generated code that can damage the owner's files outside the task folder.
- Claims of improvement that come from noise. Results are judged on the practice suite with repeated runs, as in the core.

## Constraints (measured on the owner's laptop)

- **Hardware:** RTX 3050 Laptop GPU with 4 GB VRAM, 16 GB RAM, i5-11400H (6 cores / 12 threads). The C: drive is full, so everything lives on D: (models, venv, temp, caches).
- **Models:**
  - A 1.5B coding model runs fully on the GPU and is fast.
  - A 7B model at 4-bit fits only partly in VRAM and is several times slower.
  - Expect a task to take 5–20 minutes.
- **Licences:** only Apache-2.0 / MIT weights. Qwen2.5-Coder 1.5B and 7B Instruct are Apache-2.0. Note that Qwen2.5-Coder **3B is not**: it is under a research licence. The builder checks each model's licence file before adding it.
- **Runtime:** Ollama (MIT) serving models on localhost.

## Approaches considered

- **A. Learn while you use it** (*chosen*)
  - The team does the work with default plans from day one. The Creator picks the team plan for each task and learns from every outcome: code runs, tests pass, and the owner's 👍/👎.
  - Useful immediately, and it improves on the owner's own projects.
- **B. Train first on a benchmark, then use.** Cleaner evidence, but days of compute before it is useful, and the benchmark may not match the owner's projects. Its useful half is kept here as the practice suite.
- **C. The parent also retrains the children** (fine-tunes the models on successful work). This is the truest form of "the parent trains the child", but it is slow on 4 GB of VRAM. It is the planned next stage, built on A.

The owner chose A, with C later.

## Project types (my call; the owner wants a broad mix)

The owner wants AI-related projects, websites and apps, with no fixed stack. Defaults are chosen for what small local models write reliably and what can be tested automatically:

| Kind | Default stack | How it's checked |
|---|---|---|
| Websites, web UIs | plain HTML/CSS/JS. React + Vite only when the task asks for it | page loads; JS logic tests; headless browser check if a free one is available |
| Backends, APIs | Python + FastAPI (MIT) | API tests with pytest |
| AI projects | Python: scikit-learn / numpy (BSD) for classic ML; local LLM features by calling the same Ollama server (chatbots, summarisers, RAG over local files) | pytest on functions; a smoke run |
| Scripts, tools, CLIs | Python | pytest |
| Apps | web apps (above) that run in the browser; desktop via the same web stack | as websites |

Native mobile apps are out of scope for this stage, because they can't be built or tested on this laptop for free with small models. The task text can always name a different stack, and the planner follows it.

The practice suite mixes all five kinds in about equal parts, so the evidence covers what the owner actually builds.

## How it works

```
Owner gives a task ──► Creator reads it, chooses a TEAM PLAN ──► children build it in a task folder
        ▲                                                         │
        │                                                         ▼
 Creator learns from the outcome  ◄── score: runs? tests pass? reviewer findings fixed? owner's 👍/👎, time taken
```

### The children

A child is one role played by one local model, with its own instructions, memory of the conversation, and identity. Its identity follows the core's naming and lineage style, and it is recorded in the registry.

Role library:

| Role | Job |
|---|---|
| planner | breaks the task into files and steps and writes the plan |
| architect | picks the structure, file layout and interfaces |
| frontend | HTML/CSS/JS and UI code |
| backend | server, data and logic code |
| tester | writes tests from the plan and runs them |
| reviewer | reads the code and test results and raises concrete problems |
| integrator | merges the pieces and makes the whole thing run |

Children talk through a shared, structured **board**: the plan, files, test results and review comments. They don't hold free-form chat. Arguing is a review round: the reviewer and tester raise problems, the authors answer and fix them, and the round repeats.

### The Creator's decision (the team plan)

For each task the Creator chooses:

1. which roles to create (a subset of the library; planner, tester and integrator are always present)
2. which model each role uses (small/fast or large/slow)
3. how many review-and-fix rounds to run (0–3)
4. whether children may push back on the plan (a debate step before coding)
5. the "temperature" (creativity) per role, from a few discrete levels

**Inputs it sees:**
- an embedding of the task text, from a small Apache/MIT embedding model run locally
- simple task features: length, and keywords such as web, api, cli, data, game
- the outcomes of similar past tasks

**How it learns (my call).** Tasks are expensive (minutes each), so the Creator learns as a *contextual bandit*:
- A small neural network predicts the score of each possible team plan for this task.
- It picks the best plan, with an exploration bonus for plans it is unsure about.
- After each task it is updated on what actually happened.

This learns from tens of tasks, not thousands, which a slow laptop needs. It is still a network we train, from experience alone.

The core's PPO learner is not reused here. PPO needs far more episodes than this setting can give.

### Scoring an attempt

Every task is scored 0–1, combining:
- does the project run (it starts, imports, or builds without errors)
- the share of tests passing:
  - in personal use, the tests the tester child wrote
  - in the practice suite, **hidden tests the team never sees**
- the reviewer's unresolved problems at the end
- the owner's 👍/👎 when given, which weighs heavily
- a small penalty for time taken

Practice-suite scores use only the hidden tests, so evidence never depends on the team grading itself.

### Practice suite (the evidence)

About 20 small tasks with hidden tests. Most are Python (functions, CLI tools, a small web API). A few are simple web pages, checked by parsing and by running their JS logic in a headless browser if one is available for free; otherwise they are checked with static tests.

It runs periodically and compares two arms, each repeated across seeds:
- the trained Creator against **fixed default plans** (the control)
- the trained Creator against **random plans**

### Safety

- Generated code runs only inside its own task folder on D:, through subprocesses with time limits.
- Children never run shell commands they wrote themselves. Only fixed commands from the harness run: run the tests, start the app briefly.
- Before Forge first runs code, the owner is told that generated code executes locally, and the docs say so.
- Process isolation is light on Windows. A stronger sandbox (a Docker or WSL container) is an optional later add-on.

### How the owner uses it

- `prometheus forge "build me a ..." --out D:/Projects/<name>` produces the project folder plus a short report: team, rounds, tests, time.
- `prometheus forge-rate <task> up|down` gives feedback, which the Creator learns from.
- `prometheus serve` runs the lab dashboard **locally** with new pages:
  - a task list
  - each task's team, its board, and the full argue-and-fix transcript
  - the Creator's plan choices over time
  - practice-suite progress
  - a box to submit a task and buttons to rate it
- The public GitHub Pages site keeps showing recorded results only.

### Data kept

Each task gets a folder `forge/tasks/<id>/` with the task text, the team plan, the board history, the final files, test output, score and rating. The Creator's experience log and checkpoints are kept like the core's `checkpoints/`.

## What stays the same

The repo, the engine package, the dashboard, the commit style, verified-results discipline, and the rule that the Creator is our own trained network. The core's grid-world experiments stay as they are.

## Left to the builder

- Prompt wording for each role.
- The board's exact file format.
- The embedding model choice (Apache/MIT, small).
- Ollama setup steps.
- The practice tasks' contents.
- The plan-feature encoding.
- Dashboard page layouts, following PRODUCT.md and the existing tokens.

## Stage C (next, not now)

Using the task history, the Creator fine-tunes children's small models (LoRA on the 1.5B model) on their own successful work. It is then measured on the practice suite against the un-tuned children.
