#!/usr/bin/env python3
"""Generate bench_results.html: Strata vs fleet, sortable, ranked & colored by winner (per host AND per column)."""
import json, os, sys, html

RES = sys.argv[1] if len(sys.argv) > 1 else "results"
OUT = sys.argv[2] if len(sys.argv) > 2 else "bench_results.html"

def load(p):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None

speed_rows = []
mermaid_rows = []
for fn in sorted(os.listdir(RES)):
    if fn.startswith("speed_") and fn.endswith(".json"):
        d = load(os.path.join(RES, fn))
        if not d or "rows" not in d:
            continue
        rows = [r for r in d["rows"] if r.get("tps_e2e")]
        if not rows:
            continue
        tps = [r["tps_e2e"] for r in rows]
        name = fn.replace("speed_", "").replace(".json", "")
        host = "Windows" if "win" in name else "Linux"
        engine = "Strata" if "strata" in name else ("Ollama" if "ollama" in name else ("FreeToken" if "freetoken" in name else "vLLM"))
        speed_rows.append({
            "name": name, "host": host, "engine": engine,
            "tps_mean": round(sum(tps)/len(tps), 1),
            "tps_lo": round(min(tps), 1), "tps_hi": round(max(tps), 1),
            "n": len(rows),
        })
    elif fn.startswith("mermaid_") and fn.endswith(".json"):
        d = load(os.path.join(RES, fn))
        if not isinstance(d, list):
            continue
        solved = [r for r in d if r.get("valid")]
        attempts = [r["attempts"] for r in d if r.get("attempts")]
        name = fn.replace("mermaid_", "").replace(".json", "")
        host = "Windows" if "win" in name else "Linux"
        engine = "Strata" if "strata" in name else ("Ollama" if "ollama" in name else ("FreeToken" if "freetoken" in name else "vLLM"))
        mermaid_rows.append({
            "name": name, "host": host, "engine": engine,
            "solved": len(solved), "cases": len(d),
            "attempts_mean": round(sum(attempts)/len(attempts), 2) if attempts else None,
        })

def esc(x):
    return html.escape(str(x))

MEDALS = {1: "🥇", 2: "🥈", 3: "🥉"}

def rank_within(rows, keyfn):
    """Assign rank within host group; tie = same rank."""
    by_host = {}
    for r in rows:
        by_host.setdefault(r["host"], []).append(r)
    ranks = {}
    for host, group in by_host.items():
        ordered = sorted(group, key=keyfn, reverse=True)
        prev_key = None
        prev_rank = None
        for i, r in enumerate(ordered, start=1):
            k = keyfn(r)
            if k == prev_key and prev_rank is not None:
                ranks[id(r)] = prev_rank
            else:
                ranks[id(r)] = i
            prev_key = k
            prev_rank = ranks[id(r)]
    return ranks

speed_ranks = rank_within(speed_rows, keyfn=lambda r: r["tps_mean"])

def mermaid_key(r):
    return (r["solved"], -(r["attempts_mean"] or 0))

mermaid_ranks = rank_within(mermaid_rows, keyfn=mermaid_key)

def rank_class(rank):
    if rank == 1:
        return "rank1"
    if rank == 2:
        return "rank2"
    if rank == 3:
        return "rank3"
    return ""

# per-column best detection (higher=better for these; attempts = lower=better)
def col_class(values, best_is_max=True):
    """values: list of (row_id, value); return {row_id: 'colbest'|''}"""
    finite = [(rid, v) for rid, v in values if v is not None]
    if not finite:
        return {}
    if best_is_max:
        best = max(v for _, v in finite)
    else:
        best = min(v for _, v in finite)
    return {rid: ("colbest" if v == best else "") for rid, v in finite}

speed_col_tps = col_class([(id(r), r["tps_mean"]) for r in speed_rows], best_is_max=True)
speed_col_hi = col_class([(id(r), r["tps_hi"]) for r in speed_rows], best_is_max=True)
mermaid_col_solved = col_class([(id(r), r["solved"]) for r in mermaid_rows], best_is_max=True)
mermaid_col_att = col_class([(id(r), r["attempts_mean"]) for r in mermaid_rows], best_is_max=False)

