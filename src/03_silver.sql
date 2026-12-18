-- Databricks notebook source
-- MAGIC %md
-- MAGIC # 03_silver
-- MAGIC **Purpose:** Clean data, compute cost per run, quarantine bad rows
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
