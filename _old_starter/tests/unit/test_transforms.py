"""Unit tests for pure bronze, silver, and gold DataFrame transforms."""

from __future__ import annotations

from pyspark.sql import SparkSession
from pyspark.sql.types import StringType, StructField, StructType

from dbx_project.bronze.transforms import to_bronze_events
from dbx_project.gold.transforms import to_gold_event_counts
from dbx_project.silver.transforms import to_silver_events

EVENT_SCHEMA = StructType(
    [
        StructField("event_id", StringType(), True),
        StructField("event_type", StringType(), True),
        StructField("event_ts", StringType(), True),
        StructField("channel", StringType(), True),
    ]
)


def test_bronze_adds_metadata_columns(spark: SparkSession) -> None:
    raw = spark.createDataFrame([("e1", "click", "2026-12-18T10:00:00Z", "web")], EVENT_SCHEMA)
    result = to_bronze_events(raw, source="unit_test")

    assert "_ingested_at" in result.columns
    assert "_source" in result.columns
    rows = result.collect()
    assert len(rows) == 1
    assert rows[0]["_source"] == "unit_test"


def test_bronze_handles_empty_frame(spark: SparkSession) -> None:
    empty = spark.createDataFrame([], EVENT_SCHEMA)
    result = to_bronze_events(empty, source="unit_test")
    assert result.count() == 0
    assert {"_ingested_at", "_source"}.issubset(result.columns)


def test_silver_cleans_nulls_and_deduplicates(spark: SparkSession) -> None:
    data = [
        ("evt-1", " Click ", "2026-12-18T10:00:00Z", "Web"),
        ("evt-2", "VIEW", "2026-12-18T10:01:00Z", None),
        ("evt-2", "VIEW", "2026-12-18T10:01:00Z", None),
        (None, "click", "2026-12-18T10:02:00Z", "web"),
        ("evt-3", None, "2026-12-18T10:03:00Z", "api"),
        ("  ", "click", "2026-12-18T10:04:00Z", "api"),
    ]
    bronze = to_bronze_events(spark.createDataFrame(data, EVENT_SCHEMA), source="unit_test")
    result = to_silver_events(bronze)
    rows = {r["event_id"]: r for r in result.collect()}

    assert set(rows.keys()) == {"evt-1", "evt-2"}
    assert rows["evt-1"]["event_type"] == "click"
    assert rows["evt-1"]["channel"] == "web"
    assert rows["evt-2"]["event_type"] == "view"
    assert rows["evt-2"]["channel"] == "unknown"


def test_silver_handles_empty_frame(spark: SparkSession) -> None:
    bronze = to_bronze_events(spark.createDataFrame([], EVENT_SCHEMA), source="unit_test")
    assert to_silver_events(bronze).count() == 0


def test_gold_aggregates_event_counts(spark: SparkSession) -> None:
    data = [
        ("evt-1", "click", "2026-12-18T10:00:00Z", "web"),
        ("evt-2", "click", "2026-12-18T10:01:00Z", "mobile"),
        ("evt-3", "view", "2026-12-18T10:02:00Z", "web"),
    ]
    silver = to_silver_events(to_bronze_events(spark.createDataFrame(data, EVENT_SCHEMA), source="unit_test"))
    rows = to_gold_event_counts(silver).collect()

    assert [(r["event_type"], r["event_count"]) for r in rows] == [("click", 2), ("view", 1)]


def test_gold_handles_empty_frame(spark: SparkSession) -> None:
    silver = to_silver_events(to_bronze_events(spark.createDataFrame([], EVENT_SCHEMA), source="unit_test"))
    result = to_gold_event_counts(silver)
    assert result.count() == 0
    assert result.columns == ["event_type", "event_count"]
