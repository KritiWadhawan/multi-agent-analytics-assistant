"""Local function tools for the Supervisor Agent.

Each tool has a plain-Python implementation (easy to unit test) and is also
exposed as a CrewAI tool via `get_crewai_tools()` so it can be attached to a
CrewAI Agent. The plain functions never require a running LLM or MCP server.
"""
import json
import re
from typing import Any

INTENT_KEYWORDS = {
    "sql": ["sql", "query", "select statement", "join", "where clause"],
    "dashboard": ["dashboard", "chart", "visualiz", "report layout", "drill-down", "drilldown"],
    "data_quality": ["missing value", "duplicate", "data quality", "null value", "outlier", "dirty data"],
    "data_science": ["machine learning", " ml model", "ml use case", "recommend ml", "predict whether",
                      "predict if", "will churn", "classification model", "regression model", "clustering",
                      "forecast", "feature engineering"],
    "architecture": ["architecture", "pipeline design", "system design", "mcp server", "infrastructure"],
    "analytics": ["kpi", "trend", "insight", "profile", "analyze", "analysis", "metric"],
}

# Priority order used to pick a single intent when multiple analyst-side
# categories match (sql is the most specific signal, analytics the most generic).
_ANALYST_PRIORITY = ["sql", "dashboard", "data_quality", "analytics"]

REQUIRED_RESPONSE_SECTIONS = [
    "Direct Answer",
    "Architecture",
    "Tools Used",
    "Step-by-Step Plan",
    "Risks",
    "Final Recommendation",
]


def classify_user_request(request: str) -> dict[str, Any]:
    """Classify a user request into an intent category and recommend an agent."""
    text = request.lower()
    matched = {intent for intent, keywords in INTENT_KEYWORDS.items()
               if any(kw in text for kw in keywords)}

    has_scientist_signal = "data_science" in matched
    has_architecture_signal = "architecture" in matched
    analyst_matches = matched & set(_ANALYST_PRIORITY)

    if has_architecture_signal and not (analyst_matches or has_scientist_signal):
        intent = "architecture"
    elif analyst_matches and has_scientist_signal:
        intent = "mixed"
    elif has_scientist_signal:
        intent = "data_science"
    elif analyst_matches:
        intent = next(i for i in _ANALYST_PRIORITY if i in analyst_matches)
    else:
        intent = "analytics"

    if intent == "data_science":
        recommended_agent = "Data Scientist Agent"
        reason = "The request focuses on modeling, prediction, or ML use cases."
    elif intent == "dashboard":
        recommended_agent = "Data Analyst Agent"
        reason = "The user is asking for dashboard and KPI design."
    elif intent in ("sql", "analytics", "data_quality"):
        recommended_agent = "Data Analyst Agent"
        reason = "The request focuses on business analysis, KPIs, SQL, or data quality."
    elif intent == "architecture":
        recommended_agent = "Supervisor Agent"
        reason = "The request is about overall system or pipeline design."
    else:
        recommended_agent = "Data Analyst Agent and Data Scientist Agent"
        reason = "The request spans multiple areas of analysis."

    return {
        "intent": intent,
        "recommended_agent": recommended_agent,
        "reason": reason,
    }


_STEP_TEMPLATES = {
    "analytics": [
        "Ask Data Analyst Agent to profile the dataset.",
        "Ask Data Analyst Agent to suggest dashboard KPIs.",
        "Combine outputs into a final answer.",
    ],
    "data_science": [
        "Ask Data Scientist Agent to identify ML use cases.",
        "Ask Data Scientist Agent to suggest feature engineering ideas.",
        "Ask Data Scientist Agent to flag data risks.",
        "Combine outputs into a final answer.",
    ],
    "sql": [
        "Ask Data Analyst Agent to validate the SQL query for safety.",
        "Ask Data Analyst Agent to run the query and explain the result.",
        "Combine outputs into a final answer.",
    ],
    "dashboard": [
        "Ask Data Analyst Agent to profile the dataset.",
        "Ask Data Analyst Agent to generate a dashboard layout.",
        "Combine outputs into a final answer.",
    ],
    "data_quality": [
        "Ask Data Analyst Agent to profile the dataset.",
        "Ask Data Analyst Agent to detect data quality issues.",
        "Combine outputs into a final answer.",
    ],
    "architecture": [
        "Review current system architecture and constraints.",
        "Propose an updated architecture.",
        "Combine outputs into a final answer.",
    ],
    "mixed": [
        "Ask Data Analyst Agent to profile the dataset.",
        "Ask Data Analyst Agent to suggest dashboard KPIs.",
        "Ask Data Scientist Agent to identify ML use cases.",
        "Combine both outputs into a final answer.",
    ],
}


