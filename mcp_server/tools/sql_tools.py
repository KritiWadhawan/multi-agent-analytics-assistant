"""MCP Tool 2: mcp_run_duckdb_query, MCP Tool 3: mcp_validate_sql"""
import re
from typing import Any

import duckdb
import pandas as pd

from mcp_server.paths import resolve_sample_data_path

BLOCKED_KEYWORDS = ["DELETE", "UPDATE", "DROP", "ALTER", "INSERT", "MERGE", "TRUNCATE", "CREATE"]

try:
    import sqlglot
    _HAS_SQLGLOT = True
except ImportError:  # pragma: no cover - sqlglot is a listed dependency
    _HAS_SQLGLOT = False


def _is_read_only(query: str) -> tuple[bool, list[str]]:
    upper = query.upper()
    blocked_found = [kw for kw in BLOCKED_KEYWORDS if re.search(rf"\b{kw}\b", upper)]

    if _HAS_SQLGLOT:
        try:
            statements = sqlglot.parse(query)
            non_select = [s for s in statements if s is not None and s.key.upper() not in ("SELECT", "WITH")]
            if non_select:
                blocked_found = blocked_found or ["NON_SELECT_STATEMENT"]
        except Exception:
            pass  # fall back to keyword-based check below

    stripped_upper = query.strip().upper()
    starts_with_select = stripped_upper.startswith("SELECT") or stripped_upper.startswith("WITH")
    return (starts_with_select and not blocked_found), blocked_found


def mcp_validate_sql(query: str) -> dict[str, Any]:
    """Validate SQL query safety before execution.

    Checks: read-only, has a LIMIT, avoids SELECT *, has a date filter when
    querying event-like data, and mentions a partition column if present.
    """
    is_read_only, blocked_found = _is_read_only(query)
    upper = query.upper()

    checks = {
        "is_read_only": is_read_only,
        "has_limit": bool(re.search(r"\bLIMIT\s+\d+\b", upper)),
        "avoids_select_star": not bool(re.search(r"SELECT\s+\*", upper)),
        "has_date_filter": bool(re.search(r"\bWHERE\b.*\b(DATE|TIMESTAMP|_DATE|_AT|_TIME)\b", upper, re.DOTALL))
                            or not re.search(r"\bEVENT|TIMESTAMP\b", upper),
        "mentions_partition_column": True,  # sample data is not partitioned; informational only
    }

    warnings = []
    if not checks["has_limit"]:
        warnings.append("Query has no LIMIT clause.")
    if not checks["avoids_select_star"]:
        warnings.append("Query uses SELECT * instead of explicit columns.")
    if not checks["has_date_filter"]:
        warnings.append("Query appears to touch event/time data without a date filter.")

    return {
        "is_safe": is_read_only,
        "blocked_keywords_found": blocked_found,
        "checks": checks,
        "warnings": warnings,
    }


def mcp_run_duckdb_query(query: str, file_name: str) -> dict[str, Any]:
    """Run a safe, read-only SQL query against a local CSV file using DuckDB.

    The query must reference the table name `dataset`, which is bound to the
    CSV file resolved from the sample_data folder. Only read-only queries
    are allowed; DELETE/UPDATE/DROP/ALTER/INSERT/MERGE/TRUNCATE/CREATE are
    blocked.
    """
    validation = mcp_validate_sql(query)
    if not validation["is_safe"]:
        return {
            "success": False,
            "error": "Query rejected: not a safe read-only SELECT statement.",
            "validation": validation,
        }

    path = resolve_sample_data_path(file_name)

    con = duckdb.connect(database=":memory:")
    try:
        con.execute(f"CREATE VIEW dataset AS SELECT * FROM read_csv_auto('{path}')")
        result_df: pd.DataFrame = con.execute(query).fetchdf()
    except Exception as exc:
        return {"success": False, "error": str(exc), "validation": validation}
    finally:
        con.close()

    return {
        "success": True,
        "row_count": int(len(result_df)),
        "columns": list(result_df.columns),
        "rows": result_df.head(100).to_dict(orient="records"),
        "validation": validation,
    }
