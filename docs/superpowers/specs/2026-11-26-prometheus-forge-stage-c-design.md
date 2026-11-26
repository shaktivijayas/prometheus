# PROMETHEUS Forge, Stage C: children that learn from their own successful work

Date: 2026-11-26. Builds on `2026-11-25-prometheus-forge-design.md`.

## Intent

Forge's ceiling is the models, not the harness. Across the first real tasks, the 1.5B children ignored structural instructions: the tester wrote Jest tests or invented imports, and the frontend put page code into `logic.js`. The 7B model follows instructions better, but it is slow on a 4 GB GPU. Stage C makes the small, fast children better at the jobs Forge gives them by fine-tuning them on the team's own successful work. The jump has to be shown on the practice suite against the untuned children. Without that evidence, it doesn't count.

## Goals

- Record every child call (system prompt, message, reply, model, role, kind) so a successful attempt can become training data.
- A **training set** of about 60 tasks in practice-suite format (task text plus hidden tests). Same five kinds, about 12 each, and **disjoint from the 20 practice tasks**.
- **Harvest:** the team attempts each training task several times, with mixed plans, using the small model and the 7B model. Keep only attempts whose hidden tests all pass. From a kept attempt, keep each child call that contributed: every planner, frontend, backend, architect, tester and integrator reply, plus reviewer replies that did not raise a false alarm.
- **Your real tasks over time:** at every retrain, add real tasks whose own tests all passed, or that you rated 👍. Tasks rated 👎 are never used.
- **Tune:** QLoRA (4-bit base plus LoRA adapter) on `Qwen2.5-Coder-1.5B-Instruct`, trained on the GPU on this laptop.
- **Serve:** merge the adapter, convert it to GGUF, and register it in Ollama as `forge-coder:1.5b-tN` (N = tuning round).
- **The Creator decides when to use it:** add `tuned` as a third model option per role, next to `small` and `large`. The Creator learns per role whether the tuned child is worth it. This keeps the anti-goal: choices come from a network that learns, not a fixed switch.
- **Measure:** run the practice suite with the default team on small vs tuned (2 seeds, 20 tasks each, 40 builds per arm) and report hidden-test pass rate, mean ± std, per kind. Claim improvement only if the gap exceeds the spread across seeds.

## Non-goals

