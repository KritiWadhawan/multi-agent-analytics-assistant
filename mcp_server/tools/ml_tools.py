"""MCP Tool 6: mcp_recommend_ml_use_cases
MCP Tool 7: mcp_feature_engineering_suggestions
MCP Tool 8: mcp_anomaly_detection_summary
MCP Tool 9: mcp_create_data_dictionary
"""
from typing import Any

import pandas as pd
from scipy import stats

from mcp_server.paths import resolve_sample_data_path

_COLUMN_MEANINGS = {
    "customer_id": "Unique customer identifier",
    "order_id": "Unique order identifier",
    "event_id": "Unique event identifier",
    "revenue": "Monetary value of a transaction",
    "order_date": "Date the order was placed",
    "event_timestamp": "Timestamp the event occurred",
    "status": "Current state of the record (e.g. completed, cancelled)",
    "segment": "Business segment or cohort assigned to the customer",
    "country": "Customer's country",
    "session_id": "Identifier grouping events into a user session",
    "device": "Device type used (mobile, desktop, tablet)",
    "product_category": "Category the product belongs to",
    "age": "Customer age in years",
    "lifetime_value": "Estimated total value of the customer relationship",
    "duration_ms": "Duration of the event in milliseconds",
}


def mcp_recommend_ml_use_cases(columns: list[str]) -> dict[str, Any]:
    """Recommend ML use cases based on the dataset's available columns."""
    cols = {c.lower() for c in columns}
    use_cases = []

    if {"customer_id"} <= cols and ({"status", "segment"} & cols):
        use_cases.append({
            "use_case": "churn prediction",
            "problem_type": "classification",
            "required_columns": ["customer_id", "status", "segment"],
            "business_value": "Reduce customer loss by proactively targeting at-risk customers",
        })
    if {"revenue", "order_date"} <= cols:
        use_cases.append({
            "use_case": "revenue forecasting",
            "problem_type": "forecasting",
            "required_columns": ["order_date", "revenue"],
            "business_value": "Improve financial planning and inventory decisions",
        })
    if {"event_type", "customer_id"} <= cols:
        use_cases.append({
            "use_case": "next-event prediction / recommendation",
            "problem_type": "recommendation",
            "required_columns": ["customer_id", "event_type"],
            "business_value": "Increase engagement via personalized recommendations",
        })
    if {"revenue"} <= cols or {"duration_ms"} <= cols:
        use_cases.append({
            "use_case": "anomaly detection on transactions or events",
            "problem_type": "anomaly_detection",
            "required_columns": [c for c in ["revenue", "duration_ms"] if c in cols],
            "business_value": "Catch fraud or broken instrumentation early",
        })

    if not use_cases:
        use_cases.append({
            "use_case": "customer segmentation",
            "problem_type": "clustering",
            "required_columns": list(columns)[:3],
            "business_value": "Enable targeted marketing and personalization",
        })

    return {"ml_use_cases": use_cases}


def mcp_feature_engineering_suggestions(domain: str | None = None) -> dict[str, Any]:
    """Suggest feature engineering ideas for event, customer, transaction, or time-series data."""
    features = [
        "events_per_user_last_1_hour",
        "failed_event_ratio_last_24_hours",
        "days_since_last_purchase",
        "rolling_7_day_revenue",
        "session_count_last_30_days",
    ]
    return {"domain": domain or "generic", "features": features}


def mcp_anomaly_detection_summary(file_name: str, column: str, method: str = "iqr") -> dict[str, Any]:
    """Detect simple anomalies in a numeric column using z-score or IQR."""
    path = resolve_sample_data_path(file_name)
    df = pd.read_csv(path)

    if column not in df.columns:
        return {"success": False, "error": f"Column '{column}' not found in {file_name}."}

    series = pd.to_numeric(df[column], errors="coerce").dropna()

    if method == "zscore":
        z_scores = stats.zscore(series)
        anomaly_mask = abs(z_scores) > 3
    else:
        q1, q3 = series.quantile(0.25), series.quantile(0.75)
        iqr = q3 - q1
        anomaly_mask = (series < q1 - 1.5 * iqr) | (series > q3 + 1.5 * iqr)

    anomaly_count = int(anomaly_mask.sum())

    return {
        "success": True,
        "file_name": file_name,
        "column": column,
        "method": method,
        "values_checked": int(len(series)),
        "anomaly_count": anomaly_count,
        "anomaly_rate_percent": round(100 * anomaly_count / max(1, len(series)), 2),
    }


def mcp_create_data_dictionary(file_name: str) -> dict[str, Any]:
    """Generate a simple data dictionary from a CSV file."""
    path = resolve_sample_data_path(file_name)
    df = pd.read_csv(path)

    columns = []
    for col in df.columns:
        sample_values = df[col].dropna().astype(str).unique()[:3].tolist()
        columns.append({
            "name": col,
            "type": str(df[col].dtype),
            "possible_meaning": _COLUMN_MEANINGS.get(col.lower(), "Unknown — infer from sample values"),
            "sample_values": sample_values,
        })

    return {"file_name": file_name, "columns": columns}
