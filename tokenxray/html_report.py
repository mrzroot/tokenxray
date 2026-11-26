"""Self-contained interactive HTML report generator for tokenxray."""

from __future__ import annotations

import html
import json
from typing import Any, Dict


def render_html_report(report: Dict[str, Any], title: str = "tokenxray Context Report") -> str:
    payload = json.dumps(report, ensure_ascii=False)
    safe_title = html.escape(title)
    return f"""<!DOCTYPE html>
<html lang="en" data-theme="dark">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{safe_title}</title>
  <style>
    :root {{ --bg:#0e1117; --card:#161b24; --border:#2a3140; --text:#edf2f7; --muted:#9aa5b5; --accent:#38bdf8; --ok:#34d399; --warn:#fbbf24; --bad:#f87171; }}
    body {{ margin:0; font-family:system-ui,-apple-system,sans-serif; background:var(--bg); color:var(--text); padding:24px; line-height:1.5; }}
    .wrap {{ max-width:980px; margin:0 auto; }}
    .grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(190px,1fr)); gap:12px; margin:18px 0; }}
    .card {{ background:var(--card); border:1px solid var(--border); border-radius:12px; padding:14px; }}
    .k {{ color:var(--muted); font-size:.82rem; }}
    .v {{ font-size:1.5rem; font-weight:700; margin-top:4px; }}
    .bar {{ height:18px; background:#232a38; border-radius:999px; overflow:hidden; display:flex; margin:12px 0; }}
    .seg {{ height:100%; }}
    table {{ width:100%; border-collapse:collapse; margin-top:12px; font-size:.88rem; }}
    th, td {{ border-bottom:1px solid var(--border); padding:8px; text-align:left; }}
    code {{ background:#222836; padding:2px 6px; border-radius:6px; }}
  </style>
</head>
<body>
  <div class="wrap">
    <h1>{safe_title}</h1>
    <div id="app"></div>
  </div>
  <script>
    const R = {payload};
    const colors = {{
      system:"#a78bfa", tool_schemas:"#60a5fa", file_reads:"#38bdf8",
      tool_outputs:"#fbbf24", assistant_code:"#34d399", assistant_prose:"#818cf8", user_prompts:"#f472b6"
    }};
    const app = document.getElementById("app");
    const total = Math.max(1, R.total_tokens);
    const segs = Object.entries(R.by_category).map(([k,v]) =>
      `<div class="seg" title="${{k}}: ${{v}}" style="width:${{(v/total*100).toFixed(2)}}%;background:${{colors[k]||'#888'}}"></div>`
    ).join("");
    app.innerHTML = `
      <div class="grid">
        <div class="card"><div class="k">Total Tokens</div><div class="v">${{R.total_tokens.toLocaleString()}}</div></div>
        <div class="card"><div class="k">Window Usage</div><div class="v">${{R.utilization_pct}}%</div></div>
        <div class="card"><div class="k">Wasted Tokens</div><div class="v">${{R.waste.total_wasted_tokens.toLocaleString()}}</div></div>
        <div class="card"><div class="k">Context Rot</div><div class="v">${{R.context_rot.status.toUpperCase()}} (${{R.context_rot.score}})</div></div>
      </div>
      <div class="card">
        <div class="k">Category Spend</div>
        <div class="bar">${{segs}}</div>
        <div>${{Object.entries(R.by_category).map(([k,v]) => `<span style="margin-right:12px;font-size:.82rem"><b style="color:${{colors[k]}}">&#9632;</b> ${{k}}: ${{v}}</span>`).join("")}}</div>
      </div>
      <div class="card" style="margin-top:14px">
        <div class="k">Turn Timeline</div>
        <table><thead><tr><th>#</th><th>Role</th><th>Category</th><th>Tokens</th><th>Cumulative</th><th>% Window</th><th>Notes</th></tr></thead>
        <tbody>${{R.timeline.map(t => `<tr><td>${{t.turn}}</td><td>${{t.role}}</td><td><code>${{t.category}}</code></td><td>${{t.tokens}}</td><td>${{t.cumulative_tokens}}</td><td>${{t.utilization_pct}}%</td><td>${{t.is_error ? "ERR " : ""}}${{t.path || t.tool || ""}}</td></tr>`).join("")}}</tbody></table>
      </div>`;
  </script>
</body>
</html>
"""
