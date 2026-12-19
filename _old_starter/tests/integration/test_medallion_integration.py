"""Integration tests executed against a deployed Databricks dev environment."""

from __future__ import annotations

import os

import pytest
from databricks.sdk import WorkspaceClient


@pytest.mark.integration
def test_gold_event_counts_populated_in_dev() -> None:
    catalog = os.environ.get("DBX_CATALOG")
    schema = os.environ.get("DBX_SCHEMA")
    if not catalog or not schema:
        pytest.fail("Set DBX_CATALOG and DBX_SCHEMA to run integration tests against dev.")

    client = WorkspaceClient()
    warehouses = [w for w in client.warehouses.list() if w.id]
    assert warehouses, "No SQL warehouse available to verify deployed dev tables."

    table = f"`{catalog}`.`{schema}`.`gold_event_counts`"
    response = client.statement_execution.execute_statement(
        warehouse_id=warehouses[0].id,
        statement=f"SELECT COUNT(*) AS cnt FROM {table}",
        wait_timeout="30s",
    )
    assert response.result is not None and response.result.data_array is not None
    row_count = int(response.result.data_array[0][0])
    assert row_count > 0, f"Expected rows in {table}, found {row_count}"
