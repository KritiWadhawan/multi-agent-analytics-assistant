"""Data Analyst Agent: dataset profiling, KPIs, SQL safety, dashboards."""
from crewai import Agent

from agents.config_loader import load_yaml
from function_tools.analyst_tools import get_crewai_tools as get_analyst_function_tools

# MCP tools the Data Analyst is allowed to call directly (per the MCP tool catalog).
ANALYST_MCP_TOOL_NAMES = {
    "mcp_profile_csv",
    "mcp_run_duckdb_query",
    "mcp_validate_sql",
    "mcp_detect_data_quality_issues",
    "mcp_generate_kpi_catalog",
    "mcp_anomaly_detection_summary",
    "mcp_create_data_dictionary",
}


def build_data_analyst_agent(llm, mcp_tools: list | None = None) -> Agent:
    cfg = load_yaml("agents.yaml")["data_analyst_agent"]
    mcp_tools = mcp_tools or []
    selected_mcp_tools = [t for t in mcp_tools if getattr(t, "name", "") in ANALYST_MCP_TOOL_NAMES]

    return Agent(
        role=cfg["role"],
        goal=cfg["goal"],
        backstory=cfg["backstory"],
        allow_delegation=cfg.get("allow_delegation", False),
        verbose=cfg.get("verbose", True),
        tools=get_analyst_function_tools() + selected_mcp_tools,
        llm=llm,
    )
