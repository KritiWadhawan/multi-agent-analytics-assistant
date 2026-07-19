# MCP Tool Catalog — `analytics_mcp_server`

| # | Tool | Used by | Purpose |
|---|------|---------|---------|
| 1 | `mcp_profile_csv` | Data Analyst, Data Scientist | Profile a CSV: rows, columns, missing values, duplicates, dtypes, sample rows |
| 2 | `mcp_run_duckdb_query` | Data Analyst | Run a safe, read-only SQL query against a CSV via DuckDB |
| 3 | `mcp_validate_sql` | Supervisor, Data Analyst | Validate SQL safety: read-only, has LIMIT, avoids `SELECT *`, has a date filter |
| 4 | `mcp_detect_data_quality_issues` | Data Analyst, Data Scientist | Missing values, duplicates, negative values in positive-only columns, outliers, constant/high-cardinality columns |
| 5 | `mcp_generate_kpi_catalog` | Data Analyst, Supervisor | KPI catalog (name, formula, grain, business use) for a domain |
| 6 | `mcp_recommend_ml_use_cases` | Data Scientist, Supervisor | ML use cases based on available columns |
| 7 | `mcp_feature_engineering_suggestions` | Data Scientist | Feature ideas for event/customer/transaction/time-series data |
| 8 | `mcp_anomaly_detection_summary` | Data Scientist, Data Analyst | Simple anomaly detection (IQR or z-score) on a numeric column |
| 9 | `mcp_create_data_dictionary` | Data Analyst, Supervisor | Data dictionary (name, type, possible meaning, sample values) |
| 10 | `mcp_generate_report_markdown` | Supervisor | Combine tool outputs into one markdown report |

All file-based tools take a `file_name` relative to `mcp_server/sample_data/`
— never an absolute path — and are safety-checked by
`mcp_server/paths.py::resolve_sample_data_path`.

## Open-source libraries used

| Concern | Library |
|---|---|
| DataFrame processing | pandas |
| Local SQL engine | duckdb |
| SQL parsing / validation | sqlglot |
| Statistics / anomaly detection | scipy |
| Agent framework | crewai |
| Local LLM | ollama |
| MCP server | `mcp` Python SDK (FastMCP) |
| App UI | streamlit |
