"""Export a run's results to human-readable files.

    python -m vantage.export <run_id> [--out exports]

Writes three artifacts you can read or share without querying SQLite by hand:
  exports/run-<id>.json   — full structured dump (run meta + summary + every transcript)
  exports/run-<id>.md     — a readable Markdown transcript report (renders on GitHub)
  exports/run-<id>.html   — a browsable run viewer: per-segment breakdown + collapsible
                            transcripts, so a human can observe patterns and drill in

Read-only; safe to run any time after a run completes. Scoring (conversion/churn/failure modes)
is the week-2 judge; for now the payload is the transcripts, ended-reasons, and per-segment
structural patterns.
"""
from __future__ import annotations

import argparse
import asyncio
import json
from collections import Counter
from html import escape
from pathlib import Path

from sqlalchemy import select

from .db.models import Agent, Conversation, Persona, PersonaSetRow, Run
from .db.session import Session


async def _load(run_id: str) -> dict:
    async with Session() as s:
        run = await s.get(Run, run_id)
        if run is None:
            raise SystemExit(f"run {run_id} not found in the database")
        agent = await s.get(Agent, run.agent_id)
        pset = await s.get(PersonaSetRow, run.persona_set_id)
        personas = {
            p.id: p
            for p in (
                await s.execute(select(Persona).where(Persona.persona_set_id == run.persona_set_id))
            ).scalars()
        }
        convs = list(
            (
                await s.execute(
                    select(Conversation).where(Conversation.run_id == run_id)
                    .order_by(Conversation.created_at)
                )
            ).scalars()
        )

    conversations = []
    for c in convs:
        p = personas.get(c.persona_id)
        sample = (p.sample_json if p else {}) or {}
        conversations.append(
            {
                "persona_label": p.label if p else "?",
                "segment": sample.get("segment", "?"),
                "status": c.status,
                "ended_reason": c.ended_reason,
                "turn_count": c.turn_count,
                "transcript": c.transcript_json or [],
            }
        )

    return {
        "run": {
            "id": run.id,
            "created_at": str(run.created_at),
            "agent": agent.name if agent else "?",
            "adapter": agent.adapter if agent else "?",
            "persona_set": pset.name if pset else "?",
            "persona_set_version": pset.version if pset else "?",
            "n_conversations": run.n_conversations,
            "status": run.status,
            "cost_usd": float(run.cost_usd),
            "partial": bool((run.config_json or {}).get("partial", False)),
            "baseline_run_id": run.baseline_run_id,
        },
        "summary": {
            "completed": sum(1 for c in conversations if c["status"] == "complete"),
            "statuses": dict(Counter(c["status"] for c in conversations)),
            "ended_reasons": dict(Counter(c["ended_reason"] or "unfinished" for c in conversations)),
        },
        "conversations": conversations,
    }


def _to_markdown(data: dict) -> str:
    r, summ, convs = data["run"], data["summary"], data["conversations"]
    out: list[str] = []
    out.append(f"# Vantage run — `{r['id']}`\n")
    out.append(
        f"- **Agent:** {r['agent']} (`{r['adapter']}`)  \n"
        f"- **Persona set:** {r['persona_set']} `{r['persona_set_version']}`  \n"
        f"- **Conversations:** {r['n_conversations']}  ·  **Status:** {r['status']}"
        f"{'  ·  ⚠️ PARTIAL' if r['partial'] else ''}  \n"
        f"- **Cost:** ${r['cost_usd']:.4f}  ·  **Created:** {r['created_at']}\n"
    )
    out.append("## Summary\n")
    out.append(f"- Completed: **{summ['completed']} / {r['n_conversations']}**")
    out.append(f"- Ended reasons: {summ['ended_reasons']}")
    out.append(f"- Statuses: {summ['statuses']}\n")
    out.append("## Conversations\n")
    for i, c in enumerate(convs, 1):
        badge = "⚠️ " if c["status"] != "complete" else ""
        out.append(
            f"### {i}. {c['segment']} — {badge}{c['ended_reason'] or c['status']} "
            f"({c['turn_count']} turns)\n"
        )
        out.append(f"*persona: `{c['persona_label']}`*\n")
        for turn in c["transcript"]:
            who = "**Customer**" if turn["role"] == "persona" else "**Agent**"
            out.append(f"> {who}: {turn['content']}\n")
        out.append("")
    return "\n".join(out)


# ── HTML run viewer ─────────────────────────────────────────────────────────

# ended_reason -> (human label, css color class). end_conversation is a *natural* end — whether
# the goal was resolved or the customer gave up is the week-2 judge's call; the viewer says so.
_REASON = {
    "end_conversation": ("natural end", "green"),
    "max_turns": ("hit turn limit", "amber"),
    "agent_error": ("agent error", "coral"),
    "persona_error": ("persona error", "coral"),
    "unfinished": ("unfinished", "gray"),
}
_REASON_ORDER = ["end_conversation", "max_turns", "agent_error", "persona_error", "unfinished"]