- Tuning the 7B model (it doesn't fit for training on 4 GB).
- Tuning the embedding model or the Creator's own network (the Creator already learns by its own method).
- Training on the practice suite, in any form.

## Anti-goals (failure even if it "works")

- **Practice tasks leaking into training data.** That inflates the result. Guard: the harvest refuses any task whose name or text matches a practice task, and a test asserts the two sets are disjoint.
- **Training on attempts that didn't pass.** That teaches the mistakes.
- **Solutions written by Claude or any API model.** The children learn only from children. Claude may write training *tasks and hidden tests*, as with the practice suite, but never solutions.
- **Any paid service or API key.** Downloads are free and open-licensed.
- **A tuned model that is worse but used anyway.** The Creator can learn to avoid it. The default team keeps `small` until the practice suite shows the tuned model is better.

## Constraints

- **Hardware:** RTX 3050 with 4 GB VRAM, 16 GB RAM, C: nearly full. Everything (weights, caches, temp, adapters, GGUFs) lives on D:.
- **Memory pressure:** long runs have been killed twice. Every long job (harvest, training) checkpoints and resumes, like the practice suite now does.
- **Downloads (~6 GB, all on D:):**
  - GPU PyTorch (CUDA build), about 2.5 GB
  - `transformers`, `peft`, `bitsandbytes`, `accelerate`, `datasets`
  - `Qwen/Qwen2.5-Coder-1.5B-Instruct` weights (Apache-2.0), about 3 GB
  - llama.cpp's converter (`convert_hf_to_gguf.py`) plus the `gguf` package (MIT)
  - The training environment is a separate venv on D:, so the engine's CPU torch stays untouched.
- **Time:** a harvest of about 60 tasks × 3 attempts at 4–5 minutes each is roughly 12–15 hours. It runs in resumable chunks. Training 1.5B QLoRA on a few hundred examples takes about 1–2 hours.

## Approaches considered

1. **Your real tasks only.** Most honest, but there's too little data: one test has ever passed. Months away.
2. **A separate training set with keep-only-what-passes harvesting, plus your real tasks over time.** **Chosen.** Reliable success signal, ready in days, and it grows toward your real work.
3. **Tasks and tests written by the 7B model.** Scales, but wrong tests mean training on wrong code, and the result is harder to trust.
4. **Public datasets (MBPP, HumanEval).** Qwen has likely seen them already. Little gain, and not the team's own work.

## How it works

```
training tasks ──► team attempts (k plans, small + 7B) ──► hidden tests ──► keep passing attempts
real tasks (passed or 👍) ───────────────────────────────────────────────┘          │
                                                                                      ▼
                                       transcripts ──► examples.jsonl ──► QLoRA on 1.5B ──► merge ──► GGUF ──► Ollama
                                                                                                         │
   practice suite: default team small vs tuned (2 seeds) ◄─────────────────────────────────────────────┘
   Creator: per-role model option small | tuned | large, learned from outcomes
```

## Parts

- **Transcript recording:** `_Team.ask` appends `{role, kind, model, system, user, reply}` to the board, and the task store saves it beside `board.json`. It stays private like the rest of a task, and the dashboard export never includes it.
- **Training suite:** `forge/training/` uses the same layout as `forge/practice/` (`suite.json`, `<name>/task.md`, `<name>/hidden/`, a reference solution for checking the tests). Tests check that every hidden test passes on its reference solution and fails on an empty project, and that no task overlaps the practice suite.
- **Harvest command:** `prometheus forge-harvest --attempts 3 --resume`. It runs each training task with varied plans (default, random, small vs large), scores hidden tests, and appends kept calls to `forge_home/tuning/examples.jsonl`, de-duplicated. It saves progress after each attempt.
- **Tune command:** `prometheus forge-tune`. Using the training venv, it trains QLoRA on `examples.jsonl` plus eligible real tasks, holds out 10% of the examples to watch the loss, merges, converts to GGUF and runs `ollama create`. It records the model tag, example count and loss in `forge_home/tuning/rounds.json`.
- **Creator integration:** `MODELS = ("small", "tuned", "large")`. The `tuned` tag resolves to the latest tuning round, and `tuned` falls back to `small` when there is no tuning round yet. The plan vector grows by one flag per role, so the Creator's network is rebuilt and retrained from the experience log (plans are stored as dicts, so their vectors can be recomputed).
- **Evaluation:** `forge-practice` gains an arm, `default-tuned` (the default team with every small role switched to `tuned`). Results go into `docs/forge.md` under the first live results.

## Defaults I chose (check these)

- **One shared adapter for all roles,** rather than one per role. Too little data per role otherwise, and one GGUF to serve.
- **LoRA settings:** rank 16, alpha 32, dropout 0.05, on all attention and MLP projections. 2 epochs, learning rate 2e-4, sequences up to 4096 tokens (longer ones dropped), batch size 1 with gradient accumulation 8.
- **3 attempts per training task.** For tasks where nothing passes, one extra 7B attempt.
- **Training set mix:** about 12 tasks per kind (scripts, APIs, AI helpers, web pages, apps). Web tasks lean on `logic.js` + `forge_web`, because that is where the children failed most.
- **Real tasks join training at the next retrain** once they pass or get a 👍. Retrain only when there are at least 50 new examples.

- **Chat format:** train in Qwen's own chat template (system, then user, then assistant), with the loss on the assistant reply only, which is exactly how Forge calls the model.
- **Serving template:** the tuned model's Ollama Modelfile copies the template and stop tokens from `ollama show qwen2.5-coder:1.5b --modelfile`, so it is prompted the same way as the base model.
- **Real tasks before recording started (T0001–T0009) are not used,** because their prompts were never saved. Only tasks run after transcript recording lands are eligible.

## Left to the builder

The exact training-task texts, the file layout of the training venv, and the GGUF quantisation level (`q8_0` by default; `q4_K_M` if speed matters more).
