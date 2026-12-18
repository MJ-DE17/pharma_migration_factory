# Databricks notebook source
# MAGIC %md
# MAGIC # 05_ai_summary
# MAGIC **Purpose:** AI explains flagged workloads; numbers come from SQL only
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
