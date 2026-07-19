"""MCP Tool 10: mcp_generate_report_markdown"""
import json
from typing import Any


def _section(title: str, content: Any) -> str:
    if not content:
        body = "_No data provided._"
    elif isinstance(content, str):
        body = content
    elif isinstance(content, list):
        body = "\n".join(f"- {item if isinstance(item, str) else json.dumps(item)}" for item in content)
    else:
        body = "```json\n" + json.dumps(content, indent=2) + "\n```"
    return f"## {title}\n\n{body}\n"


def mcp_generate_report_markdown(
    dataset_summary: Any = None,
    data_quality_findings: Any = None,
    recommended_kpis: Any = None,
    ml_use_cases: Any = None,
    risks: Any = None,
    next_steps: Any = None,
) -> str:
    """Combine tool outputs into a final markdown report."""
    sections = [
        "# Analytics Report\n",
        _section("Dataset Summary", dataset_summary),
        _section("Data Quality Findings", data_quality_findings),
        _section("Recommended KPIs", recommended_kpis),
        _section("ML Use Cases", ml_use_cases),
        _section("Risks", risks),
        _section("Next Steps", next_steps),
    ]
    return "\n".join(sections)
