# BENCH_STRATA: Strata vs current local fleet

Generated: 2026-12-02 | Hermes Agent end-to-end benchmark | method: ai-model-benchmark skill

## Hardware
- Windows: RTX 5070 12GB, 63.7GB RAM, driver 621.40 — Strata engine cuda13 (sm_120)
  - Model A: Inkling-2-Mini-SQ-10 (10.47GB, Strata pack for 12GB cards)
  - Model B: Swift 1.5 (UkisAI fine-tune of Qwen3.8-Flash-Next) IQ2_XS (68GB) — Strata's suggested pick for this PC
  - Model C: Gyro-S TQ1_0 (58.5GB, Strata pack)
  - Model D: IQ3_XXS (75.8GB, ISTA-DASLab-recommended rung)
- Linux gx10: NVIDIA GB10 (DGX Spark) aarch64, 128GB unified — Strata engine cuda13 (sm_121)
  - Models: Qwen3.8-Flash-Next IQ3_S (83.6GB, Strata's documented DGX Spark pick), Swift IQ2_XS, Gyro-S

## Speed (end-to-end TPS: completion tokens / wall seconds, 220 max tokens, temp 0, warm-up + 3 measured)

| Model | Host | TPS mean | TPS range |
|---|---|---:|---:|
| lin_strata_swift_iq2xs | Strata | 88.6 | 70.0-98.1 |
| lin_strata_iq3s | Strata | 88.5 | 78.7-98.4 |
| ollama_qwen3-coder_30b | Ollama/vLLM | 82.9 | 79.2-85.4 |
| lin_strata_gyro | Strata | 79.9 | 72.5-83.7 |
| vllm_qwen36 | Ollama/vLLM | 76.5 | 76.3-76.9 |
| ollama_gpt-oss_20b | Ollama/vLLM | 58.1 | 57.3-58.5 |
| win_ollama_qwen3_4b | Ollama/vLLM | 158.3 | 156.8-159.4 |
| win_ollama_hermes3_8b | Ollama/vLLM | 112.4 | 111.0-113.1 |
| win_ollama_qwen3_8b | Ollama/vLLM | 96.6 | 90.2-100.5 |
| win_strata_swift_iq2xs | Strata | 56.1 | 46.4-65.3 |
| win_strata_gyro | Strata | 54.3 | 40.1-62.4 |
| win_strata_iq3xxs | Strata | 29.2 | 26.8-32.6 |
| win_strata_sq10 | Strata | 17.5 | 16.4-18.2 |

## Smarts: BROKENMERMAIDTEST (6 broken mermaid cases, mermaid@10.9.1 validation, <=3 attempts each)

| Model | Host | Solved | Attempts (mean) |
|---|---|---:|---:|
| lin_strata_iq3s | Strata | 6/6 | 1.00 |
| lin_strata_swift_iq2xs | Strata | 6/6 | 1.00 |
| lin_strata_gyro | Strata | 6/6 | 1.00 |
| lin_ollama_gpt-oss_20b | Ollama/vLLM | 6/6 | 1.33 |
| lin_ollama_qwen3-coder_30b | Ollama/vLLM | 6/6 | 1.83 |
| win_strata_sq10 | Strata | 6/6 | 1.00 |
| win_strata_swift_iq2xs | Strata | 6/6 | 1.00 |
| win_strata_gyro | Strata | 6/6 | 1.00 |
| win_strata_iq3xxs | Strata | 6/6 | 1.00 |
| win_ollama_hermes3_8b | Ollama/vLLM | 4/6 | 1.67 |
| win_ollama_qwen3_8b | Ollama/vLLM | 4/6 | 2.00 |
| win_ollama_qwen3_4b | Ollama/vLLM | 3/6 | 1.67 |

## Verdict — is Strata worth it?

- **Linux (gx10 / GB10): YES.** All three Strata models (IQ3_S, Swift IQ2_XS, Gyro-S) hit 80–89 TPS — tied with or ahead of the Ollama/vLLM baselines — and every one solved all 6 mermaid repair cases on the first attempt. Swift IQ2_XS is the fastest Strata model measured (88.6 TPS) and matches IQ3_S reliability.
- **Windows (RTX 5070 12GB): reliability-first YES.** Every Strata Windows model solved all 6 mermaid cases first-try; every Ollama Windows model failed 2–3 of 6. Cost: Strata is 3–9× slower than Ollama qwen3:4b (17.5–56.1 vs 158.3 TPS). If you need dependable structured/code output locally on this card, Strata earns its cost; for raw throughput on lenient tasks, Ollama qwen3:4b is the better deal.
- **Fallback / subagent use:** the Linux Strata models (Swift IQ2_XS at 88.6 TPS, IQ3_S at 88.5 TPS) are excellent drop-in fallbacks for cloud LLM outages — free, fast, and deterministic on structured output. On Windows, use Swift or Gyro as the fallback (both 6/6, ~55 TPS) rather than SQ-10 (17.5 TPS) unless VRAM headroom demands the small pack.

## Notes
- Local baseline rows: Ollama (llama.cpp) on Windows & gx10, vLLM Docker (Qwen3.6-35B-A3B-NVFP4) on gx10.
- Strata rows: served via `strata launch --model-path` (--access local --no-api-key --no-tui).
- Speed metric is end-to-end TPS via API on same host (loopback).
- Baseline servers were stopped before Strata runs to keep the box idle (authorized).

## Change log
- 2026-12-02 07:43 UTC — added Linux (gx10) benches: Swift IQ2_XS (88.6 TPS, mermaid 6/6) and Gyro-S (79.9 TPS, mermaid 6/6).
- 2026-12-02 07:20 UTC — added Windows IQ3_XXS bench: 29.2 TPS, mermaid 6/6 (1.0 attempts).
- 2026-12-02 06:50 UTC — added Windows benches: Swift IQ2_XS (56.1 TPS, mermaid 6/6) and Gyro-S (54.3 TPS, mermaid 6/6).
- 2026-12-02 05:30 UTC — initial page: Linux IQ3_S (88.5 TPS, 6/6), Ollama Linux/Windows baselines, vLLM Qwen36.

Other agents: feel free to add BENCH_*.MD files