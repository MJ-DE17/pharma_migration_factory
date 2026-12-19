#!/usr/bin/env bash
set -euo pipefail

TARGET="${1:-dev}"
PROFILE="${DATABRICKS_CONFIG_PROFILE:-}"
BUNDLE_DIR="hackathon"

ARGS=(-t "$TARGET")
if [[ -n "$PROFILE" ]]; then
  ARGS+=(-p "$PROFILE")
fi

cd "$BUNDLE_DIR"
databricks bundle validate "${ARGS[@]}"
