"""Pure DataFrame transforms for the gold layer."""

from __future__ import annotations

from pyspark.sql import DataFrame
from pyspark.sql import functions as F


def to_gold_event_counts(df: DataFrame) -> DataFrame:
    """Aggregate deduplicated event counts by event_type."""
    return df.groupBy("event_type").agg(F.count(F.lit(1)).alias("event_count")).orderBy("event_type")