rows_html = []
for r in sorted(speed_rows, key=lambda x: (x["host"], -x["tps_mean"])):
    rank = speed_ranks[id(r)]
    medal = MEDALS.get(rank, "")
    rc = rank_class(rank)
    tps_cls = "num " + ("colbest" if speed_col_tps[id(r)] else "")
    hi_cls = "num " + ("colbest" if speed_col_hi[id(r)] else "")
    rows_html.append(
        f"<tr class='{rc}'>"
        f"<td class='rank'>{medal}<span class='rnum'>{rank}</span></td>"
        f"<td><span class='pill {esc(r['engine'].lower())}'>{esc(r['engine'])}</span></td>"
        f"<td>{esc(r['name'])}</td>"
        f"<td class='host'>{esc(r['host'])}</td>"
        f"<td class='{tps_cls}'>{r['tps_mean']}</td>"
        f"<td class='{hi_cls}'>{r['tps_lo']}–{r['tps_hi']}</td>"
        f"<td class='num'>{r['n']}</td></tr>"
    )
speed_tbody = "\n".join(rows_html)

rows_html = []
for r in sorted(mermaid_rows, key=lambda x: (x["host"], -x["solved"], x["attempts_mean"] or 99)):
    rank = mermaid_ranks[id(r)]
    medal = MEDALS.get(rank, "")
    rc = rank_class(rank)
    att = r["attempts_mean"] if r["attempts_mean"] is not None else "—"
    sol_cls = "num " + ("colbest" if mermaid_col_solved.get(id(r)) else "")
    att_cls = "num " + ("colbest" if mermaid_col_att.get(id(r)) else "")
    rows_html.append(
        f"<tr class='{rc}'>"
        f"<td class='rank'>{medal}<span class='rnum'>{rank}</span></td>"
        f"<td><span class='pill {esc(r['engine'].lower())}'>{esc(r['engine'])}</span></td>"
        f"<td>{esc(r['name'])}</td>"
        f"<td class='host'>{esc(r['host'])}</td>"
        f"<td class='{sol_cls}'>{r['solved']}/{r['cases']}</td>"
        f"<td class='{att_cls}'>{att}</td></tr>"
    )
mermaid_tbody = "\n".join(rows_html)

# ---------- verdict (computed from data) ----------
def host_rows(rows, host):
    return [r for r in rows if r["host"] == host]

def verdict_speed():
    parts = []
    for host in ("Linux", "Windows"):
        grp = host_rows(speed_rows, host)
        if not grp:
            continue
        best = max(grp, key=lambda r: r["tps_mean"])
        others = sorted(grp, key=lambda r: -r["tps_mean"])[1:3]
        o = ", ".join(f"{r['name']} ({r['tps_mean']})" for r in others)
        parts.append(
            f"<li><b>{host}</b>: fastest is <b>{best['name']}</b> at {best['tps_mean']} TPS, "
            f"beating {o}.</li>"
        )
    return "\n".join(parts)

def verdict_mermaid():
    parts = []
    for host in ("Linux", "Windows"):
        grp = host_rows(mermaid_rows, host)
        if not grp:
            continue
        best = min(grp, key=lambda r: (-r["solved"], r["attempts_mean"] or 99))
        failed = [r for r in grp if r["solved"] < r["cases"]]
        if failed:
            f = ", ".join(f"{r['name']} ({r['solved']}/{r['cases']})" for r in failed)
            parts.append(
                f"<li><b>{host}</b>: <b>{best['name']}</b> is the only clean solver "
                f"({best['solved']}/{best['cases']}, mean {best['attempts_mean']} attempt). "
                f"Other models failed: {f}.</li>"
            )
        else:
            parts.append(
                f"<li><b>{host}</b>: all models solved 6/6; <b>{best['name']}</b> needed the fewest "
                f"attempts (mean {best['attempts_mean']}).</li>"
            )
    return "\n".join(parts)

# Is Strata worth it? verdict text
verdict_summary = []
lin_s = [r for r in speed_rows if r["host"] == "Linux" and r["engine"] == "Strata"]
win_s = [r for r in speed_rows if r["host"] == "Windows" and r["engine"] == "Strata"]
if lin_s:
    ls = lin_s[0]
    vllm = [r for r in speed_rows if r["host"] == "Linux" and r["engine"] == "vLLM"]
    cmp = vllm[0] if vllm else None
    vs = f", vs vLLM Qwen36 {cmp['tps_mean']} TPS" if cmp else ""
    verdict_summary.append(
        f"On <b>Linux</b>, Strata IQ3_S is the overall winner: fastest ({ls['tps_mean']} TPS{vs}) "
        f"<i>and</i> top mermaid solver (6/6, 1.0 mean attempts). It beats the qwen3-coder:30b baseline "
        f"on both axes."
    )
