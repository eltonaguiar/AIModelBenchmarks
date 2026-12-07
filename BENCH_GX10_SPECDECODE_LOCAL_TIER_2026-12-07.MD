# GX10 / GB10 local tier: llama.cpp + speculative decoding vs Ollama, and what the 4B actually loses

**Date:** 2026-12-07
**Box:** NVIDIA GB10 (DGX Spark class), CUDA `sm_121`, 128 GB unified, `GGML_CUDA=ON`, `GGML_CUDA_FA=ON`
**Engines:** llama.cpp `llama-server` (systemd units :8081/:8082) and Ollama 0.x (:11434) behind LiteLLM (:4000)

This is a different measurement set from `docs/BENCH_GX10_DOMINANCE_2026-12-07.md` (which scores models on a
prompt battery). Here the question is narrower: **same weights, two engines, one alias swap — what does the
throughput actually change to, and what does the cheap model cost in skill?**

## 1. Headline: same GGUF, 2.6× apart

`local-heavy` was `qwen3-4b-instruct-2507-qt-q4km` through Ollama. It is now the quant-sweep GGUF
`qwen3-4b-q4_k_m.gguf` served by `llama-server` on :8082 with a 0.6B draft model (`--spec-type draft-simple`,
`--spec-draft-n-max 8`, `--spec-draft-p-min 0.6`).

| path | decode tok/s | note |
|---|---|---|
| Ollama, same weights, via LiteLLM | 76.2 / 77.5 / 77.4 | three consecutive runs, 220 generated tokens |
| raw `llama-bench`, no drafting | 82.3 | reference for "engine alone" |
| `llama-server` :8082, spec decode, direct | 187–207 | |
| `llama-server` :8082 via LiteLLM `local-heavy` | 188–203 | routing overhead ≈ 0 |

The win is **speculative decoding**, not the engine: llama.cpp without drafting is only ~6 % ahead of Ollama
here. Acceptance on this box is 1.00 with a mean accepted run of 8.72 tokens, which is why the gain is so
large on predictable text.

## 2. Not every workload benefits

Draft width sweep, 200 generated tokens, greedy:

| prompt shape | n-max 4 | n-max 6 | n-max 8 |
|---|---|---|---|
| prose ("list 1..120") | 155.0 | 180.6 | **205.7** |
| code (multi-function module) | 91.9 | 84.4 | **91.1** |

On code the drafter cannot guess ahead, so n-max 8 ≈ n-max 4. Keeping 8 costs nothing and helps prose a lot.

Concurrency, 4 simultaneous requests on :8082 (150 tokens each): **558 tok/s aggregate, 140 tok/s each**.
llama-server batches; Ollama's aggregate equals its single-stream figure on the same hardware, so anything
fan-out-shaped belongs on llama.cpp.

Other levers, measured, not assumed:

* **GPU offload:** `-ngl 0` = 5.2 tok/s, `-ngl 99` = 204 tok/s (~39×).
* **Flash attention:** on by default (`-fa auto`); A/B `-fa off` 169/199/202 vs on 189/205/211 — no cost.
* **KV cache dtype:** left at f16. q8_0/q4_0 exist but at 4 k context there is no memory pressure, and
  published GB10 numbers show q4_0 losing 37–92 % at 64 k–110 k context.
* **Ubatch:** default 512; published sweeps on GB10 are flat 512–2048.

## 3. What the downgrade costs: 10-task / 26-assertion coding battery

One function or class per task, prompt identical for every model, `temperature 0`, each assertion executed
against the returned code (not eyeballed).

| model | tests | tasks fully passed | decode | s / passed test |
|---|---|---|---|---|
| `qwen3-coder:30b-top6` (30B-A3B, Ollama) | **26/26** | 10/10 | 94.2 tok/s | 0.386 |
| 4B Q4_K_M + spec decode (llama.cpp) | 25/26 | 9/10 | 121.5 tok/s | 0.395 |
| 4B + arithmetic LoRAs (llama.cpp) | 22/26 | 8/10 | 105.9 tok/s | 0.348 |

* 4B's only miss: `topo_sort` — Kahn implementation counts in-degree in the wrong direction, returns `[]`.
* The LoRA-tuned 4B is **worse at code** than the untuned 4B: returns tuples from `merge_intervals`, parses
  `1h30m` as 21,601,800 s. Arithmetic adapters are not free.
* Arithmetic sanity: the base 4B answers `17 * 23` as `401` deterministically (same through Ollama); the 30B
  is correct. That is the clearest skill separator found so far — the battery is too easy to separate them
  otherwise.
* Wall-clock per passed test is nearly identical, so the 30B's accuracy edge is close to free in time terms;
  it costs 18 GB vs 2.5 GB resident.

## 4. Caveats

* Single box, single run per cell for the coding battery; repeated runs of the throughput numbers varied by
  ~±6 %.
* The 4B numbers are the quant-sweep winner; other 4B builds may land differently.
* `local-heavy` is now a 4B. The 30B coder lives on as `local-coder`; route code work there.
* Arithmetic on `local-heavy` is a known weakness, not a regression: same failure via Ollama.

## 5. Debugging battery (executed, validated by running the artifact)

Nine tasks: seven Python bugs (off-by-one search index, mutable default, swallowed exception,
integer division, LRU that does not refresh on `get`, regex that also matches closing tags,
late-binding closures) and two GitHub Actions workflows (missing `runs-on`, `needs` naming a job
that does not exist). The model gets the broken file plus the real failure text and must return the
whole corrected file; the score comes from running pytest / parsing the YAML against the rule the
runner enforces. All 9 tasks reproduce in the broken state before scoring.

| model | fixed | decode |
|---|---|---|
| `qwen3-coder:30b-top6` | **9/9** | 87.8 tok/s |
| 4B Q4_K_M + spec decode | 8/9 | 125.1 tok/s |

The 4B's miss is the regex: it hands back the file unchanged, so `</b>` still yields `/b`. This is
the first battery that separates the tiers — the generation battery had them within one assertion.

Note the tok/s inversion: long prompt + short answer makes the 4B prefill-bound, so 125 tok/s vs
the 30B's 88 (on the generation battery the same pair measured 121.5 vs 94.2).

## 6. Adjacent tooling built during this work

* `check_local_alias.py` — health probe over three backends (llama.cpp :8081 + LoRA, :8082 + alias,
  Ollama + model presence); timed every 5 min. Deliberately asserts arithmetic only on the LoRA alias.
* A job-level GitHub Actions verdict cache (SQLite): records per-attempt conclusions keyed by
  `(workflow, job, sha)` and classifies a failure as `pass` / `flaky_rerun` / `flaky_subsequent` / `failing`.
  The fail→pass-on-the-same-SHA rule is the only ground truth for flakiness; "failed once, then 10 later
  successes" is the suppression rule for noisy jobs.
* A fix to the repo's Protected Path Guard: it failed a stale PR branch on 13–14 files main had gained
  after the fork. Deletions now need a commit in the range that actually performed them; unattributed
  paths are reported but not counted (`--strict` restores the old behaviour).
