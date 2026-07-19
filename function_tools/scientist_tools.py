"""Local function tools for the Data Scientist Agent."""
import json
import os
from typing import Any

import pandas as pd

_PROBLEM_TYPE_KEYWORDS = {
    "classification": ["churn", "predict whether", "yes/no", "classify", "fraud", "will buy",
                        "convert", "default"],
    "regression": ["predict the", "forecast the value", "estimate the amount", "price prediction",
                    "revenue prediction"],
    "clustering": ["segment", "group customers", "cluster", "persona"],
    "forecasting": ["forecast", "next month", "next quarter", "time series", "trend prediction"],
    "anomaly_detection": ["anomaly", "outlier", "fraud detection", "unusual activity"],
    "recommendation": ["recommend", "suggest products", "personalize"],
    "ranking": ["rank", "prioritize", "order by relevance", "top-n"],
}

_EVAL_METRICS = {
    "classification": {
        "metrics": ["precision", "recall", "F1-score", "ROC-AUC", "PR-AUC"],
        "business_note": "Use recall when missing positive cases is costly.",
    },
    "regression": {
        "metrics": ["MAE", "RMSE", "MAPE", "R2"],
        "business_note": "Use MAPE when stakeholders think in percentage error.",
    },
    "clustering": {
        "metrics": ["silhouette score", "Davies-Bouldin index", "inertia"],
        "business_note": "Validate clusters manually against known business segments.",
    },
    "forecasting": {
        "metrics": ["MAPE", "RMSE", "MASE"],
        "business_note": "Always backtest on a rolling time-based split.",
    },
    "anomaly_detection": {
        "metrics": ["precision@k", "recall", "F1-score"],
        "business_note": "Prioritize recall when missing an anomaly is costly (e.g. fraud).",
    },
    "recommendation": {
        "metrics": ["precision@k", "recall@k", "NDCG", "MAP"],
        "business_note": "Combine offline metrics with online A/B testing.",
    },
    "ranking": {
        "metrics": ["NDCG", "MAP", "MRR"],
        "business_note": "Optimize for the position that matters most to users (e.g. top 3).",
    },
}


def recommend_ml_problem_type(description: str, target_variable: str | None = None) -> dict[str, Any]:
    """Classify an ML use case description into a problem type."""
    text = description.lower()
    matched = "classification"
    for ptype, keywords in _PROBLEM_TYPE_KEYWORDS.items():
        if any(kw in text for kw in keywords):
            matched = ptype
            break

    if target_variable is None:
        for word in ["churn", "revenue", "price", "fraud", "segment", "conversion"]:
            if word in text:
                target_variable = word
                break
        target_variable = target_variable or "unknown"

    reasons = {
        "classification": "The goal is to predict a categorical or yes/no outcome.",
        "regression": "The goal is to predict a continuous numeric value.",
        "clustering": "The goal is to group similar records without labeled outcomes.",
        "forecasting": "The goal is to predict future values over time.",
        "anomaly_detection": "The goal is to find rare or unusual records.",
        "recommendation": "The goal is to suggest relevant items to users.",
        "ranking": "The goal is to order items by relevance or priority.",
    }

    return {
        "problem_type": matched,
        "target_variable": target_variable,
        "reason": reasons[matched],
    }


def suggest_feature_engineering(columns: list[str] | None = None, domain: str | None = None) -> dict[str, Any]:
    """Suggest feature engineering ideas for event, customer, or transaction data."""
    columns = columns or []
    cols_lower = {c.lower() for c in columns}

    ideas = []
    if {"event_timestamp", "timestamp", "event_id"} & cols_lower:
        ideas += ["User activity in last 5 minutes", "User activity in last 1 hour",
                  "Session duration", "Failed event ratio"]
    if {"order_date", "revenue", "amount"} & cols_lower:
        ideas += ["Average transaction amount", "Days since last purchase", "Rolling 7-day revenue"]
    if {"customer_id"} & cols_lower:
        ideas += ["Number of support tickets", "Customer tenure in days"]

    if not ideas:
        ideas = ["User activity in last 5 minutes", "User activity in last 1 hour",
                  "Average transaction amount", "Days since last purchase",
                  "Failed event ratio", "Session duration", "Number of support tickets"]

    return {"features": list(dict.fromkeys(ideas))}


def _load_dataframe(data: "pd.DataFrame | str") -> pd.DataFrame:
    if isinstance(data, pd.DataFrame):
        return data
    if isinstance(data, str) and os.path.exists(data):
        return pd.read_csv(data)
    raise ValueError(f"Could not load a DataFrame from: {data!r}")


