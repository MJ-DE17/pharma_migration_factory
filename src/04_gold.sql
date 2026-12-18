-- Databricks notebook source
-- MAGIC %md
-- MAGIC # 04_gold
-- MAGIC **Purpose:** KPIs, anomalies, recommendation rules, SLA guardrail
-- MAGIC **Input tables:** TODO
-- MAGIC **Output tables:** TODO

-- COMMAND ----------

-- Step 0: Read settings. The job passes catalog and schema; defaults are for manual runs.
CREATE WIDGET TEXT catalog DEFAULT 'main';
CREATE WIDGET TEXT schema DEFAULT 'your_name_schema';

-- COMMAND ----------

USE CATALOG IDENTIFIER(:catalog);
USE SCHEMA IDENTIFIER(:schema);

-- COMMAND ----------

-- Step 1: TODO
