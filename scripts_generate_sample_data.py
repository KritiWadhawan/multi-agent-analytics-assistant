"""One-off script used to generate the sample_data CSV files.
Run: python scripts_generate_sample_data.py
Kept in the repo root for reproducibility; not part of the app runtime.
"""
import random
from datetime import datetime, timedelta

import pandas as pd

random.seed(42)

OUT_DIR = "mcp_server/sample_data"

# ---------------------------------------------------------------- customers
n_customers = 300
customer_ids = [f"C{str(i).zfill(4)}" for i in range(1, n_customers + 1)]
segments = ["new", "returning", "vip", "churn_risk"]
countries = ["US", "UK", "IN", "DE", "CA", "AU"]

customers = []
for cid in customer_ids:
    customers.append({
        "customer_id": cid,
        "signup_date": (datetime(2023, 1, 1) + timedelta(days=random.randint(0, 700))).date().isoformat(),
        "country": random.choice(countries),
        "segment": random.choice(segments),
        "age": random.choice([random.randint(18, 75), None if random.random() < 0.03 else random.randint(18, 75)]),
        "lifetime_value": round(random.uniform(0, 5000), 2),
    })
# inject a few duplicate rows
customers.extend(customers[:5])
df_customers = pd.DataFrame(customers)
df_customers.to_csv(f"{OUT_DIR}/customers_sample.csv", index=False)

# ------------------------------------------------------------- transactions
n_tx = 2000
statuses = ["completed", "completed", "completed", "cancelled", "refunded"]
rows = []
for i in range(1, n_tx + 1):
    cust = random.choice(customer_ids)
    order_date = datetime(2024, 1, 1) + timedelta(days=random.randint(0, 540), hours=random.randint(0, 23))
    revenue = round(random.uniform(5, 500), 2)
    if random.random() < 0.01:
        revenue = -revenue  # bad data: negative revenue
    rows.append({
        "order_id": f"O{str(i).zfill(5)}",
        "customer_id": cust,
        "order_date": order_date.isoformat(),
        "revenue": revenue if random.random() > 0.02 else None,  # missing values
        "status": random.choice(statuses),
        "product_category": random.choice(["electronics", "apparel", "home", "beauty", "sports"]),
    })
rows.extend(rows[:15])  # duplicates
df_tx = pd.DataFrame(rows)
df_tx.to_csv(f"{OUT_DIR}/transactions_sample.csv", index=False)

# ------------------------------------------------------------------- events
n_events = 5000
event_types = ["page_view", "click", "login", "logout", "add_to_cart", "purchase", "error"]
rows = []
for i in range(1, n_events + 1):
    cust = random.choice(customer_ids)
    ts = datetime(2024, 6, 1) + timedelta(minutes=random.randint(0, 60 * 24 * 30))
    rows.append({
        "event_id": f"E{str(i).zfill(6)}",
        "customer_id": cust,
        "event_type": random.choice(event_types),
        "event_timestamp": ts.isoformat(),
        "session_id": f"S{random.randint(1, 900)}",
        "device": random.choice(["mobile", "desktop", "tablet"]),
        "duration_ms": random.choice([random.randint(50, 60000), None if random.random() < 0.02 else random.randint(50, 60000)]),
    })
df_events = pd.DataFrame(rows)
df_events.to_csv(f"{OUT_DIR}/events_sample.csv", index=False)

print("Sample data written to", OUT_DIR)
print("customers:", df_customers.shape, "transactions:", df_tx.shape, "events:", df_events.shape)
