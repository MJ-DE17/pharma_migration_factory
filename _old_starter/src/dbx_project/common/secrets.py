"""Secret retrieval helper. Never print or log returned values."""

from __future__ import annotations

import os


def get_secret(scope: str, key: str, dbutils: object | None = None) -> str:
    """Read a secret from Databricks secret scope, falling back to env vars locally.

    In Databricks jobs, pass ``dbutils`` or let the helper obtain it from
    ``databricks.sdk.runtime``. In local development, set an uppercase environment
    variable matching ``key`` (for example, via a gitignored ``.env`` file).
    """
    if dbutils is None:
        try:
            from databricks.sdk.runtime import dbutils as runtime_dbutils

            dbutils = runtime_dbutils
        except Exception:
            dbutils = None

    if dbutils is not None and hasattr(dbutils, "secrets"):
        return str(dbutils.secrets.get(scope=scope, key=key))

    env_name = key.upper().replace("-", "_")
    value = os.environ.get(env_name)
    if value is None:
        raise RuntimeError(f"Secret '{key}' not found in scope '{scope}' and env var '{env_name}' is not set.")
    return value
