"""Supervisor Agent: understands the request, delegates, validates, and
combines specialist output into one final answer."""
from crewai import Agent

from agents.config_loader import load_yaml
from function_tools.supervisor_tools import get_crewai_tools as get_supervisor_function_tools

# MCP tools the Supervisor is allowed to call directly (per the MCP tool catalog).
SUPERVISOR_MCP_TOOL_NAMES = {
    "mcp_generate_kpi_catalog",
    "mcp_recommend_ml_use_cases",
    "mcp_create_data_dictionary",
    "mcp_generate_report_markdown",
    "mcp_validate_sql",
}


def build_supervisor_agent(llm, mcp_tools: list | None = None) -> Agent:
    cfg = load_yaml("agents.yaml")["supervisor_agent"]
    mcp_tools = mcp_tools or []
    selected_mcp_tools = [t for t in mcp_tools if getattr(t, "name", "") in SUPERVISOR_MCP_TOOL_NAMES]

    return Agent(
        role=cfg["role"],
        goal=cfg["goal"],
        backstory=cfg["backstory"],
        allow_delegation=cfg.get("allow_delegation", True),
        verbose=cfg.get("verbose", True),
        tools=get_supervisor_function_tools() + selected_mcp_tools,
        llm=llm,
    )
