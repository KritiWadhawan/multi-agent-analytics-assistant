"""MCP Tool 1: mcp_profile_csv"""
import json
from typing import Any

import pandas as pd

from mcp_server.paths import resolve_sample_data_path


def mcp_profile_csv(file_name: str) -> dict[str, Any]:
    """Read a CSV file from the sample_data folder and return profiling information."""
    path = resolve_sample_data_path(file_name)
    df = pd.read_csv(path)

    return {
        "rows": int(len(df)),
        "columns": int(len(df.columns)),
        "missing_values": {col: int(n) for col, n in df.isna().sum().items() if n > 0},
        "duplicates": int(df.duplicated().sum()),
        "data_types": {col: str(dtype) for col, dtype in df.dtypes.items()},
        "sample_rows": json.loads(df.head(5).to_json(orient="records")),
    }
