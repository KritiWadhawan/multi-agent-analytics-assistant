# Multi-Agent Analytics Assistant

A local, open-source Multi-Agent Analytics Assistant built with **CrewAI**,
**Ollama**, **Streamlit**, local **function tools**, and a local **MCP
server** (`analytics_mcp_server`).

A Supervisor Agent classifies the user's request, delegates work to a Data
Analyst Agent and a Data Scientist Agent, and combines their output into one
structured final answer — all rendered in a Streamlit chat UI with a live
activity timeline.

## Architecture

See [docs/architecture.md](docs/architecture.md).

## Prerequisites

- Python 3.11 or 3.12 (CrewAI's dependency chain does not yet publish
  prebuilt wheels for very new Python releases such as 3.13/3.14 on Windows,
  which forces a from-source numpy build that requires a C compiler — use
  3.11/3.12 to avoid that).
- [Ollama](https://ollama.com) installed and running locally, with a model
  pulled, e.g.:
  ```
  ollama pull llama3.1
  ```

## Setup

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
```

## Run the app

```bash
streamlit run app.py
```

The app will:
1. Let you pick a sample dataset from `mcp_server/sample_data/` or upload
   your own CSV.
2. Spin up the `analytics_mcp_server` MCP server as a local subprocess and
   connect the agents to it.
3. Run the Supervisor -> Data Analyst / Data Scientist -> Supervisor
   pipeline against your local Ollama model.
4. Show the final structured answer plus a live activity timeline.

## Run the MCP server standalone (for debugging)

```bash
python -m mcp_server.server
```

## Run tests

```bash
pytest tests/ -v
```

## Project layout

```
level_2_multi_agent_mcp_project/
  app.py
  requirements.txt
  README.md
  config/
    agents.yaml
    tasks.yaml
  agents/
    supervisor_agent.py
    data_analyst_agent.py
    data_scientist_agent.py
    crew_builder.py
    mcp_client.py
    config_loader.py
  function_tools/
    supervisor_tools.py
    analyst_tools.py
    scientist_tools.py
  mcp_server/
    server.py
    paths.py
    tools/
      csv_profile_tools.py
      sql_tools.py
      data_quality_tools.py
      kpi_tools.py
      ml_tools.py
      report_tools.py
    sample_data/
      events_sample.csv
      transactions_sample.csv
      customers_sample.csv
  tests/
    test_supervisor_tools.py
    test_analyst_tools.py
    test_scientist_tools.py
    test_mcp_tools.py
  docs/
    architecture.md
    mcp_tool_catalog.md
    demo_script.md
```

## Safety guardrails

- MCP file tools only ever read from `mcp_server/sample_data/` — path
  traversal, absolute paths, and disallowed extensions are rejected
  (`mcp_server/paths.py`).
- SQL tools allow only read-only `SELECT`/`WITH` statements and block
  `DELETE`, `UPDATE`, `DROP`, `ALTER`, `INSERT`, `MERGE`, `TRUNCATE`, `CREATE`.
- File uploads in the Streamlit UI are limited to `.csv`/`.parquet` and
  50 MB.
- No shell commands are ever built from user input.
- Unhandled errors in the UI are shown as a friendly message; full
  tracebacks go to an expandable "Debug logs" section, never straight to
  the chat.
