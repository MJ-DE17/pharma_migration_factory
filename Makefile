BUNDLE_DIR := hackathon
TARGET ?= dev
PROFILE ?=

PROFILE_FLAG := $(if $(PROFILE),-p $(PROFILE),)

.PHONY: install lint test validate deploy run integration check

install:
	cd $(BUNDLE_DIR) && uv sync --dev

lint:
	cd $(BUNDLE_DIR) && uv run ruff check src/dbx_project tests/unit tests/integration tests/conftest.py
	cd $(BUNDLE_DIR) && uv run ruff format --check src/dbx_project tests/unit tests/integration tests/conftest.py

test:
	cd $(BUNDLE_DIR) && uv run pytest tests/unit

validate:
	DATABRICKS_CONFIG_PROFILE=$(PROFILE) bash scripts/validate.sh $(TARGET)

deploy:
	@if [ "$(TARGET)" = "prod" ]; then echo "Refusing agent/default prod deploy. Human only."; exit 1; fi
	cd $(BUNDLE_DIR) && databricks bundle deploy -t $(TARGET) $(PROFILE_FLAG)

run:
	@if [ "$(TARGET)" = "prod" ]; then echo "Refusing agent/default prod run. Human only."; exit 1; fi
	cd $(BUNDLE_DIR) && databricks bundle run medallion_job -t $(TARGET) $(PROFILE_FLAG)

integration:
	cd $(BUNDLE_DIR) && uv run pytest -m integration

check: lint test validate
