"""Pure DataFrame transforms for the bronze layer."""

from __future__ import annotations

from pyspark.sql import DataFrame
from pyspark.sql import functions as F


def to_bronze_events(df: DataFrame, source: str) -> DataFrame:
    """Attach standard bronze ingestion metadata without mutating raw fields."""
    return df.withColumn("_ingested_at", F.current_timestamp()).withColumn("_source", F.lit(source))