def detect_ml_data_risks(data: "pd.DataFrame | str", target_column: str | None = None) -> dict[str, Any]:
    """Identify common ML data risks before model training."""
    df = _load_dataframe(data)
    risks = []

    if target_column is None or target_column not in df.columns:
        risks.append("Missing target column: specify a valid target_column for supervised learning.")
    else:
        value_counts = df[target_column].value_counts(normalize=True)
        if len(value_counts) > 1 and value_counts.iloc[0] > 0.9:
            risks.append("Class imbalance: majority class exceeds 90% of records.")

    dup_count = int(df.duplicated().sum())
    if dup_count > 0:
        risks.append(f"Duplicate records found: {dup_count} rows.")

    for col in df.columns:
        if df[col].dtype == object and df[col].nunique() > 0.9 * len(df):
            risks.append(f"High-cardinality column: '{col}' looks close to a unique identifier.")

    numeric_cols = df.select_dtypes(include="number").columns
    for col in numeric_cols:
        q1, q3 = df[col].quantile(0.25), df[col].quantile(0.75)
        iqr = q3 - q1
        if iqr > 0:
            outliers = ((df[col] < q1 - 1.5 * iqr) | (df[col] > q3 + 1.5 * iqr)).sum()
            if outliers > 0:
                risks.append(f"Outliers detected in '{col}': {int(outliers)} rows.")

    date_cols = [c for c in df.columns if "date" in c.lower() or "time" in c.lower()]
    if date_cols:
        risks.append(f"Time-based split required: use {date_cols[0]} for a chronological "
                      f"train/test split instead of a random split.")

    return {"risks": risks, "risk_count": len(risks)}


def recommend_evaluation_metrics(problem_type: str) -> dict[str, Any]:
    """Suggest evaluation metrics based on the ML problem type."""
    info = _EVAL_METRICS.get(problem_type, _EVAL_METRICS["classification"])
    return {
        "problem_type": problem_type,
        "metrics": info["metrics"],
        "business_note": info["business_note"],
    }


def create_ml_pipeline_plan(problem_type: str | None = None) -> dict[str, Any]:
    """Create an end-to-end ML pipeline plan."""
    return {
        "problem_type": problem_type or "unspecified",
        "pipeline": {
            "data_ingestion": "Load raw data from CSV/Parquet or the analytics MCP server.",
            "data_validation": "Run mcp_detect_data_quality_issues / detect_ml_data_risks.",
            "feature_engineering": "Apply suggest_feature_engineering ideas and build a feature table.",
            "train_test_split": "Use a time-based split if the data is time-dependent, else stratified split.",
            "model_training": "Train a baseline model, then iterate (e.g. gradient boosting).",
            "model_evaluation": "Evaluate with recommend_evaluation_metrics for the chosen problem type.",
            "model_registry": "Version and store the trained model with metadata (e.g. MLflow-style registry).",
            "inference": "Serve via batch inference or real-time endpoint depending on latency needs.",
            "monitoring": "Track prediction drift, feature drift, and business KPI impact.",
            "retraining": "Schedule retraining on a cadence or when drift/monitoring thresholds are breached.",
        },
    }


def get_crewai_tools() -> list:
    """Wrap the plain functions above as CrewAI tools for agent use."""
    from crewai.tools import tool

    @tool("recommend_ml_problem_type")
    def _recommend_ml_problem_type(description: str, target_variable: str = "") -> str:
        """Classify an ML use case description into a problem type (classification,
        regression, clustering, forecasting, anomaly_detection, recommendation, ranking)."""
        return json.dumps(recommend_ml_problem_type(description, target_variable or None))

    @tool("suggest_feature_engineering")
    def _suggest_feature_engineering(columns_json: str = "[]", domain: str = "") -> str:
        """Suggest feature engineering ideas given a JSON list of dataset columns
        and an optional business domain."""
        columns = json.loads(columns_json) if columns_json else []
        return json.dumps(suggest_feature_engineering(columns, domain or None))

    @tool("detect_ml_data_risks")
    def _detect_ml_data_risks(csv_path: str, target_column: str = "") -> str:
        """Identify ML data risks (missing target, class imbalance, duplicates,
        high-cardinality columns, outliers, need for time-based split) in a CSV file."""
        return json.dumps(detect_ml_data_risks(csv_path, target_column or None))

    @tool("recommend_evaluation_metrics")
    def _recommend_evaluation_metrics(problem_type: str) -> str:
        """Suggest evaluation metrics for a given ML problem type."""
        return json.dumps(recommend_evaluation_metrics(problem_type))

    @tool("create_ml_pipeline_plan")
    def _create_ml_pipeline_plan(problem_type: str = "") -> str:
        """Create an end-to-end ML pipeline plan (ingestion through retraining)."""
        return json.dumps(create_ml_pipeline_plan(problem_type or None))

    return [
        _recommend_ml_problem_type,
        _suggest_feature_engineering,
        _detect_ml_data_risks,
        _recommend_evaluation_metrics,
        _create_ml_pipeline_plan,
    ]
