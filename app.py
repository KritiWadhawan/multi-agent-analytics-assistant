"""Streamlit UI for the Multi-Agent Analytics Assistant.

Chat with a Supervisor Agent that delegates to a Data Analyst Agent and a
Data Scientist Agent, both backed by local function tools and a local MCP
server (analytics_mcp_server), all running on a local Ollama model.
"""
import os
import traceback
from datetime import datetime, timezone

import streamlit as st

from function_tools.supervisor_tools import estimate_context_usage
from mcp_server.paths import SAMPLE_DATA_DIR, MAX_FILE_SIZE_BYTES, ALLOWED_EXTENSIONS

st.set_page_config(page_title="Multi-Agent Analytics Assistant", layout="wide")

AGENT_LIST = ["Supervisor Agent", "Data Analyst Agent", "Data Scientist Agent"]

FUNCTION_TOOLS = {
    "Supervisor Agent": [
        "classify_user_request", "create_agent_work_plan", "summarize_chat_history",
        "validate_final_response_structure", "estimate_context_usage",
    ],
    "Data Analyst Agent": [
        "profile_dataframe", "suggest_kpi_metrics", "generate_dashboard_layout",
        "validate_sql_safety", "explain_query_result",
    ],
    "Data Scientist Agent": [
        "recommend_ml_problem_type", "suggest_feature_engineering", "detect_ml_data_risks",
        "recommend_evaluation_metrics", "create_ml_pipeline_plan",
    ],
}

MCP_TOOLS = [
    "mcp_profile_csv", "mcp_run_duckdb_query", "mcp_validate_sql",
    "mcp_detect_data_quality_issues", "mcp_generate_kpi_catalog",
    "mcp_recommend_ml_use_cases", "mcp_feature_engineering_suggestions",
    "mcp_anomaly_detection_summary", "mcp_create_data_dictionary",
    "mcp_generate_report_markdown",
]

EVENT_ICONS = {
    "thinking": "🤔", "reasoning": "🧠", "delegating": "🔀",
    "calling_function_tool": "🛠️", "calling_mcp_tool": "🔌",
    "tool_result": "✅", "final_answer": "🏁", "error": "⚠️",
}

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []  # list of {role, content}
if "activity_log" not in st.session_state:
    st.session_state.activity_log = []  # list of event dicts
if "debug_logs" not in st.session_state:
    st.session_state.debug_logs = []


def list_sample_datasets() -> list[str]:
    if not os.path.isdir(SAMPLE_DATA_DIR):
        return []
    return sorted(f for f in os.listdir(SAMPLE_DATA_DIR) if f.lower().endswith(".csv"))


def save_uploaded_file(uploaded_file) -> "str | None":
    """Validate and save an uploaded CSV into sample_data. Returns the safe
    file name on success, or None (with a UI error) on rejection."""
    ext = os.path.splitext(uploaded_file.name)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        st.error(f"File extension '{ext}' is not allowed. Allowed: {sorted(ALLOWED_EXTENSIONS)}")
        return None

    if uploaded_file.size > MAX_FILE_SIZE_BYTES:
        st.error(f"File exceeds the maximum allowed size ({MAX_FILE_SIZE_BYTES // (1024 * 1024)} MB).")
        return None

    safe_name = os.path.basename(uploaded_file.name).replace(" ", "_")
    dest_path = os.path.join(SAMPLE_DATA_DIR, safe_name)
    os.makedirs(SAMPLE_DATA_DIR, exist_ok=True)
    with open(dest_path, "wb") as f:
        f.write(uploaded_file.getbuffer())
    return safe_name


