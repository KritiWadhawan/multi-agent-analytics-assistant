import pandas as pd

from function_tools.analyst_tools import (
    explain_query_result,
    generate_dashboard_layout,
    profile_dataframe,
    suggest_kpi_metrics,
    validate_sql_safety,
)


def _sample_df() -> pd.DataFrame:
    return pd.DataFrame({
        "order_id": ["O1", "O2", "O3", "O3"],
        "revenue": [10.0, None, 30.0, 30.0],
        "status": ["completed", "cancelled", "completed", "completed"],
    })


def test_profile_dataframe_counts_missing_and_duplicates():
    result = profile_dataframe(_sample_df())
    assert result["row_count"] == 4
    assert result["missing_values"] == {"revenue": 1}
    assert result["duplicate_rows"] == 1


def test_suggest_kpi_metrics_ecommerce_with_revenue_column():
    result = suggest_kpi_metrics("ecommerce", ["order_id", "revenue", "status"])
    assert "Total revenue" in result["recommended_kpis"]
    assert "Revenue growth rate" in result["recommended_kpis"]


def test_generate_dashboard_layout_includes_revenue_section():
    result = generate_dashboard_layout("sales", ["revenue", "customer_id"])
    assert "Revenue Overview" in result["sections"]


def test_validate_sql_safety_blocks_drop():
    result = validate_sql_safety("DROP TABLE customers")
    assert result["is_safe"] is False
    assert "DROP" in result["blocked_keywords_found"]


def test_validate_sql_safety_allows_select():
    result = validate_sql_safety("SELECT id, revenue FROM orders WHERE order_date > '2024-01-01'")
    assert result["is_safe"] is True
    assert result["blocked_keywords_found"] == []


def test_validate_sql_safety_warns_on_select_star():
    result = validate_sql_safety("SELECT * FROM orders")
    assert any("SELECT *" in w for w in result["warnings"])


def test_explain_query_result_decreasing_trend():
    text = explain_query_result("monthly_revenue", "decreasing", -12.5)
    assert "decreased by 12.5%" in text
