"""Pure DataFrame transforms for the silver layer."""

from __future__ import annotations

from pyspark.sql import DataFrame
from pyspark.sql import functions as F


def to_silver_events(df: DataFrame) -> DataFrame:
    """Clean, normalize, type-cast, filter null keys, and deduplicate bronze events."""
    return (
        df.filter(F.col("event_id").isNotNull() & F.col("event_type").isNotNull())
        .withColumn("event_id", F.trim(F.col("event_id")))
        .withColumn("event_type", F.lower(F.trim(F.col("event_type"))))
        .withColumn("channel", F.coalesce(F.lower(F.trim(F.col("channel"))), F.lit("unknown")))
        .withColumn("event_ts", F.to_timestamp(F.col("event_ts")))
        .filter((F.col("event_id") != "") & (F.col("event_type") != ""))
        .dropDuplicates(["event_id"])
    )
