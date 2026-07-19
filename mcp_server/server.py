"""Local MCP server: analytics_mcp_server

Exposes reusable, open-source-backed analytics tools over MCP so that the
Supervisor, Data Analyst, and Data Scientist agents can call them uniformly.

Run directly for local stdio testing:
    python -m mcp_server.server
"""
import logging
from typing import Any

from mcp.server.fastmcp import FastMCP

from mcp_server.paths import UnsafeFileAccessError
from mcp_server.tools import (
    csv_profile_tools,
    data_quality_tools,
    kpi_tools,
    ml_tools,
    report_tools,
    sql_tools,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("analytics_mcp_server")

mcp = FastMCP("analytics_mcp_server")


def _safe_call(fn, *args, **kwargs) -> Any:
    """Run a tool implementation and convert failures into a safe error dict
    instead of leaking a raw stack trace to the client."""
    try:
        return fn(*args, **kwargs)
    except UnsafeFileAccessError as exc:
        return {"success": False, "error": str(exc)}
    except Exception as exc:  # noqa: BLE001 - deliberate safety boundary
        logger.exception("Tool %s failed", getattr(fn, "__name__", fn))
        return {"success": False, "error": f"{fn.__name__} failed: {exc}"}


@mcp.tool()
def mcp_profile_csv(file_name: str) -> dict:
    """Read a CSV file from sample_data and return profiling information
    (rows, columns, missing values, duplicates, data types, sample rows)."""
    return _safe_call(csv_profile_tools.mcp_profile_csv, file_name)


@mcp.tool()
def mcp_run_duckdb_query(query: str, file_name: str) -> dict:
    """Run a safe, read-only SQL query (table name `dataset`) against a CSV
    file in sample_data using DuckDB. DELETE/UPDATE/DROP/ALTER/INSERT/MERGE/
    TRUNCATE/CREATE are blocked."""
    return _safe_call(sql_tools.mcp_run_duckdb_query, query, file_name)


@mcp.tool()
def mcp_validate_sql(query: str) -> dict:
    """Validate SQL query safety: read-only, has a LIMIT, avoids SELECT *,
    has a date filter for event data, and notes partition column usage."""
    return _safe_call(sql_tools.mcp_validate_sql, query)


@mcp.tool()
def mcp_detect_data_quality_issues(file_name: str) -> dict:
    """Detect common data quality problems in a CSV file from sample_data:
    missing values, duplicates, invalid types, negative values in
    positive-only columns, outliers, constant columns, high-cardinality columns."""
    return _safe_call(data_quality_tools.mcp_detect_data_quality_issues, file_name)


@mcp.tool()
def mcp_generate_kpi_catalog(domain: str, columns: list[str] | None = None) -> dict:
    """Generate a KPI catalog (name, formula, grain, business use) for a
    business domain (ecommerce, saas, events)."""
    return _safe_call(kpi_tools.mcp_generate_kpi_catalog, domain, columns)


@mcp.tool()
def mcp_recommend_ml_use_cases(columns: list[str]) -> dict:
    """Recommend ML use cases (problem type, required columns, business
    value) based on a dataset's available columns."""
    return _safe_call(ml_tools.mcp_recommend_ml_use_cases, columns)


@mcp.tool()
def mcp_feature_engineering_suggestions(domain: str | None = None) -> dict:
    """Suggest feature engineering ideas for event, customer, transaction,
    or time-series data."""
    return _safe_call(ml_tools.mcp_feature_engineering_suggestions, domain)


@mcp.tool()
def mcp_anomaly_detection_summary(file_name: str, column: str, method: str = "iqr") -> dict:
    """Detect simple anomalies in a numeric column of a sample_data CSV
    file using the 'iqr' or 'zscore' method."""
    return _safe_call(ml_tools.mcp_anomaly_detection_summary, file_name, column, method)


@mcp.tool()
def mcp_create_data_dictionary(file_name: str) -> dict:
    """Generate a simple data dictionary (name, type, possible meaning,
    sample values) for a CSV file in sample_data."""
    return _safe_call(ml_tools.mcp_create_data_dictionary, file_name)


@mcp.tool()
def mcp_generate_report_markdown(
    dataset_summary: dict | None = None,
    data_quality_findings: dict | None = None,
    recommended_kpis: dict | None = None,
    ml_use_cases: dict | None = None,
    risks: list | None = None,
    next_steps: list | None = None,
) -> str:
    """Combine tool outputs into a final markdown report covering dataset
    summary, data quality findings, recommended KPIs, ML use cases, risks,
    and next steps."""
    return _safe_call(
        report_tools.mcp_generate_report_markdown,
        dataset_summary, data_quality_findings, recommended_kpis,
        ml_use_cases, risks, next_steps,
    )


if __name__ == "__main__":
    mcp.run()
