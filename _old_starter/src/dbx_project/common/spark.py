"""SparkSession helper for Databricks runtime and local execution."""

from __future__ import annotations

from pyspark.sql import SparkSession


def get_spark(app_name: str = "dbx_project") -> SparkSession:
    """Return the active SparkSession or create a local session."""
    return SparkSession.builder.appName(app_name).getOrCreate()