# --------------------------------------------------------------------- sidebar
with st.sidebar:
    st.header("Configuration")
    ollama_model = st.text_input("Ollama model", value=os.environ.get("OLLAMA_MODEL", "ollama/llama3.1"))
    ollama_base_url = st.text_input("Ollama base URL", value=os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434"))

    st.divider()
    st.subheader("Agents")
    for agent_name in AGENT_LIST:
        st.markdown(f"- {agent_name}")

    st.subheader("Function Tools")
    for agent_name, tools in FUNCTION_TOOLS.items():
        with st.expander(agent_name, expanded=False):
            for t in tools:
                st.markdown(f"- `{t}`")

    st.subheader("MCP Tools (analytics_mcp_server)")
    with st.expander(f"{len(MCP_TOOLS)} tools available", expanded=False):
        for t in MCP_TOOLS:
            st.markdown(f"- `{t}`")

    st.divider()
    st.subheader("Context Window Estimate")
    all_text = " ".join(m["content"] for m in st.session_state.chat_history)
    usage = estimate_context_usage(all_text, context_window=8192)
    st.progress(min(1.0, usage["usage_percent"] / 100))
    st.caption(f"{usage['estimated_input_tokens']} / {usage['context_window']} tokens "
               f"({usage['usage_percent']}%)")

    st.subheader("CrewAI Usage Metrics")
    st.metric("Turns this session", len([m for m in st.session_state.chat_history if m["role"] == "user"]))
    st.metric("Activity events logged", len(st.session_state.activity_log))

    st.subheader("Delegation Trace")
    delegations = [e for e in st.session_state.activity_log if e["type"] == "delegating"]
    if delegations:
        for e in delegations[-5:]:
            st.caption(f"{e['timestamp']} — {e['message']}")
    else:
        st.caption("No delegations yet.")

# ------------------------------------------------------------------- main UI
st.title("Multi-Agent Analytics Assistant")
st.caption("CrewAI + Ollama + Streamlit + Function Tools + Local MCP Server")

col_data, col_chat = st.columns([1, 2])

with col_data:
    st.subheader("Dataset")
    datasets = list_sample_datasets()
    selected_dataset = st.selectbox("Choose a sample dataset", datasets) if datasets else None

    uploaded = st.file_uploader("Or upload a CSV (saved to sample_data/)", type=["csv"])
    if uploaded is not None:
        saved_name = save_uploaded_file(uploaded)
        if saved_name:
            st.success(f"Saved as sample_data/{saved_name}")
            selected_dataset = saved_name

    if selected_dataset:
        st.caption(f"Active dataset: `{selected_dataset}`")

    st.subheader("Activity Timeline")
    timeline_container = st.container(height=350)
    with timeline_container:
        if not st.session_state.activity_log:
            st.caption("No activity yet. Ask a question to get started.")
        for event in st.session_state.activity_log:
            icon = EVENT_ICONS.get(event["type"], "•")
            st.markdown(f"{icon} **{event['type'].replace('_', ' ').title()}** — {event['message']}")

    if st.session_state.debug_logs:
        with st.expander("Debug logs"):
            for entry in st.session_state.debug_logs:
                st.code(entry, language="text")

with col_chat:
    st.subheader("Chat")
    for message in st.session_state.chat_history:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    prompt = st.chat_input("Ask about your dataset (e.g. profile it, suggest KPIs, recommend ML use cases)...")

    if prompt:
        if not selected_dataset:
            st.error("Please choose or upload a dataset before asking a question.")
        else:
            st.session_state.chat_history.append({"role": "user", "content": prompt})
            with st.chat_message("user"):
                st.markdown(prompt)

            def on_event(event: dict) -> None:
                st.session_state.activity_log.append(event)

            with st.chat_message("assistant"):
                with st.spinner("Supervisor Agent is coordinating the crew..."):
                    try:
                        from agents.crew_builder import build_llm, run_analytics_crew
                        from agents.mcp_client import mcp_tools_context

                        llm = build_llm(model=ollama_model, base_url=ollama_base_url)
                        with mcp_tools_context() as mcp_tools:
                            answer = run_analytics_crew(
                                user_request=prompt,
                                dataset_path=selected_dataset,
                                mcp_tools=mcp_tools,
                                llm=llm,
                                on_event=on_event,
                            )
                        st.markdown(answer)
                        st.session_state.chat_history.append({"role": "assistant", "content": answer})
                    except Exception as exc:  # noqa: BLE001 - safety boundary for the UI
                        friendly = ("Something went wrong while running the analytics crew. "
                                    "Check the debug logs in the left panel for details, and make "
                                    "sure Ollama is running locally with the selected model pulled.")
                        st.error(friendly)
                        st.session_state.debug_logs.append(
                            f"[{datetime.now(timezone.utc).isoformat()}] {exc}\n{traceback.format_exc()}"
                        )
                        st.session_state.activity_log.append({
                            "type": "error",
                            "message": str(exc),
                            "timestamp": datetime.now(timezone.utc).isoformat(),
                        })
