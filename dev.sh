#!/usr/bin/env bash
# Usage: ./dev.sh validate | deploy | run | destroy
set -e
[ -f .env ] && set -a && . ./.env && set +a
P=${DATABRICKS_PROFILE:-practice}; T=${BUNDLE_TARGET:-practice}
case "$1" in
  validate) databricks bundle validate -t "$T" -p "$P" ;;
  deploy)   databricks bundle deploy   -t "$T" -p "$P" ;;
  run)      databricks bundle run pipeline_cost_job -t "$T" -p "$P" ;;
  destroy)  databricks bundle destroy  -t "$T" -p "$P" ;;
  *) echo "Usage: ./dev.sh validate|deploy|run|destroy" ;;
esac
