"""Shared helpers for DE-058 Pharma Historical Data Migration Factory.

All table references MUST go through T(layer, table) so notebooks always use
fully qualified three-part Unity Catalog names and never rely on USE SCHEMA.
"""

from __future__ import annotations

import hashlib
import json
import uuid
from datetime import datetime, timezone
from typing import Any


def read_factory_params(dbutils: Any) -> dict[str, str]:
    """Read required bundle/job parameters as widgets with safe defaults for interactive use."""
    defaults = {
        "catalog": "",
        "control_schema": "pharma_migration",
        "bronze_schema": "bronze",
        "silver_schema": "silver",
        "gold_schema": "gold",
        "volume_root": "",
    }
    params: dict[str, str] = {}
    for key, default in defaults.items():
        try:
            dbutils.widgets.text(key, default)
        except Exception:
            pass
        val = dbutils.widgets.get(key).strip()
        if not val:
            raise ValueError(f"Required job parameter/widget '{key}' is empty.")
        params[key] = val
    return params


def make_table_resolver(params: dict[str, str]):
    """Return T(layer, table) -> `catalog`.`schema`.`table`."""
    schema_map = {
        "control": params["control_schema"],
        "pharma_migration": params["control_schema"],
        "bronze": params["bronze_schema"],
        "silver": params["silver_schema"],
        "gold": params["gold_schema"],
    }
    catalog = params["catalog"]

    def T(layer: str, table: str) -> str:
        if layer not in schema_map:
            raise ValueError(f"Unknown schema layer '{layer}'. Expected one of {sorted(schema_map)}")
        return f"`{catalog}`.`{schema_map[layer]}`.`{table}`"

    return T


def get_run_id(dbutils: Any) -> str:
    """Use Lakeflow job run_id when available, else generate a deterministic-format UUID."""
    try:
        ctx = json.loads(
            dbutils.notebook.entry_point.getDbutils().notebook().getContext().toJson()
        )
        run_id = (
            ctx.get("tags", {}).get("multitaskParentRunId")
            or ctx.get("tags", {}).get("runId")
            or ctx.get("currentRunId", {}).get("id")
        )
        if run_id:
            return str(run_id)
    except Exception:
        pass
    return f"manual-{uuid.uuid4().hex[:12]}"


def sha256_file(path: str) -> str:
    """Compute SHA-256 hex digest of a local/Volume POSIX file."""
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def sql_literal(value: Any) -> str:
    """Safely escape a scalar for inline Spark SQL INSERT VALUES."""
    if value is None:
        return "NULL"
    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"
    if isinstance(value, (int, float)):
        return str(value)
    text = str(value).replace("\\", "\\\\").replace("'", "\\'")
    return f"'{text}'"


def log_run(
    spark: Any,
    T: Any,
    run_id: str,
    batch_id: str | None,
    step: str,
    level: str,
    message: str,
    attempt: int = 1,
    details: dict[str, Any] | None = None,
) -> None:
    """Append one structured event to run_log."""
    details_json = json.dumps(details or {}, default=str)
    spark.sql(
        f"""
        INSERT INTO {T("control", "run_log")}
        (run_id, batch_id, step, level, message, attempt, ts, details)
        VALUES (
            {sql_literal(run_id)},
            {sql_literal(batch_id)},
            {sql_literal(step)},
            {sql_literal(level)},
            {sql_literal(message)},
            {int(attempt)},
            current_timestamp(),
            {sql_literal(details_json)}
        )
        """
    )


def upsert_exception(
    spark: Any,
    T: Any,
    *,
    exception_id: str,
    batch_id: str,
    dataset: str,
    exception_type: str,
    rule_id: str,
    affected_records: int,
    value_at_risk_usd: float,
    risk_score: float,
    priority: float,
    evidence: dict[str, Any],
    recommended_action: str,
    status: str = "OPEN",
) -> None:
    """Idempotently upsert a deterministic exception record keyed by exception_id."""
    evidence_json = json.dumps(evidence, sort_keys=True, default=str)
    evidence_hash = hashlib.sha256(evidence_json.encode("utf-8")).hexdigest()
    spark.sql(
        f"""
        MERGE INTO {T("control", "exceptions")} AS tgt
        USING (
            SELECT
                {sql_literal(exception_id)} AS exception_id,
                {sql_literal(batch_id)} AS batch_id,
                {sql_literal(dataset)} AS dataset,
                {sql_literal(exception_type)} AS exception_type,
                {sql_literal(rule_id)} AS rule_id,
                {int(affected_records)} AS affected_records,
                CAST({float(value_at_risk_usd)} AS DOUBLE) AS value_at_risk_usd,
                CAST({float(risk_score)} AS DOUBLE) AS risk_score,
                CAST({float(priority)} AS DOUBLE) AS priority,
                {sql_literal(evidence_json)} AS evidence,
                {sql_literal(evidence_hash)} AS evidence_hash,
                CAST(NULL AS STRING) AS ai_summary,
                CAST(NULL AS STRING) AS grounding_check,
                {sql_literal(recommended_action)} AS recommended_action,
                {sql_literal(status)} AS status
        ) AS src
        ON tgt.exception_id = src.exception_id
        WHEN MATCHED THEN UPDATE SET
            tgt.affected_records = src.affected_records,
            tgt.value_at_risk_usd = src.value_at_risk_usd,
            tgt.risk_score = src.risk_score,
            tgt.priority = src.priority,
            tgt.evidence = src.evidence,
            tgt.evidence_hash = src.evidence_hash,
            tgt.recommended_action = src.recommended_action,
            tgt.status = CASE WHEN tgt.status = 'RESOLVED' THEN tgt.status ELSE src.status END
        WHEN NOT MATCHED THEN INSERT *
        """
    )
