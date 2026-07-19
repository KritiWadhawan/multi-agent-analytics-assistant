import pytest

from mcp_server.paths import UnsafeFileAccessError
from mcp_server.tools import csv_profile_tools, data_quality_tools, kpi_tools, ml_tools, report_tools, sql_tools

SAMPLE_FILE = "transactions_sample.csv"


def test_mcp_profile_csv_returns_expected_keys():
    result = csv_profile_tools.mcp_profile_csv(SAMPLE_FILE)
    assert result["rows"] > 0
    assert result["columns"] > 0
    assert "sample_rows" in result


def test_mcp_profile_csv_rejects_path_traversal():
    with pytest.raises(UnsafeFileAccessError):
        csv_profile_tools.mcp_profile_csv("../server.py")


def test_mcp_profile_csv_rejects_disallowed_extension():
    with pytest.raises(UnsafeFileAccessError):
        csv_profile_tools.mcp_profile_csv("server.py")


def test_mcp_validate_sql_blocks_drop():
    result = sql_tools.mcp_validate_sql("DROP TABLE dataset")
    assert result["is_safe"] is False
    assert "DROP" in result["blocked_keywords_found"]


def test_mcp_validate_sql_allows_select_with_limit():
    result = sql_tools.mcp_validate_sql("SELECT id FROM dataset WHERE order_date > '2024-01-01' LIMIT 10")
    assert result["is_safe"] is True


def test_mcp_run_duckdb_query_success():
    result = sql_tools.mcp_run_duckdb_query("SELECT COUNT(*) AS n FROM dataset", SAMPLE_FILE)
    assert result["success"] is True
    assert result["rows"][0]["n"] > 0


def test_mcp_run_duckdb_query_blocks_unsafe_query():
    result = sql_tools.mcp_run_duckdb_query("DELETE FROM dataset", SAMPLE_FILE)
    assert result["success"] is False


def test_mcp_detect_data_quality_issues_finds_known_issues():
    result = data_quality_tools.mcp_detect_data_quality_issues(SAMPLE_FILE)
    assert result["issues_found"] > 0
    assert "duplicate_rows" in result["issues"]


def test_mcp_generate_kpi_catalog_ecommerce():
    result = kpi_tools.mcp_generate_kpi_catalog("ecommerce")
    assert result["domain"] == "ecommerce"
    assert len(result["kpis"]) > 0
    assert "formula" in result["kpis"][0]


def test_mcp_recommend_ml_use_cases():
    result = ml_tools.mcp_recommend_ml_use_cases(["customer_id", "order_date", "revenue", "status"])
    assert len(result["ml_use_cases"]) > 0


def test_mcp_anomaly_detection_summary():
    result = ml_tools.mcp_anomaly_detection_summary(SAMPLE_FILE, "revenue")
    assert result["success"] is True
    assert result["anomaly_count"] >= 0


def test_mcp_create_data_dictionary():
    result = ml_tools.mcp_create_data_dictionary("customers_sample.csv")
    names = [c["name"] for c in result["columns"]]
    assert "customer_id" in names


def test_mcp_generate_report_markdown_contains_sections():
    report = report_tools.mcp_generate_report_markdown(
        dataset_summary={"rows": 10}, risks=["risk one"], next_steps=["step one"],
    )
    assert "## Dataset Summary" in report
    assert "## Risks" in report
    assert "## Next Steps" in report
