# Demo Script

## 1. Setup

```bash
ollama pull llama3.1
ollama serve            # if not already running
streamlit run app.py
```

## 2. Choose a dataset

In the left panel, select `events_sample.csv` from the sample datasets
dropdown (or upload your own CSV — it is saved into `mcp_server/sample_data/`
after validation).

## 3. Ask the final submission prompt

Paste this into the chat box:

> Analyze the events_sample.csv file. First profile the dataset, then
> identify data quality issues, suggest dashboard KPIs, recommend ML use
> cases, suggest feature engineering ideas, and provide a final
> implementation plan.

## 4. What to point out while the crew runs

- **Activity Timeline** (left panel): watch the Supervisor "thinking" and
  "delegating" events appear, followed by tool calls and results from the
  Data Analyst and Data Scientist agents.
- **Sidebar**: shows the active Ollama model, the 3 agents, all 15 function
  tools, all 10 MCP tools, a live context-window usage estimate, session
  metrics, and the delegation trace.

## 5. Final answer

The assistant's final message should contain all required sections: Direct
Answer, Dataset Summary, Data Quality Findings, Recommended KPIs,
Recommended Dashboard, ML Use Cases, Feature Engineering Ideas, Risks and
Limitations, Next Steps, Agent Work Summary.

## 6. Optional follow-ups to demo range

- "Is this SQL query safe? `SELECT * FROM events`" — shows
  `validate_sql_safety` / `mcp_validate_sql` warnings.
- "What ML problem type fits predicting customer churn?" — routes straight
  to the Data Scientist Agent.
- "Suggest a dashboard layout for the transactions data." — routes to the
  Data Analyst Agent only.
