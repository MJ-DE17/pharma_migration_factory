# Synthetic data for DE-058
Two sources, several ingestion batches. All values are synthetic.
- `landing/erp/products/B001..B005/*.csv`  (ERP, CSV, incremental extracts; B001 is the full load)
- `landing/distributor/sales_events/B001..B006/*.jsonl` (distributor feed, JSON lines; B006 is a re-delivery of B002)
- `control/` : metadata the pipeline may read (control totals from the legacy system, delivery schedule, fault injection, batch history, rule and dataset config seeds)
- `answer_key/` : planted faults and file hashes. For VALIDATION ONLY. The pipeline must not read these to make decisions.
Upload `landing/` and `control/` to the volume `raw_data` (keep the folder structure).
