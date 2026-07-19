import pandas as pd

from function_tools.scientist_tools import (
    create_ml_pipeline_plan,
    detect_ml_data_risks,
    recommend_evaluation_metrics,
    recommend_ml_problem_type,
    suggest_feature_engineering,
)


def test_recommend_ml_problem_type_classification():
    result = recommend_ml_problem_type("Predict whether a customer will churn.")
    assert result["problem_type"] == "classification"
    assert result["target_variable"] == "churn"


def test_recommend_ml_problem_type_forecasting():
    result = recommend_ml_problem_type("Forecast next quarter revenue.")
    assert result["problem_type"] == "forecasting"


def test_suggest_feature_engineering_event_columns():
    result = suggest_feature_engineering(["customer_id", "event_timestamp"])
    assert "Session duration" in result["features"]


def test_detect_ml_data_risks_flags_duplicates_and_missing_target():
    df = pd.DataFrame({
        "customer_id": ["C1", "C2", "C2"],
        "order_date": ["2024-01-01", "2024-01-02", "2024-01-02"],
        "revenue": [10, 20, 20],
    })
    result = detect_ml_data_risks(df, target_column="does_not_exist")
    assert result["risk_count"] > 0
    assert any("Missing target column" in r for r in result["risks"])
    assert any("Duplicate records" in r for r in result["risks"])


def test_recommend_evaluation_metrics_classification():
    result = recommend_evaluation_metrics("classification")
    assert "F1-score" in result["metrics"]


def test_create_ml_pipeline_plan_has_required_sections():
    plan = create_ml_pipeline_plan("classification")["pipeline"]
    for key in ["data_ingestion", "data_validation", "feature_engineering", "train_test_split",
                "model_training", "model_evaluation", "model_registry", "inference",
                "monitoring", "retraining"]:
        assert key in plan
