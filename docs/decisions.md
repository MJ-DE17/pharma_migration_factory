# Decisions log

1. **Ingestion approach (R4):** Manifest-driven batch ingestion (`ctl_batch_manifest` + SHA-256 content hash + `read_files`/PySpark with raw string preservation + `_rescued_data` JSON) instead of Auto Loader. Reason: deterministic batch order (`products B00k` before `sales_events B00k`), explicit F1 duplicate-file skip (`B006`), explicit F7 simulated transient retry (`B002`), and zero checkpoint state drift during idempotent re-runs.
2. **Upsert approach (R5):** Plain Delta `MERGE INTO` (`WHEN MATCHED AND src.change_ts > tgt.change_ts THEN UPDATE SET * WHEN NOT MATCHED THEN INSERT *`). Reason: full control over exact `inserted / updated / superseded_stale` accounting in `recon_results`.
3. **Volume root path:** Already-uploaded files live at `/Volumes/manasadevi_j/pharma_migration/raw_data/data` (containing `control/` and `landing/`). Parameterized via bundle variable `volume_root` so notebooks never hard-code paths.
4. **Schema layout (4 schemas):** `pharma_migration` (volume `raw_data`, `ctl_*`, ops tables, `batch_history`), `bronze` (`bronze_*`), `silver` (`silver_*`, `quarantine_records`), `gold` (`gold_*` tables & views). All notebooks use fully qualified three-part names via helper `T(layer, table)` — never `USE SCHEMA`.
5. **CLI profile vs bundle target:** CLI profile is `hackathonn` (double `n`); bundle target name stays `hackathon`. Wrapped in `dev.ps1` without reading `.env`.
6. **File access API:** Legacy `dbfs:/Volumes/...` API is disabled for non-admin users; use UC Files API (`/api/2.0/fs/...`) from CLI and `/Volumes/...` POSIX paths inside notebooks.
7. **Notebooks format:** `.ipynb` (Python default, SQL via `spark.sql(f"""...""")` with `T(layer, table)`), ordered `00_setup` through `09_validation_trace`.
