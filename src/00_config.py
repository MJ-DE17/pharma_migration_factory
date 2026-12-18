# Databricks notebook source
# MAGIC %md
# MAGIC # 00_config
# MAGIC **Purpose:** Create schema, volume and settings table (thresholds, prices)
# MAGIC **Input tables:** TODO
# MAGIC **Output tables:** TODO

# COMMAND ----------

# Step 0: Read settings. The job passes catalog and schema; defaults are for manual runs.
dbutils.widgets.text("catalog", "main")
dbutils.widgets.text("schema", "your_name_schema")
CATALOG = dbutils.widgets.get("catalog")
SCHEMA = dbutils.widgets.get("schema")
spark.sql(f"USE CATALOG {CATALOG}")
spark.sql(f"USE SCHEMA {SCHEMA}")
VOLUME_PATH = f"/Volumes/{CATALOG}/{SCHEMA}/raw_data"

# COMMAND ----------

# Step 1: TODO
