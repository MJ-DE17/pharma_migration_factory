"""Unit tests for dbx_project.common helpers (no Spark or workspace required)."""

from __future__ import annotations

import logging
from types import SimpleNamespace

import pytest

from dbx_project.common.config import AppConfig, parse_config
from dbx_project.common.logging import get_logger
from dbx_project.common.secrets import get_secret


def test_app_config_table_formats_qualified_name() -> None:
    cfg = AppConfig(catalog="my_cat", schema="my_schema", secret_scope="my_scope")
    assert cfg.table("bronze_events") == "`my_cat`.`my_schema`.`bronze_events`"


@pytest.mark.parametrize("bad_name", ["", "schema.table"])
def test_app_config_table_rejects_invalid_name(bad_name: str) -> None:
    cfg = AppConfig(catalog="my_cat", schema="my_schema", secret_scope="my_scope")
    with pytest.raises(ValueError, match="unqualified table name"):
        cfg.table(bad_name)


def test_parse_config_reads_cli_args() -> None:
    cfg = parse_config(["--catalog", "cat_dev", "--schema", "sch_dev", "--secret-scope", "sec_dev"])
    assert cfg == AppConfig(catalog="cat_dev", schema="sch_dev", secret_scope="sec_dev")


def test_get_secret_uses_dbutils_when_provided() -> None:
    fake_dbutils = SimpleNamespace(secrets=SimpleNamespace(get=lambda scope, key: f"{scope}:{key}:val"))
    assert get_secret("my-scope", "api-token", dbutils=fake_dbutils) == "my-scope:api-token:val"


def test_get_secret_falls_back_to_env_var(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("API_TOKEN", "from-env")
    assert get_secret("my-scope", "api-token", dbutils=object()) == "from-env"


def test_get_secret_raises_when_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("MISSING_KEY", raising=False)
    with pytest.raises(RuntimeError, match="MISSING_KEY"):
        get_secret("my-scope", "missing-key", dbutils=object())


def test_get_logger_is_idempotent() -> None:
    logger_a = get_logger("dbx_project.test")
    logger_b = get_logger("dbx_project.test")
    assert logger_a is logger_b
    assert logger_a.level == logging.INFO
    assert len(logger_a.handlers) == 1
