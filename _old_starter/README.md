# hackathon

Databricks Asset Bundle (`dev` default target) containing the medallion pipeline notebooks and tested `dbx_project` Python package.

## Layout

* `src/dbx_project/`: Shared helpers (`common/`), pure unit-tested DataFrame transforms (`transforms.py`), and medallion notebooks (`bronze/bronze.ipynb`, `silver/silver.ipynb`, `gold/gold.ipynb`).
* `src/00_config.ipynb`–`06_validation.ipynb`: Pipeline cost starter notebooks for `resources/pipeline_cost_job.job.yml`.
* `resources/`: DAB job definitions (`jobs.yml`, `pipeline_cost_job.job.yml`).
* `tests/`: Unit tests (`tests/unit/`) and dev integration tests (`tests/integration/`).
* `fixtures/`: Sample data fixtures for testing.

## Local Workflow

Run from `hackathon/`:

```powershell
uv sync --dev
uv run ruff check src/dbx_project tests/unit tests/integration tests/conftest.py
uv run ruff format --check src/dbx_project tests/unit tests/integration tests/conftest.py
uv run pytest tests/unit -v
uv build --wheel
databricks bundle validate -t dev
```
