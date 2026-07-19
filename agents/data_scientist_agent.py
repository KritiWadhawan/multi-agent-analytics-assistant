"""Data Scientist Agent: ML problem framing, feature engineering, risk
detection, evaluation metrics, and pipeline planning."""
from crewai import Agent

from agents.config_loader import load_yaml
from function_tools.scientist_tools import get_crewai_tools as get_scientist_function_tools

# MCP tools the Data Scientist is allowed to call directly (per the MCP tool catalog).
SCIENTIST_MCP_TOOL_NAMES = {
    "mcp_profile_csv",
    "mcp_detect_data_quality_issues",
    "mcp_recommend_ml_use_cases",
    "mcp_feature_engineering_suggestions",
    "mcp_anomaly_detection_summary",
}


def build_data_scientist_agent(llm, mcp_tools: list | None = None) -> Agent:
    cfg = load_yaml("agents.yaml")["data_scientist_agent"]
    mcp_tools = mcp_tools or []
    selected_mcp_tools = [t for t in mcp_tools if getattr(t, "name", "") in SCIENTIST_MCP_TOOL_NAMES]

    return Agent(
        role=cfg["role"],
        goal=cfg["goal"],
        backstory=cfg["backstory"],
        allow_delegation=cfg.get("allow_delegation", False),
        verbose=cfg.get("verbose", True),
        tools=get_scientist_function_tools() + selected_mcp_tools,
        llm=llm,
    )
