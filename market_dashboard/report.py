from __future__ import annotations
from pathlib import Path
from datetime import datetime
import pandas as pd

def ensure_reports_dir() -> Path:
    p = Path("reports")
    p.mkdir(parents=True, exist_ok=True)
    return p

def save_chart_html(fig, filename: str) -> str:
    reports = ensure_reports_dir()
    path = reports / filename
    fig.write_html(str(path), include_plotlyjs="cdn")
    return str(path)

def generate_markdown_report(
    title: str,
    summary_kpis: dict,
    chart_paths: list[str],
    tables: dict[str, pd.DataFrame],
) -> str:
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    lines = []
    lines.append(f"# {title}")
    lines.append(f"_Generated: {ts}_\n")

    lines.append("## Summary KPIs")
    if summary_kpis:
        for k, v in summary_kpis.items():
            lines.append(f"- **{k}**: {v}")
    else:
        lines.append("- (no kpis)")
    lines.append("")

    if chart_paths:
        lines.append("## Charts")
        for p in chart_paths:
            lines.append(f"- {p}")
        lines.append("")

    if tables:
        lines.append("## Tables")
        for name, df in tables.items():
            lines.append(f"### {name}")
            lines.append(df.tail(20).to_markdown())
            lines.append("")
    return "\n".join(lines)

def write_report(filename: str, markdown: str) -> str:
    reports = ensure_reports_dir()
    path = reports / filename
    path.write_text(markdown, encoding="utf-8")
    return str(path)
