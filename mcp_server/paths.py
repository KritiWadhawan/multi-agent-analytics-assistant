"""Shared, safety-conscious path resolution for the MCP server.

All MCP tools that touch the filesystem must resolve paths through
`resolve_sample_data_path` so that:
  - only files inside mcp_server/sample_data/ can ever be read
  - path traversal (e.g. "../../secrets.csv") is rejected
  - only allow-listed file extensions are accepted
  - oversized files are rejected before being loaded into memory
"""
import os

SAMPLE_DATA_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "sample_data"))
ALLOWED_EXTENSIONS = {".csv", ".parquet"}
MAX_FILE_SIZE_BYTES = 50 * 1024 * 1024  # 50 MB


class UnsafeFileAccessError(ValueError):
    pass


def resolve_sample_data_path(file_name: str) -> str:
    """Resolve a user-supplied file name to an absolute path inside sample_data.

    Raises UnsafeFileAccessError for path traversal, disallowed extensions,
    missing files, or files that exceed the size limit.
    """
    if not file_name or os.path.isabs(file_name):
        raise UnsafeFileAccessError(f"Invalid file name: {file_name!r}")

    candidate = os.path.abspath(os.path.join(SAMPLE_DATA_DIR, file_name))

    if os.path.commonpath([candidate, SAMPLE_DATA_DIR]) != SAMPLE_DATA_DIR:
        raise UnsafeFileAccessError("File access outside the sample_data folder is not allowed.")

    ext = os.path.splitext(candidate)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise UnsafeFileAccessError(f"File extension '{ext}' is not allowed. Allowed: {ALLOWED_EXTENSIONS}")

    if not os.path.exists(candidate):
        raise UnsafeFileAccessError(f"File not found: {file_name}")

    if os.path.getsize(candidate) > MAX_FILE_SIZE_BYTES:
        raise UnsafeFileAccessError("File exceeds the maximum allowed size (50 MB).")

    return candidate
