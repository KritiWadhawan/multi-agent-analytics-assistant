"""Local function tools for the Data Analyst Agent."""
import json
import os
import re
from typing import Any

import pandas as pd

BLOCKED_SQL_KEYWORDS = ["DELETE", "UPDATE", "DROP", "ALTER", "INSERT", "MERGE", "TRUNCATE", "CREATE"]

_KPI_LIBRARY = {
    "ecommerce": ["Total revenue", "Average order value", "Repeat purchase rate",
                  "Order cancellation rate", "Monthly active customers", "Conversion rate"],
    "saas": ["Monthly recurring revenue", "Churn rate", "Customer acquisition cost",
             "Net revenue retention", "Daily active users", "Trial-to-paid conversion rate"],
    "events": ["Daily active users", "Session duration", "Event error rate",
               "Feature adoption rate", "Retention rate (D1/D7/D30)"],
    "generic": ["Total volume", "Growth rate", "Data completeness rate", "Anomaly rate"],
}


def _load_dataframe(data: "pd.DataFrame | str") -> pd.DataFrame:
    if isinstance(data, pd.DataFrame):
        return data
    if isinstance(data, str) and os.path.exists(data):
        return pd.read_csv(data)
    raise ValueError(f"Could not load a DataFrame from: {data!r}")


def profile_dataframe(data: "pd.DataFrame | str") -> dict[str, Any]:
    """Profile a local CSV path or an in-memory DataFrame."""
    df = _load_dataframe(data)
    return {
        "row_count": int(len(df)),
        "column_count": int(len(df.columns)),
        "column_names": list(df.columns),
        "data_types": {col: str(dtype) for col, dtype in df.dtypes.items()},
        "missing_values": {col: int(n) for col, n in df.isna().sum().items() if n > 0},
        "duplicate_rows": int(df.duplicated().sum()),
        "sample_records": json.loads(df.head(5).to_json(orient="records")),
    }


def suggest_kpi_metrics(domain: str, columns: list[str]) -> dict[str, Any]:
    """Suggest KPIs based on dataset columns and business domain."""
    base = _KPI_LIBRARY.get(domain.lower(), _KPI_LIBRARY["generic"])
    cols_lower = {c.lower() for c in columns}

    extra = []
    if {"revenue", "amount", "price"} & cols_lower:
        extra.append("Revenue growth rate")
    if {"churn", "churn_label", "status"} & cols_lower:
        extra.append("Churn rate")
    if {"session_id", "session_duration"} & cols_lower:
        extra.append("Average session duration")

    recommended = list(dict.fromkeys(base + extra))  # de-dupe, preserve order
    return {"recommended_kpis": recommended}


def generate_dashboard_layout(dataset_name: str, columns: list[str] | None = None) -> dict[str, Any]:
    """Suggest a dashboard structure for a dataset."""
    columns = columns or []
    cols_lower = {c.lower() for c in columns}

    sections = ["Overview"]
    if {"revenue", "amount", "price"} & cols_lower:
        sections.append("Revenue Overview")
    if {"customer_id", "segment"} & cols_lower:
        sections.append("Customer Segments")
    if {"product_category", "product_id"} & cols_lower:
        sections.append("Product Performance")
    if {"churn", "churn_label"} & cols_lower:
        sections.append("Churn Indicators")
    if len(sections) == 1:
        sections += ["Trends", "Breakdown by Category"]

    return {
        "dashboard_name": f"{dataset_name.replace('_', ' ').title()} Dashboard",
        "sections": sections,
        "chart_types": ["line (trend)", "bar (breakdown)", "KPI cards", "table (drill-down)"],
        "filters": ["date range", "segment", "category"],
        "drill_down_views": [f"{s} detail view" for s in sections],
    }


def validate_sql_safety(query: str) -> dict[str, Any]:
    """Check whether a SQL query is safe to run.

    Allows only SELECT statements, blocks DDL/DML keywords, and warns on
    risky patterns (SELECT *, missing date filter).
    """
    stripped = query.strip().rstrip(";")
    upper = stripped.upper()

    is_select = upper.startswith("SELECT") or upper.startswith("WITH")
    blocked_found = [kw for kw in BLOCKED_SQL_KEYWORDS if re.search(rf"\b{kw}\b", upper)]

    warnings = []
    if re.search(r"SELECT\s+\*", upper):
        warnings.append("Query uses SELECT * — consider selecting explicit columns.")
    if not re.search(r"\b(WHERE|DATE|BETWEEN)\b.*\b(DATE|TIMESTAMP|_DATE|_AT)\b", upper) and \
       not re.search(r"WHERE", upper):
        warnings.append("Query has no visible date filter — this may scan the full table.")

    is_safe = is_select and not blocked_found

    return {
        "is_safe": is_safe,
        "is_select_only": is_select,
        "blocked_keywords_found": blocked_found,
        "warnings": warnings,
    }


def explain_query_result(metric: str, trend: str, change_percent: float) -> str:
    """Convert a tabular metric result into a plain-language business explanation."""
    direction = "increased" if change_percent > 0 else "decreased" if change_percent < 0 else "stayed flat"
    metric_label = metric.replace("_", " ")

    explanation = f"{metric_label.capitalize()} {direction} by {abs(change_percent)}%."

    if trend == "decreasing":
        explanation += (" This may indicate lower customer acquisition, reduced repeat "
                         "purchases, or seasonal demand drop.")
    elif trend == "increasing":
        explanation += (" This may indicate successful marketing efforts, seasonal demand, "
                         "or improved customer retention.")
    else:
        explanation += " The metric has been stable over the observed period."

    return explanation


def get_crewai_tools() -> list:
    """Wrap the plain functions above as CrewAI tools for agent use."""
    from crewai.tools import tool

    @tool("profile_dataframe")
    def _profile_dataframe(csv_path: str) -> str:
        """Profile a local CSV file: row/column counts, dtypes, missing values,
        duplicate rows, and sample records."""
        return json.dumps(profile_dataframe(csv_path))

    @tool("suggest_kpi_metrics")
    def _suggest_kpi_metrics(domain: str, columns_json: str) -> str:
        """Suggest KPIs given a business domain and a JSON list of dataset
        column names."""
        columns = json.loads(columns_json) if columns_json else []
        return json.dumps(suggest_kpi_metrics(domain, columns))

    @tool("generate_dashboard_layout")
    def _generate_dashboard_layout(dataset_name: str, columns_json: str = "[]") -> str:
        """Suggest a dashboard layout (sections, chart types, filters,
        drill-downs) for a dataset given its name and JSON list of columns."""
        columns = json.loads(columns_json) if columns_json else []
        return json.dumps(generate_dashboard_layout(dataset_name, columns))

    @tool("validate_sql_safety")
    def _validate_sql_safety(query: str) -> str:
        """Validate that a SQL query is read-only and safe: only SELECT is
        allowed, DELETE/UPDATE/DROP/ALTER/etc are blocked, and SELECT * or a
        missing date filter trigger warnings."""
        return json.dumps(validate_sql_safety(query))

    @tool("explain_query_result")
    def _explain_query_result(metric: str, trend: str, change_percent: float) -> str:
        """Convert a metric/trend/change_percent tuple into a plain-language
        business explanation."""
        return explain_query_result(metric, trend, change_percent)

    return [
        _profile_dataframe,
        _suggest_kpi_metrics,
        _generate_dashboard_layout,
        _validate_sql_safety,
        _explain_query_result,
    ]