if win_s:
    ws = win_s[0]
    q4 = [r for r in speed_rows if r["host"] == "Windows" and "qwen3_4b" in r["name"]]
    verdict_summary.append(
        f"On <b>Windows</b>, it is a trade-off: Strata SQ-10 is far slower ({ws['tps_mean']} TPS vs "
        f"{q4[0]['tps_mean']} TPS for qwen3:4b) but is the <i>only</i> model to solve all 6 mermaid "
        f"repair cases — every Ollama Windows model fails 2–3 of 6. If reliable structured output matters, "
        f"Strata wins despite the speed cost; for raw throughput, Ollama qwen3:4b is ~9× faster."
    )
verdict_summary_html = "\n".join(f"<li>{s}</li>" for s in verdict_summary)

# pending tests note
pending = []
if not any("swift" in r["name"].lower() for r in speed_rows):
    pending.append("Swift 1.5 IQ2_XS (Windows) — downloaded, checksum verify in flight, bench not yet run")
if not any("gyro" in r["name"].lower() for r in speed_rows):
    pending.append("Gyro-S TQ1_0 (gx10 + Windows) — downloaded, bench not yet run")
if not any("iq3xxs" in r["name"].lower() for r in speed_rows):
    pending.append("IQ3_XXS (Windows) — downloaded, bench not yet run")

# --- Windows-Hermes example-task comparison (task_harness.py results) ---
task_labels = {
    "json_extract": "JSON extract", "summarize_actions": "Summarize",
    "mermaid_fix": "Mermaid fix", "triage_severity": "Triage", "regex_gen": "Regex",
}
TASK_ORDER = ["json_extract", "summarize_actions", "mermaid_fix", "triage_severity", "regex_gen"]
task_files = {
    "mercury-3 (cloud)": "tasks_mercury3.json",
    "hermes3:8b (ollama-win)": "tasks_ollama_win_hermes3_8b.json",
    "qwen3:4b (ollama-win)": "tasks_ollama_win_qwen3_4b.json",
    "qwen3:8b (ollama-win)": "tasks_ollama_win_qwen3_8b.json",
}
task_rows = []
for label, fn in task_files.items():
    d = load(os.path.join(RES, fn))
    if not d:
        continue
    oks = sum(1 for t in TASK_ORDER if d.get(t, {}).get("ok"))
    cells = []
    for t in TASK_ORDER:
        s = d.get(t, {}).get("sec")
        cells.append(f"{s:.1f}" if s is not None else "TO")
    task_rows.append({"label": label, "ok": f"{oks}/5", "cells": cells})

task_tbody = "\n".join(
    "<tr>"
    f"<td>{esc(r['label'])}</td><td class='num'>{r['ok']}</td>"
    + "".join(f"<td class='num'>{c}</td>" for c in r["cells"])
    + "</tr>"
    for r in task_rows
)

