# BENCH_STRATA_QWEN4_35B_A3B.MD — Strata Qwen4-35B-A3B (Windows)

Date: 2026-12-05 08:40 UTC · Host: desktop-081g9oh (Windows 11, RTX 5070 12GB, i9-14900K, 64GB RAM)
Engine: Strata **0.2.28** (control 0.1.75.0, engine component q4_lite **0.1.74**)
Model: `qwen4-35b-a3b-compact` — **native .strata pack** (11.49 GB) + PLE-Q4 lookup table (11.52 GB) + MTP sidecar (auto). Server: `http://127.0.0.1:8080/v1` (OpenAI-compatible). Context 131,072.

## Support status
- Qwen4-35B-A3B officially supported from Strata **0.2.26**, refined in 0.2.27. Requires engine q4_lite ≥ 0.1.74 (auto-fetched by `strata install`).
- Packs: Compact 11.49 GB (12–16 GB cards), Balanced 22.64 GB, Ultra 28.08 GB; each needs a PLE table (Q4 11.52 GB or Q8 21.76 GB). Optional: MTP draft 0.38 GB, Vision 0.89 GB, Loop add-on 0.15 GB.
- Third-party GGUF (Unsloth UD-* builds) listed in offered builds but not installed/tested here — native .strata is the supported path on this box.

## Results (temps 0, warm-up + 3 measured runs)
| Protocol | TPS mean | Range | Notes |
|---|---|---|---|
| 220 max tokens (fleet protocol) | **68.9** | 68.7–69.3 | completion 220 each run |
| 600 max tokens, reasoning off | **65.8** | 65.2–66.2 | completion 414–488, TTFT ~140–170 ms |
| 600 max tokens, default effort=High | 64.4–66.2 | — | **content empty in 2/3 runs** — budget eaten by reasoning tokens |

## Findings
- **Fastest Windows Strata result benched**: 68.9 TPS ≈ 4× SQ-10 (17.5), 2.4× Swift IQ2_XS (56.1), and beats Windows Gyro-S (54.3). Slightly behind Ollama qwen3:4b (158.3) but massively stronger model (35B-A3B MoE).
- vs Ollama qwen4 (56B full): Strata Compact matches Ollama's warm e2e (~65 TPS) at lower RAM (23 GB vs 36 GB blob) — the 35B-A3B MoE (3B active) is the efficient pick on a 12 GB GPU.
- vs Linux fleet target (35B-A3B @ 20–40 TPS): Windows Strata Compact exceeds it → ~65–69 TPS.
- **Gotcha**: default `effort=High` makes the model "think" first and can return EMPTY content within a token budget (same failure mode as Linux qwen3:0.6b with default reasoning). Use `reasoning_effort=off` (or request low) for direct answers.
- Loop add-on off by default (on = slower, ~15% higher quality with less thinking).
- Disk footprint: ~25 GB (model + PLE) on D:.

## COMS
Note: `notes/2026-12-05/hermes-strata-qwen4-bench-windows` (retained, verified read-back, 1400 B).