_HTML_CSS = """
:root{--bg:#faf9f5;--card:#fff;--text:#1a1a17;--text-2:#5f5e5a;--border:#d3d1c7;
--purple:#534AB7;--purple-t:#3C3489;--coral:#993C1D;--coral-f:#FAECE7;
--green:#3B6D11;--green-f:#EAF3DE;--amber:#854F0B;--amber-f:#FAEEDA;--gray:#5F5E5A;}
@media(prefers-color-scheme:dark){:root{--bg:#1a1a17;--card:#242420;--text:#e8e6dc;--text-2:#9c9a92;
--border:#444441;--purple:#AFA9EC;--purple-t:#CECBF6;--coral:#F0997B;--coral-f:#3a2016;
--green:#C0DD97;--green-f:#233208;--amber:#FAC775;--amber-f:#3a2a0a;--gray:#B4B2A9;}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);
font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;line-height:1.55;font-size:15px}
.wrap{max-width:900px;margin:0 auto;padding:36px 22px 64px}
h1{font-size:22px;margin:0 0 2px}.sub{color:var(--text-2);font-size:13px;margin:0 0 4px;font-family:ui-monospace,Menlo,monospace}
.meta{color:var(--text-2);font-size:14px;border-bottom:1px solid var(--border);padding-bottom:14px;margin-bottom:18px}
.meta b{color:var(--text)}
h2{font-size:18px;margin:30px 0 10px}
.chips{display:flex;flex-wrap:wrap;gap:8px;margin:6px 0 4px}
.chip{font-size:12.5px;border:1px solid var(--border);border-radius:999px;padding:3px 11px;color:var(--text-2)}
.chip b{color:var(--text)}
.legend{font-size:12.5px;color:var(--text-2);margin:6px 0 0}
.dot{display:inline-block;width:9px;height:9px;border-radius:2px;margin:0 4px 0 10px;vertical-align:baseline}
.warn{background:var(--amber-f);border:1px solid var(--amber);color:var(--amber);border-radius:8px;padding:8px 12px;font-size:13.5px;margin:10px 0}
table{border-collapse:collapse;width:100%;font-size:14px;margin:6px 0 8px}
th,td{text-align:left;border-bottom:1px solid var(--border);padding:8px 10px;vertical-align:middle}
th{color:var(--text-2);font-weight:600;font-size:12.5px}
.bar{display:inline-flex;width:170px;height:11px;border-radius:6px;overflow:hidden;border:1px solid var(--border);vertical-align:middle}
.seg{display:block;height:100%}
.seg-green{background:var(--green)}.seg-amber{background:var(--amber)}.seg-coral{background:var(--coral)}.seg-gray{background:var(--gray)}
.seg-green.dot{background:var(--green)}.seg-amber.dot{background:var(--amber)}.seg-coral.dot{background:var(--coral)}.seg-gray.dot{background:var(--gray)}
.seghead{font-size:15px;font-weight:600;margin:24px 0 6px;border-top:1px solid var(--border);padding-top:16px}
.seghead .n{color:var(--text-2);font-weight:400;font-size:13px}
details{background:var(--card);border:1px solid var(--border);border-radius:9px;margin:7px 0;overflow:hidden}
summary{cursor:pointer;padding:9px 13px;font-size:13.5px;list-style:none}
summary::-webkit-details-marker{display:none}
summary::before{content:"▸";color:var(--text-2);margin-right:8px}
details[open] summary::before{content:"▾"}
summary .r{color:var(--text-2)}
.tr{padding:8px 14px 8px 14px;border-top:1px solid var(--border)}
.tr .who{display:block;font-size:11px;font-weight:700;letter-spacing:.04em;text-transform:uppercase;margin-bottom:2px}
.tr.cust{border-left:3px solid var(--purple)}.tr.cust .who{color:var(--purple-t)}
.tr.agent{border-left:3px solid var(--coral);background:var(--coral-f)}.tr.agent .who{color:var(--coral)}
.foot{color:var(--text-2);font-size:13px;border-top:1px solid var(--border);padding-top:14px;margin-top:30px}
@media print{body{background:#fff}details{break-inside:avoid}details:not([open]) summary::before{content:"▾"}details>*{display:revert!important}}
"""


def _bar(reasons: Counter, total: int) -> str:
    parts = []
    for r in _REASON_ORDER:
        n = reasons.get(r, 0)
        if not n:
            continue
        pct = 100.0 * n / total
        label, color = _REASON[r]
        parts.append(
            f'<span class="seg seg-{color}" style="width:{pct:.1f}%" '
            f'title="{escape(label)}: {n}"></span>'
        )
    return f'<span class="bar">{"".join(parts)}</span>'


