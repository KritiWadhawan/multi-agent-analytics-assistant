from function_tools.supervisor_tools import (
    classify_user_request,
    create_agent_work_plan,
    estimate_context_usage,
    summarize_chat_history,
    validate_final_response_structure,
)


def test_classify_user_request_dashboard():
    result = classify_user_request("I want to create a dashboard for revenue and churn.")
    assert result["intent"] == "dashboard"
    assert result["recommended_agent"] == "Data Analyst Agent"


def test_classify_user_request_data_science():
    result = classify_user_request("Predict whether a customer will churn.")
    assert result["intent"] == "data_science"
    assert result["recommended_agent"] == "Data Scientist Agent"


def test_classify_user_request_mixed():
    result = classify_user_request("Suggest KPIs, find data quality issues, and recommend ML use cases.")
    assert result["intent"] == "mixed"
    assert "Data Analyst Agent" in result["recommended_agent"]
    assert "Data Scientist Agent" in result["recommended_agent"]


def test_create_agent_work_plan_has_steps():
    plan = create_agent_work_plan("Analyze events_sample.csv", intent="mixed")
    assert isinstance(plan["steps"], list)
    assert len(plan["steps"]) > 0


def test_summarize_chat_history_empty():
    assert summarize_chat_history([]) == "No prior conversation."


def test_summarize_chat_history_truncates_long_history():
    messages = [f"Message number {i}." for i in range(20)]
    summary = summarize_chat_history(messages, max_sentences=4)
    assert summary.count(".") <= 4


def test_validate_final_response_structure_all_present():
    response = (
        "Direct Answer: ... Architecture: ... Tools Used: ... "
        "Step-by-Step Plan: ... Risks: ... Final Recommendation: ..."
    )
    result = validate_final_response_structure(response)
    assert result["is_valid"] is True
    assert result["missing_sections"] == []


def test_validate_final_response_structure_missing_sections():
    result = validate_final_response_structure("Direct Answer: only this section.")
    assert result["is_valid"] is False
    assert "Risks" in result["missing_sections"]


def test_estimate_context_usage():
    result = estimate_context_usage("a" * 400, context_window=8192)
    assert result["estimated_input_tokens"] == 100
    assert result["context_window"] == 8192
    assert result["usage_percent"] == round(100 / 8192 * 100, 2)
