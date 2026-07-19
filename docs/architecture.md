# Architecture

## Overview

```
User
  |
  v
Streamlit Chat UI (app.py)
  |
  v
CrewAI Crew (agents/crew_builder.py) — sequential, supervisor-directed pipeline
  |
  +--> Supervisor Agent (plan + classify)
  |        - function_tools/supervisor_tools.py
  |        - MCP: mcp_generate_kpi_catalog, mcp_recommend_ml_use_cases,
  |               mcp_create_data_dictionary, mcp_validate_sql
  |
  +--> Data Analyst Agent
  |        - function_tools/analyst_tools.py
  |        - MCP: mcp_profile_csv, mcp_run_duckdb_query, mcp_validate_sql,
  |               mcp_detect_data_quality_issues, mcp_generate_kpi_catalog,
  |               mcp_anomaly_detection_summary, mcp_create_data_dictionary
  |
  +--> Data Scientist Agent
  |        - function_tools/scientist_tools.py
  |        - MCP: mcp_profile_csv, mcp_detect_data_quality_issues,
  |               mcp_recommend_ml_use_cases, mcp_feature_engineering_suggestions,
  |               mcp_anomaly_detection_summary
  |
  v
Supervisor Agent (combine + validate structure)
  |
  v
Final Answer rendered in Streamlit
```

## Why a sequential pipeline instead of CrewAI's built-in hierarchical process

CrewAI ships a `Process.hierarchical` mode where an internal (or
custom) manager agent auto-delegates tasks to workers based on the task
description, at run time, with the delegation decisions largely opaque to
the caller.

This project instead uses an **explicit sequential pipeline** with four
tasks (`config/tasks.yaml`): `classify_and_plan_task` (Supervisor) ->
`analyst_task` (Data Analyst) -> `scientist_task` (Data Scientist) ->
`final_answer_task` (Supervisor). This keeps delegation deterministic and
observable, which the Streamlit activity timeline depends on — every step
in the pipeline is a known, named event rather than something the manager
LLM decided implicitly.

The Supervisor Agent still has `allow_delegation=True` and its own
`classify_user_request` / `create_agent_work_plan` tools, so it performs the
same conceptual job (understand -> classify -> plan -> delegate -> validate
-> combine) — the difference is purely in how CrewAI is wired up
underneath.

## Local MCP server: `analytics_mcp_server`

`mcp_server/server.py` exposes 10 tools (see
[mcp_tool_catalog.md](mcp_tool_catalog.md)) over stdio using the official
`mcp` Python SDK's `FastMCP`. `agents/mcp_client.py` connects to it via
`crewai_tools.MCPServerAdapter`, launching it as a subprocess of the
Streamlit app for the lifetime of a single chat turn.

All file-based MCP tools resolve paths through
`mcp_server/paths.py::resolve_sample_data_path`, which rejects:
- absolute paths
- path traversal outside `mcp_server/sample_data/`
- disallowed file extensions
- files over 50 MB

## Data flow for the demo prompt

> "Analyze the events_sample.csv file. First profile the dataset, then
> identify data quality issues, suggest dashboard KPIs, recommend ML use
> cases, suggest feature engineering ideas, and provide a final
> implementation plan."

1. Supervisor classifies the request as `mixed` and builds a work plan.
2. Data Analyst Agent calls `mcp_profile_csv`, `mcp_detect_data_quality_issues`,
   `mcp_generate_kpi_catalog`, and `generate_dashboard_layout`.
3. Data Scientist Agent calls `mcp_recommend_ml_use_cases`,
   `mcp_feature_engineering_suggestions`, and `detect_ml_data_risks`.
4. Supervisor combines both outputs, validates the structure with
   `validate_final_response_structure`, and returns the final answer.