def _to_html(data: dict) -> str:
    r, summ, convs = data["run"], data["summary"], data["conversations"]

    by_seg: dict[str, list[tuple[int, dict]]] = {}
    for i, c in enumerate(convs, 1):
        by_seg.setdefault(c["segment"], []).append((i, c))

    agg = {}
    for seg, items in by_seg.items():
        reasons: Counter = Counter((c["ended_reason"] or "unfinished") for _, c in items)
        turns = sum(c["turn_count"] for _, c in items)
        agg[seg] = {"n": len(items), "avg_turns": turns / len(items), "reasons": reasons}
    # worst-first: highest share of non-natural endings surfaces struggling segments
    order = sorted(
        by_seg,
        key=lambda s: 1 - agg[s]["reasons"].get("end_conversation", 0) / agg[s]["n"],
        reverse=True,
    )

    h: list[str] = []
    h.append("<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'>")
    h.append("<meta name='viewport' content='width=device-width,initial-scale=1'>")
    h.append(f"<title>Vantage run · {escape(r['persona_set'])}</title><style>{_HTML_CSS}</style></head><body><div class='wrap'>")
    h.append("<h1>Vantage — run report</h1>")
    h.append(f"<p class='sub'>{escape(r['id'])}</p>")
    partial = " · <b style='color:var(--amber)'>⚠ PARTIAL</b>" if r["partial"] else ""
    h.append(
        f"<p class='meta'><b>{escape(str(r['agent']))}</b> (<code>{escape(str(r['adapter']))}</code>) "
        f"· personas <b>{escape(r['persona_set'])} {escape(r['persona_set_version'])}</b> "
        f"· <b>{r['n_conversations']}</b> conversations · status <b>{escape(r['status'])}</b>{partial} "
        f"· cost <b>${r['cost_usd']:.4f}</b> · {escape(r['created_at'])}</p>"
    )

    # summary chips
    h.append("<h2>Summary</h2><div class='chips'>")
    h.append(f"<span class='chip'>completed <b>{summ['completed']}/{r['n_conversations']}</b></span>")
    for reason in _REASON_ORDER:
        n = summ["ended_reasons"].get(reason, 0)
        if n:
            label, color = _REASON[reason]
            h.append(f"<span class='chip'><span class='dot seg-{color}'></span>{escape(label)} <b>{n}</b></span>")
    h.append("</div>")
    h.append(
        "<div class='warn'>These are <b>structural</b> patterns from the raw run — not scored "
        "outcomes yet. A “natural end” may be a save <em>or</em> a churn; the week-2 judge decides "
        "which, and adds save-rate, escalation, and failure-mode by segment.</div>"
    )

    # by-segment table
    h.append("<h2>By segment <span class='legend'>(most-struggling first)</span></h2>")
    h.append("<table><tr><th>Segment</th><th>n</th><th>avg turns</th><th>how conversations ended</th></tr>")
    for seg in order:
        a = agg[seg]
        h.append(
            f"<tr><td><b>{escape(seg)}</b></td><td>{a['n']}</td><td>{a['avg_turns']:.1f}</td>"
            f"<td>{_bar(a['reasons'], a['n'])}</td></tr>"
        )
    h.append("</table>")
    h.append(
        "<p class='legend'>"
        "<span class='dot seg-green'></span>natural end"
        "<span class='dot seg-amber'></span>hit turn limit (stuck)"
        "<span class='dot seg-coral'></span>error</p>"
    )

    # transcripts grouped by segment
    h.append("<h2>Transcripts</h2>")
    for seg in order:
        h.append(f"<div class='seghead'>{escape(seg)} <span class='n'>· {agg[seg]['n']} conversations</span></div>")
        for i, c in by_seg[seg]:
            label, _ = _REASON.get(c["ended_reason"] or "unfinished", (c["ended_reason"] or "?", "gray"))
            h.append(
                f"<details><summary>#{i} · {escape(c['persona_label'])} "
                f"· <span class='r'>{escape(label)} · {c['turn_count']} turns</span></summary>"
            )
            for t in c["transcript"]:
                cust = t["role"] == "persona"
                who = "Customer" if cust else "Agent"
                cls = "cust" if cust else "agent"
                h.append(f"<div class='tr {cls}'><span class='who'>{who}</span>{escape(t['content'])}</div>")
            h.append("</details>")

    h.append(
        "<p class='foot'>Generated by <code>vantage.export</code> from week-1 run data. "
        "Scored metrics (save rate, drop-off turn, revenue-at-risk) arrive with the week-2 judge "
        "and week-3 report. Adapts to light/dark; prints to PDF via the browser.</p>"
    )
    h.append("</div></body></html>")
    return "".join(h)


async def export_run(run_id: str, out_dir: str = "exports") -> tuple[Path, Path, Path]:
    data = await _load(run_id)
    d = Path(out_dir)
    d.mkdir(parents=True, exist_ok=True)
    json_path = d / f"run-{run_id}.json"
    md_path = d / f"run-{run_id}.md"
    html_path = d / f"run-{run_id}.html"
    json_path.write_text(json.dumps(data, indent=2))
    md_path.write_text(_to_markdown(data))
    html_path.write_text(_to_html(data))
    return json_path, md_path, html_path


async def _main() -> None:
    ap = argparse.ArgumentParser(description="Export a Vantage run to JSON + Markdown")
    ap.add_argument("run_id")
    ap.add_argument("--out", default="exports", help="output directory (default: exports/)")
    args = ap.parse_args()
    json_path, md_path, html_path = await export_run(args.run_id, args.out)
    print(f"Wrote:\n  {json_path}\n  {md_path}\n  {html_path}   ← open this in a browser")


if __name__ == "__main__":
    asyncio.run(_main())
