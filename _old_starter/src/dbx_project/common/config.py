"""Runtime configuration passed via bundle variables -> job parameters."""

from __future__ import annotations

import argparse
from collections.abc import Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class AppConfig:
    """Environment-agnostic pipeline configuration."""

    catalog: str
    schema: str
    secret_scope: str

    def table(self, name: str) -> str:
        """Return a fully-qualified, backtick-quoted Unity Catalog table name."""
        if not name or "." in name:
            raise ValueError(f"Expected an unqualified table name, got: {name!r}")
        return f"`{self.catalog}`.`{self.schema}`.`{name}`"


def parse_config(argv: Sequence[str] | None = None) -> AppConfig:
    """Parse CLI arguments passed by the Databricks job."""
    parser = argparse.ArgumentParser(description="Databricks medallion task configuration")
    parser.add_argument("--catalog", required=True, help="Unity Catalog catalog name")
    parser.add_argument("--schema", required=True, help="Unity Catalog schema name")
    parser.add_argument("--secret-scope", required=True, help="Databricks secret scope name")
    args = parser.parse_args(argv)
    return AppConfig(
        catalog=args.catalog,
        schema=args.schema,
        secret_scope=args.secret_scope,
    )
