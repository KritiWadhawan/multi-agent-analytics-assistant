"""MCP Tool 4: mcp_detect_data_quality_issues"""
from typing import Any

import pandas as pd

from mcp_server.paths import resolve_sample_data_path

POSITIVE_ONLY_HINTS = ("revenue", "amount", "price", "quantity", "count", "age", "duration", "value")


def _detect_issues(df: pd.DataFrame) -> dict[str, Any]:
    issues: dict[str, Any] = {}

    missing = {col: int(n) for col, n in df.isna().sum().items() if n > 0}
    if missing:
        issues["missing_values"] = missing

    dup_count = int(df.duplicated().sum())
    if dup_count > 0:
        issues["duplicate_rows"] = dup_count

    negative_value_columns = {}
    for col in df.select_dtypes(include="number").columns:
        if any(hint in col.lower() for hint in POSITIVE_ONLY_HINTS):
            negatives = int((df[col] < 0).sum())
            if negatives > 0:
                negative_value_columns[col] = negatives
    if negative_value_columns:
        issues["negative_values_in_positive_only_columns"] = negative_value_columns

    outlier_columns = {}
    for col in df.select_dtypes(include="number").columns:
        q1, q3 = df[col].quantile(0.25), df[col].quantile(0.75)
        iqr = q3 - q1
        if iqr > 0:
            n_outliers = int(((df[col] < q1 - 1.5 * iqr) | (df[col] > q3 + 1.5 * iqr)).sum())
            if n_outliers > 0:
                outlier_columns[col] = n_outliers
    if outlier_columns:
        issues["outliers"] = outlier_columns

    constant_columns = [col for col in df.columns if df[col].nunique(dropna=False) <= 1]
    if constant_columns:
        issues["constant_columns"] = constant_columns

    high_cardinality_columns = [
        col for col in df.select_dtypes(include=["object", "str"]).columns
        if df[col].nunique() > 0.9 * len(df)
    ]
    if high_cardinality_columns:
        issues["high_cardinality_columns"] = high_cardinality_columns

    return issues


def mcp_detect_data_quality_issues(file_name: str) -> dict[str, Any]:
    """Detect common data quality problems in a CSV file from sample_data."""
    path = resolve_sample_data_path(file_name)
    df = pd.read_csv(path)
    issues = _detect_issues(df)
    return {
        "file_name": file_name,
        "rows_checked": int(len(df)),
        "issues_found": len(issues),
        "issues": issues,
    }
