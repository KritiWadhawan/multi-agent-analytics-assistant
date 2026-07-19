"""MCP Tool 5: mcp_generate_kpi_catalog"""
from typing import Any

_KPI_CATALOGS = {
    "ecommerce": [
        {"name": "Conversion Rate", "formula": "orders / sessions", "grain": "daily",
         "business_use": "Tracks funnel effectiveness"},
        {"name": "Average Order Value", "formula": "revenue / orders", "grain": "daily",
         "business_use": "Tracks basket size trends"},
        {"name": "Repeat Purchase Rate", "formula": "repeat_customers / total_customers", "grain": "monthly",
         "business_use": "Tracks customer loyalty"},
        {"name": "Order Cancellation Rate", "formula": "cancelled_orders / total_orders", "grain": "daily",
         "business_use": "Tracks fulfillment and satisfaction issues"},
    ],
    "saas": [
        {"name": "Monthly Recurring Revenue", "formula": "sum(active_subscription_value)", "grain": "monthly",
         "business_use": "Tracks predictable revenue"},
        {"name": "Churn Rate", "formula": "churned_customers / total_customers", "grain": "monthly",
         "business_use": "Tracks customer retention health"},
        {"name": "Customer Acquisition Cost", "formula": "sales_marketing_spend / new_customers", "grain": "monthly",
         "business_use": "Tracks efficiency of growth spend"},
    ],
    "events": [
        {"name": "Daily Active Users", "formula": "count(distinct customer_id) where event_date = today",
         "grain": "daily", "business_use": "Tracks product engagement"},
        {"name": "Session Duration", "formula": "avg(session_end - session_start)", "grain": "daily",
         "business_use": "Tracks depth of engagement"},
        {"name": "Event Error Rate", "formula": "error_events / total_events", "grain": "daily",
         "business_use": "Tracks product reliability"},
    ],
}

_DEFAULT_CATALOG = [
    {"name": "Total Volume", "formula": "count(*)", "grain": "daily", "business_use": "Tracks overall activity"},
    {"name": "Growth Rate", "formula": "(current_period - previous_period) / previous_period", "grain": "monthly",
     "business_use": "Tracks momentum"},
]


def mcp_generate_kpi_catalog(domain: str, columns: list[str] | None = None) -> dict[str, Any]:
    """Generate a KPI catalog (name, formula, grain, business use) for a domain."""
    catalog = _KPI_CATALOGS.get(domain.lower(), _DEFAULT_CATALOG)
    return {"domain": domain, "kpis": catalog}
