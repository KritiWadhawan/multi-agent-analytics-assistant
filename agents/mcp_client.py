"""Helper for connecting CrewAI agents to the local analytics_mcp_server
over stdio using crewai-tools' MCPServerAdapter.

Usage:
    from agents.mcp_client import mcp_tools_context

    with mcp_tools_context() as mcp_tools:
        supervisor = build_supervisor_agent(llm, mcp_tools=mcp_tools)
        ...
        crew.kickoff(...)
"""
import os
import sys

from mcp import StdioServerParameters


def get_stdio_server_params() -> StdioServerParameters:
    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    return StdioServerParameters(
        command=sys.executable,
        args=["-m", "mcp_server.server"],
        cwd=project_root,
        env=os.environ.copy(),
    )


def mcp_tools_context():
    """Returns a context manager yielding the list of MCP tools exposed by
    analytics_mcp_server, ready to hand to CrewAI Agents."""
    from crewai_tools import MCPServerAdapter

    return MCPServerAdapter(get_stdio_server_params())