def create_agent_work_plan(request: str, intent: str | None = None) -> dict[str, Any]:
    """Generate a step-by-step work plan for the agents based on the request intent."""
    if intent is None:
        intent = classify_user_request(request)["intent"]
    steps = list(_STEP_TEMPLATES.get(intent, _STEP_TEMPLATES["mixed"]))
    return {"steps": steps}


def summarize_chat_history(messages: list[str], max_sentences: int = 4) -> str:
    """Compress previous chat messages into a short summary.

    Uses a lightweight heuristic (most recent + most information-dense
    sentences) rather than calling an LLM, so it works with zero extra cost.
    """
    if not messages:
        return "No prior conversation."

    flattened: list[str] = []
    for m in messages:
        if isinstance(m, dict):
            flattened.append(str(m.get("content", "")))
        else:
            flattened.append(str(m))

    text = " ".join(flattened)
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]

    if len(sentences) <= max_sentences:
        summary_sentences = sentences
    else:
        # Keep the earliest sentence (sets context) and the most recent ones.
        summary_sentences = [sentences[0]] + sentences[-(max_sentences - 1):]

    return " ".join(summary_sentences)


def validate_final_response_structure(response_text: str) -> dict[str, Any]:
    """Check whether the final response contains the required sections."""
    missing = [section for section in REQUIRED_RESPONSE_SECTIONS
               if section.lower() not in response_text.lower()]
    return {
        "is_valid": len(missing) == 0,
        "required_sections": REQUIRED_RESPONSE_SECTIONS,
        "missing_sections": missing,
    }


def estimate_context_usage(text: str, context_window: int = 8192) -> dict[str, Any]:
    """Estimate how much of the model context window a piece of text would use.

    Uses the common ~4 characters-per-token heuristic for English text since
    no tokenizer call is available at the function-tool layer.
    """
    estimated_tokens = max(1, round(len(text) / 4))
    usage_percent = round((estimated_tokens / context_window) * 100, 2)
    return {
        "estimated_input_tokens": estimated_tokens,
        "context_window": context_window,
        "usage_percent": usage_percent,
    }


def get_crewai_tools() -> list:
    """Wrap the plain functions above as CrewAI tools for agent use."""
    from crewai.tools import tool

    @tool("classify_user_request")
    def _classify_user_request(request: str) -> str:
        """Classify a user request into an intent category (analytics, data_science,
        sql, dashboard, data_quality, architecture, mixed) and recommend which
        specialist agent should handle it."""
        return json.dumps(classify_user_request(request))

    @tool("create_agent_work_plan")
    def _create_agent_work_plan(request: str, intent: str = "") -> str:
        """Generate a step-by-step work plan describing which agents should be
        called and in what order for a given user request."""
        return json.dumps(create_agent_work_plan(request, intent or None))

    @tool("summarize_chat_history")
    def _summarize_chat_history(messages_json: str) -> str:
        """Compress previous conversation messages (given as a JSON list of
        strings) into a short summary to keep the context window small."""
        messages = json.loads(messages_json) if messages_json else []
        return summarize_chat_history(messages)

    @tool("validate_final_response_structure")
    def _validate_final_response_structure(response_text: str) -> str:
        """Check whether a final response contains the required sections:
        Direct Answer, Architecture, Tools Used, Step-by-Step Plan, Risks,
        Final Recommendation."""
        return json.dumps(validate_final_response_structure(response_text))

    @tool("estimate_context_usage")
    def _estimate_context_usage(text: str, context_window: int = 8192) -> str:
        """Estimate how much of the model's context window a piece of text
        would consume."""
        return json.dumps(estimate_context_usage(text, context_window))

    return [
        _classify_user_request,
        _create_agent_work_plan,
        _summarize_chat_history,
        _validate_final_response_structure,
        _estimate_context_usage,
    ]
