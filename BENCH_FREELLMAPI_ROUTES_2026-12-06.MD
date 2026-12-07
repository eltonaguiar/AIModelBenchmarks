# BENCH: FreeLLMAPI router — route liveness and latency (probed 2026-12-07T04:39Z)

**Scope: liveness and response latency only.** This is not a capability benchmark: one 16-token
completion at temperature 0 ("Reply with exactly: OK"). It answers the question that decides whether a
route can carry a subagent at all, and it records which backend actually answered — because the router
substitutes silently.

- Endpoint: `http://127.0.0.1:31415/v1/chat/completions` (loopback; the LAN bind is unreachable here)
- Method: sequential, one request at a time (no burst), 40 s client timeout, `max_tokens=16`, `temperature=0`
- Result: **9/12 answered**

| model id (requested) | result | latency | served by | reply |
|---|---|---|---|---|
| `auto` | OK | 1.00s | `agnes-3.0-flash` | `OK` |
| `auto:reliable` | OK | 4.58s | `agnes-3.0-flash` | `OK` |
| `auto:more` | OK | 0.61s | `agnes-3.0-flash` | `OK` |
| `auto:giant context` | OK | 1.14s | `nvidia/nemotron-3-ultra-550b-a55b` | `The user wan` |
| `qwen3.8-27b` | OK | 0.15s | `qwen/qwen3.8-27b` | `OK` |
| `deepseek-v4.1-flash-1017` | OK | 12.68s | `deepseek-v4.1-flash-1017` | `OK` |
| `gpt-6-luna` | OK | 2.27s | `gpt-6-luna` | `OK` |
| `glm-5.3-flash` | FAIL ERR | 40.00s | - | timed out |
| `claude-haiku-5.5` | OK | 2.15s | `claude-haiku-5.5` | `OK` |
| `minimax-m3.1-flash` | OK | 30.24s | `minimaxai/minimax-m3.1-flash` | `OK` |
| `gemini-3.7-flash` | FAIL 502 | 3.22s | - | {"error":{"message":"All 1 routed attempt(s) failed with ups |
| `grok-4.6` | FAIL 429 | 0.02s | - | {"error":{"message":"All models exhausted: 1 route checked ( |

## Findings that matter more than the latencies

1. **Every `auto:*` alias served the same backend: `agnes-3.0-flash`.** `auto`, `auto:reliable` and
   `auto:more` returned identically-served responses (0.6–4.6 s). Routing three subagents to three
   different `auto:*` tokens therefore puts all three on ONE model — the failure mode that looks like a
   diversified batch and behaves like a single-route batch. `auto:giant context` is the exception
   (served `nvidia/nemotron-3-ultra-550b-a55b`).
2. **Fastest usable:** `qwen3.8-27b` at 0.15 s. **Slowest that still answered:** `minimax-m3.1-flash`
   30.24 s, then `deepseek-v4.1-flash-1017` 12.68 s.
3. **Dead on this probe:** `glm-5.3-flash` (client timeout at 40 s), `gemini-3.7-flash` (502, all routed
   attempts failed), `grok-4.6` (429, route exhausted).
4. **A model in `/v1/models` is not a model that answers.** The catalogue lists 2,387 ids on this router;
   three of the twelve probed failed immediately. Probe before routing.

## Why this file exists

Subagent fleets in the 2026-12-06 session had a 34.6% delivery rate over 52 tasks, and the dominant
failure was route exhaustion (`HTTP 429 All models exhausted`). A 40-second probe per candidate costs
under a minute and prevents a whole batch from dying on a route that was never alive.