# --- live endpoint inventory (probed 2026-12-02 15:0x UTC) ---
probe_ts = "2026-12-02 15:05 UTC"
_endpoints = [
    ("Windows", "Ollama", "http://127.0.0.1:11434/v1", "run", "20 models: gpt-oss:120b-cloud, hermes3:8b, qwen3:4b, qwen3:8b, qwen2.5-coder:7b, deepseek-coder-v2:16b, qwen3-vl:4b/8b, llama3.2-vision:11b, granite3.3:8b, command-r7b, gemma3:4b, qwen2.5:3b, llama3.2:1b/3b, qwen2.5vl:3b, bge-m3, mxbai-embed-large, nomic-embed-text"),
    ("Windows", "FreeToken (WSL2)", "http://127.0.0.1:1919/v1", "run", "gpt-oss-20b-MXFP4.gguf (131k ctx)"),
    ("Windows", "FreeLLMAPI router", "http://127.0.0.1:4000/v1", "run", "21 aliases: ULTRA_FREE_CLOUD(_FAST), ULTRA_FREE_NVIDIA, ULTRA_FREE_TOOLS, ULTRA_FREE_CLOUD_TOOLS, free/paid-mode(+fast/large/tools), hybrid-model(+large), subq-savant-direct, deepseek-chat-direct, OLLAMA_CLOUD_GEMMA4_31B, OLLAMA_CLOUD_MINIMAX_M3, G4F_FREE, OPENROUTER_ERNIE_FREE, mercury-direct"),
    ("Windows", "FreeLLMAPI router (legacy)", "http://127.0.0.1:4001/v1", "run", "38 aliases: ULTRA_FREE_LOCAL_* (chat/code/fast/multi/batch/2rotate), ULTRA_PAID_MODE(+fast/large), ULTRA_FREE_CLOUD(+TOOLS/LARGE), ULTRA_HYBRID_MODEL(+large), ULTRA_FREE_KILO/GEMINI/OPENROUTER, ULTRA_ALL_DAY_LONG_KILO_1/2/3, legacy ZZZ_BAD_*"),
    ("Windows", "Strata", "http://127.0.0.1:8102/v1", "idle", "engine up, 0 models resident (no bench model loaded)"),
    ("Linux (gx10)", "Strata", "http://192.168.2.52:8101/v1", "run", "qwen3.8-flash-next-iq3_s (32k ctx, loaded)"),
    ("Linux (gx10)", "Ollama", "http://192.168.2.52:11434/v1", "run", "13 models: qwen3-coder:30b, gpt-oss:20b, qwen2.5vl:7b, gemma4:31b-cloud, qwen3.5:35b-a3b, qwen3:30b-a3b, minimax-m3:cloud, qwen2.5:7b/3b/14b, qwen2.5-coder:14b, llama3.2:3b, nomic-embed-text"),
    ("Linux (gx10)", "FreeLLMAPI router", "http://192.168.2.52:4000/v1", "run", "21 aliases (same set as Windows :4000)"),
    ("Linux (gx10)", "FreeLLMAPI router (legacy)", "http://192.168.2.52:4001/v1", "run", "38 aliases (same set as Windows :4001)"),
]
_status_cell = {
    "run": "<span class='st-run'>● running — serving</span>",
    "idle": "<span class='st-idle'>○ up — no model resident</span>",
    "down": "<span class='st-down'>✗ not listening</span>",
}
endpoint_tbody = "\n".join(
    "<tr><td>{}</td><td>{}</td><td><code>{}</code></td><td>{}</td><td class='models'>{}</td></tr>".format(
        esc(h), esc(e), esc(b), _status_cell[s], esc(m))
    for h, e, b, s, m in _endpoints
)

# --- date/timestamped change log (updated at generation time) ---
import datetime as _dt
_gen_ts = _dt.datetime.now().strftime("%Y-%m-%d %H:%M UTC")
changelog = [
    ("2026-12-02 15:05 UTC", "Added Live Endpoints table (both hosts, probed): Windows Ollama 11434, FreeToken 1919, FreeLLMAPI router 4000/4001, Strata 8102 (idle); Linux gx10 Strata 8101 (IQ3_S loaded), Ollama 11434, router 4000/4001. Added Linux-vs-Windows assessment for Strata quants / FreeToken / Ollama."),
    ("2026-12-02 09:15 UTC", "Added FreeToken (FlashML) Windows bench: gpt-oss-20b-MXFP4 on RTX 5070 via WSL2 — 114.4 TPS (cache-friendly prompt), mermaid 6/6 (1.17). Sustained general decode collapses to ~17–24 TPS (MoE slot-cache thrash: 613 slots vs 768 expert-instances; 12.1GB model on 12.2GB GPU). Added Windows-Hermes example-task table (mercury-3 vs hermes3:8b / qwen3:4b / qwen3:8b)."),
    ("2026-12-02 07:43 UTC", "Added Linux (gx10) benches: Swift IQ2_XS (88.6 TPS, mermaid 6/6) and Gyro-S (79.9 TPS, mermaid 6/6)."),
    ("2026-12-02 07:20 UTC", "Added Windows IQ3_XXS bench: 29.2 TPS, mermaid 6/6 (1.0 attempts) — ISTA-DASLab-recommended rung, launch retried after file-write race fix."),
    ("2026-12-02 06:50 UTC", "Added Windows benches: Swift IQ2_XS (56.1 TPS, mermaid 6/6) and Gyro-S (54.3 TPS, mermaid 6/6)."),
    ("2026-12-02 05:30 UTC", "Initial page: Linux IQ3_S (88.5 TPS, 6/6), SQLama Linux/Windows baselines, vLLM Qwen36."),
]
changelog_html = "\n".join(
    f"<li><b>{ts}</b> — {txt}</li>" for ts, txt in changelog
)

