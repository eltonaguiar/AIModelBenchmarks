# GX10 vs the Windows local baseline — dominance check, 2026-12-07

Question: is there a model runnable on the **GX10** Linux box that beats `win_ollama_gemma3_4b` on **speed and smartness at the same time**?

## Answer: no.

    baseline    win_ollama_gemma3_4b   158.4 tok/s    smarts 98.7   Windows   6/6 runs
    best Linux  lin_strata_iq3s_32k_1205   92.3 tok/s   smarts 78.4   GX10      6/6 runs
    fastest anywhere  win_ollama_qwen3_4b 162.5 tok/s  smarts 56.7   0/6 runs

Nothing on the Linux side reaches even 83 smarts points, and nothing there matches the baseline's speed either — the best GX10 row is **58% of baseline speed and 20 points behind on smarts**. The only model faster than the baseline is `win_ollama_qwen3_4b` at 162.5 tok/s, but it solved **0 of 6** prompts (smarts 56.7), and its speed figure is from zero successful runs, so treat it as unusable rather than fast.

## The ten Linux rows

| model | tok/s | smarts | runs |
|---|---|---|---|
| lin_strata_iq3s_32k_1205 | 92.3 | 78.4 | 6/6 |
| lin_strata_iq3s_128k | 91.8 | 78.2 | 6/6 |
| lin_strata_swift_iq2xs | 88.6 | 77.3 | 6/6 |
| lin_strata_iq3s | 88.5 | 77.2 | 6/6 |
| lin_ollama_qwen3-coder_30b | 82.9 | 66.4 | 6/6 |
| lin_strata_swift_iq2xs_1205 | 82.5 | 75.4 | 6/6 |
| lin_strata_qwen4_mtp | 81.7 | 75.1 | 6/6 |
| lin_strata_gyro | 79.9 | 74.6 | 6/6 |
| lin_strata_gyro_s_1205 | 72.4 | 72.3 | 6/6 |
| lin_ollama_gpt-oss_20b | 58.1 | 62.9 | 6/6 |

## Caveats that matter

- The baseline's smarts score of **98.7** is anomalously high — no other model on either host clears 83. Before treating it as a bar to beat, confirm what the smarts column actually measures and whether the baseline's prompt set was easier.
- Older GX10 numbers from the 2026-11-11/12 session are **not directly comparable**: different hardware config (`CONTEXT_LENGTH=16384`), different prompt sets, and no smarts scores recorded.
- `win_ollama_qwen3_4b` has 0/6 successful runs; its 162.5 tok/s should not be quoted as a speed record.

## What would change this answer

A GX10 model needs to land at **>= 158.4 tok/s and >= 98.7 smarts** with 6/6 runs and the same prompt set. The Strata quantisations cluster at 72–92 tok/s, so either a smaller quant with a smarter model, or accept ~60% of the Windows speed for ~80% of the smarts.

Full data: `docs/bench_dominance_2026-12-07.json`.