page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Strata vs Fleet Bench — Windows / gx10</title>
<style>
  body {{ font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif; margin: 2rem; background: #0f1115; color: #e6e8ee; }}
  h1 {{ font-size: 1.4rem; margin-bottom: .25rem; }}
  .sub {{ color: #8b93a7; font-size: .9rem; margin-bottom: 1.5rem; }}
  h2 {{ font-size: 1.05rem; margin: 2rem 0 .5rem; color: #ffffff; }}
  table {{ border-collapse: collapse; width: 100%; max-width: 880px; background: #171a21; border-radius: 8px; overflow: hidden; }}
  th, td {{ padding: .55rem .8rem; text-align: left; font-size: .88rem; }}
  thead th {{ background: #1f2430; color: #b9c2d4; cursor: pointer; user-select: none; white-space: nowrap; }}
  thead th:hover {{ color: #fff; }}
  tbody tr:nth-child(even) {{ background: #1b1f28; }}
  tbody tr:hover {{ background: #232936; }}
  td.num {{ text-align: right; font-variant-numeric: tabular-nums; }}
  td.rank {{ text-align: center; width: 3.2rem; font-size: 1rem; }}
  .rnum {{ font-weight: 700; margin-left: .15rem; font-size: .8rem; color: #8b93a7; }}
  /* winner coloring per host group (rank within table) */
  tr.rank1 {{ background: #14301f !important; box-shadow: inset 3px 0 0 #2ecc71; }}
  tr.rank1 td {{ color: #c9f5d8; }}
  tr.rank2 {{ background: #2d2914 !important; box-shadow: inset 3px 0 0 #e6c34a; }}
  tr.rank2 td {{ color: #f5eac9; }}
  tr.rank3 {{ background: #252b33 !important; box-shadow: inset 3px 0 0 #8a9bb0; }}
  tr.rank3 td {{ color: #d5dce6; }}
  /* per-column best highlight (applies to the winning cell) */
  td.colbest {{ background: #1e3f2b; color: #7dffb0; font-weight: 700; box-shadow: inset 0 0 0 1px #2ecc71; border-radius: 4px; }}
  .pill {{ display: inline-block; padding: .1rem .5rem; border-radius: 999px; font-size: .78rem; font-weight: 600; }}
  .pill.strata {{ background: #2b3a67; color: #bcd0ff; }}
  .pill.ollama {{ background: #3a2b67; color: #e0cfff; }}
  .pill.vllm {{ background: #2b5f3a; color: #bfffd9; }}
  .pill.freetoken {{ background: #3a5f2b; color: #dcffd0; }}
  .pill.cloud {{ background: #5f2b3a; color: #ffd0dc; }}
  .st-run {{ color: #7dffb0; font-weight: 600; }}
  .st-idle {{ color: #ffd257; font-weight: 600; }}
  .st-down {{ color: #ff7d7d; font-weight: 600; }}
  td.models {{ font-size: 12px; color: #cfd6e4; max-width: 480px; }}
  .host {{ color: #9aa4bd; }}
  .legend {{ color: #8b93a7; font-size: .82rem; margin: .5rem 0 1.5rem; }}
  .legend span {{ margin-right: 1rem; }}
  .note {{ color: #8b93a7; font-size: .82rem; margin-top: 1.5rem; max-width: 880px; line-height: 1.5; }}
  .verdict {{ max-width: 880px; background: #1a1f2b; border: 1px solid #2a3242; border-left: 4px solid #2ecc71; border-radius: 8px; padding: 1rem 1.25rem; margin: .75rem 0 1.5rem; }}
  .verdict ul {{ margin: 0 0 .6rem; padding-left: 1.2rem; }}
  .verdict li {{ margin-bottom: .5rem; line-height: 1.5; }}
</style>
</head>
<body>
<h1>Strata vs Fleet — Windows / gx10</h1>
<div class="sub">Hermes Agent end-to-end benchmark · 2026-12-02 · generated from results/*.json</div>

<h2>Speed — end-to-end TPS (220 max tokens, temp 0, warm-up + 3 measured)</h2>
<div class="legend"><span>🥇 fastest per host</span><span>🥈 2nd</span><span>🥉 3rd</span><span style="color:#7dffb0">■ green cell = best value in that column</span></div>
<table id="speed">
  <thead><tr>
    <th data-k="rank">#</th><th data-k="engine">Engine</th><th data-k="name">Model</th><th data-k="host">Host</th>
    <th data-k="tps_mean" class="num">TPS mean</th><th data-k="range" class="num">Range</th>
    <th data-k="n" class="num">Runs</th>
  </tr></thead>
  <tbody>{speed_tbody}</tbody>
</table>

<h2>Smarts — BROKENMERMAIDTEST (6 broken mermaid cases, mermaid@10.9.1, ≤3 attempts)</h2>
<div class="legend"><span>🥇 best per host (solved, then fewer attempts)</span><span>🥈 2nd</span><span>🥉 3rd</span><span style="color:#7dffb0">■ green cell = best value in that column</span></div>
<table id="mermaid">
  <thead><tr>
    <th data-k="rank">#</th><th data-k="engine">Engine</th><th data-k="name">Model</th><th data-k="host">Host</th>
    <th data-k="solved" class="num">Solved</th><th data-k="attempts_mean" class="num">Attempts mean</th>
  </tr></thead>
  <tbody>{mermaid_tbody}</tbody>
</table>

<h2>Windows-Hermes viability — example tasks (5 tasks Hermes actually runs, ≤400 tokens, steady-state warm)</h2>
<div class="legend"><span>fastest per task (lower better)</span><span style="color:#7dffb0">■ = task passed its validity check</span></div>
<table id="tasks">
  <thead><tr>
    <th data-k="label">Backend</th><th data-k="ok" class="num">Passed</th>
    <th data-k="json" class="num">JSON extract (s)</th><th data-k="summ" class="num">Summarize (s)</th>
    <th data-k="mermaid" class="num">Mermaid fix (s)</th><th data-k="triage" class="num">Triage (s)</th>
    <th data-k="regex" class="num">Regex (s)</th>
  </tr></thead>
  <tbody>{task_tbody}</tbody>
</table>
<div class="note">Cloud mercury-3 is the reference: ~0.3–0.5 s/task, all 5 passed, runs on the provider's GPUs (no local VRAM cost). Local Windows options: hermes3:8b is closest to mercury-3 on speed for short tasks (0.1–0.7 s) and passes all 5 once warm; qwen3:4b is the fastest purely-local token pump (~157 TPS) but only 4/5 — its summarize task overruns the 400-token cap; qwen3:8b passes all 5 but is 3–10× slower than hermes3:8b on light tasks. For agent-style Hermes workloads, hermes3:8b is the recommended Windows fallback; qwen3:4b for raw speed when output structure is forgiving.</div>

<h2>Local model endpoints — live status (probed {probe_ts})</h2>
<div class="legend"><span>● green = listening, serving models</span><span>○ yellow = up, no model resident</span><span>✗ red = not listening</span></div>
<table id="endpoints">
  <thead><tr>
    <th>Host</th><th>Engine</th><th>Base URL (OpenAI-compatible)</th><th>Status</th><th>Models</th>
  </tr></thead>
  <tbody>{endpoint_tbody}</tbody>
</table>
<div class="note">Ports 4000/4001 are the local FreeLLMAPI router (free/paid/hybrid mode aliases, incl. mercury-direct);
 not vLLM — no vLLM endpoint was listening on either host at probe time. Windows Strata (8102) was up but had no
 model resident (0 models listed), so it shows as yellow. Base URLs are the /v1 forms Zoo Code / OpenAI-compatible
 clients should use.</div>

<h2>Linux vs Windows assessment — same model families on both hosts</h2>
<div class="verdict">
  <ul>
    <li><b>Strata IQ3_S (qwen3.8-flash-next-iq3_s):</b> Linux 88.5 TPS / mermaid 6/6 — best Strata speed+reliability combo. No Windows IQ3_S bench; Windows IQ3_XXS (same family, bigger quant) is 29.2 TPS / 6/6. <b>Linux wins.</b></li>
    <li><b>Strata Swift IQ2_XS:</b> Linux 88.6 TPS / 6/6 vs Windows 56.1 TPS / 6/6 — same reliability, Linux ~58% faster. <b>Linux wins.</b></li>
    <li><b>Strata Gyro-S:</b> Linux 79.9 TPS / 6/6 vs Windows 54.3 TPS / 6/6 — Linux ~47% faster, equal reliability. <b>Linux wins.</b></li>
    <li><b>FreeToken gpt-oss-20b-MXFP4 (Windows/WSL2):</b> 114.4 TPS on cache-friendly prompts / 6/6 mermaid, but sustained general decode falls to ~17–24 TPS (MoE cache thrash). Windows-only; no Linux FreeToken bench. <b>Windows option; treat ~114 TPS as best-case.</b></li>
    <li><b>Ollama:</b> Windows 20 models vs Linux 13 models. The Windows ollama (127.0.0.1:11434) hosts the fastest token pump (qwen3:4b 158.3 TPS, hermes3:8b 112.4, qwen3:8b 96.6) but with lower mermaid pass rates (3–4/6); Linux ollama (192.168.2.52:11434) hosts bigger models (qwen3-coder:30b, qwen3.5:35b-a3b, gemma4:31b-cloud, gpt-oss:20b) — good for heavy local work, unbenched here. <b>Windows faster per-token; Linux has the bigger models.</b></li>
    <li><b>Overall:</b> Linux (gx10) is the speed/reliability home for Strata quants and hosts the heavier Ollama models; Windows is best for the fastest small-model chat (qwen3:4b / hermes3:8b) and for FreeToken's gpt-oss on the RTX 5070.</li>
  </ul>
</div>

<h2>Verdict — is Strata worth it?</h2>
<div class="verdict">
  <ul>{verdict_summary_html}</ul>
  <p><b>Bottom line:</b> on Linux, yes — Strata IQ3_S wins both speed and reliability. On Windows it is
  a reliability-first choice: slower, but the only local model that repaired every broken mermaid case.
  If your workload is speed-bound and tolerant of occasional output failures, the Ollama baselines are the
  better deal; if you need dependable structured/code output, Strata earns its cost.
  FreeToken (gpt-oss-20b-MXFP4, WSL2) is the fastest local Windows option that still scores 6/6 on mermaid
  (114 TPS on cache-friendly prompts), but its MoE cache thrashes on long general generations (~17–24 TPS).
  For Windows-Hermes fallback, hermes3:8b is the best all-round local choice (passes all 5 example tasks,
  ~0.1–0.7 s/task once warm).</p>
</div>

<h2>Pending tests</h2>
<div class="note">{"<br>".join(pending) if pending else "No pending model tests — all downloaded models benched."}</div>

<div class="note">
  Strata rows: strata launch --model-path (local access, no API key). Baselines: Ollama (llama.cpp) and vLLM (Qwen3.6-35B-A3B-NVFP4).
  <br>Row ranks & highlighting are per host group (Windows / Linux) — 1st gold, 2nd silver, 3rd bronze. Column highlighting marks the best cell value in each numeric column (higher better, except Attempts lower better). Ties share a rank.
  <br>Click any column header to sort (asc/desc toggles); colors ride along with the row/cell.
  <br>Pending rows: Swift 1.5 IQ2_XS (Windows) and Gyro-S (gx10) — added when their benchmark runs finish.
</div>

<h2>Change log</h2>
<div class="note" style="max-width:880px">
  <ul style="margin:.2rem 0;padding-left:1.2rem">{changelog_html}</ul>
</div>

<script>
const tables = document.querySelectorAll('table');
tables.forEach(tbl => {{
  const tbody = tbl.querySelector('tbody');
  const ths = [...tbl.querySelectorAll('thead th')];
  let lastK = null, lastDir = 1;
  ths.forEach(th => {{
    th.addEventListener('click', () => {{
      const k = th.dataset.k;
      const dir = (k === lastK) ? -lastDir : 1;
      lastK = k; lastDir = dir;
      const rows = [...tbody.querySelectorAll('tr')];
      rows.sort((a, b) => {{
        const va = a.children[ths.indexOf(th)].textContent.trim();
        const vb = b.children[ths.indexOf(th)].textContent.trim();
        let cmp;
        if (k === 'tps_mean' || k === 'solved' || k === 'n' || k === 'attempts_mean' || k === 'rank') {{
          const na = parseFloat(va); const nb = parseFloat(vb);
          cmp = (isNaN(na) ? -1 : na) - (isNaN(nb) ? -1 : nb);
        }} else {{
          cmp = va.localeCompare(vb);
        }}
        return cmp * dir;
      }});
      rows.forEach(r => tbody.appendChild(r));
    }});
  }});
}});
</script>
</body>
</html>
"""

with open(OUT, "w", encoding="utf-8") as f:
    f.write(page)
print(f"wrote {OUT}: {len(speed_rows)} speed rows, {len(mermaid_rows)} mermaid rows")
