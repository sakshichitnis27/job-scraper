#!/usr/bin/env bash
set -Eeuo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_DIR"

if [[ ! -d ".venv" ]]; then
  echo "Missing Python virtual environment: $PROJECT_DIR/.venv" >&2
  echo "Create it with: python3 -m venv .venv && .venv/bin/python -m pip install -r requirements.txt" >&2
  exit 2
fi

if [[ -f ".env" ]]; then
  set -a
  # shellcheck disable=SC1091
  source ".env"
  set +a
fi

LOG_LEVEL="${JOB_SCRAPER_LOG_LEVEL:-INFO}"
MAX_AGE_HOURS="${JOB_SCRAPER_RUN_MAX_AGE_HOURS:-26}"

exec "$PROJECT_DIR/.venv/bin/python" -m src.main \
  --company all \
  --max-age-hours "$MAX_AGE_HOURS" \
  --ignore-robots \
  --log-level "$LOG_LEVEL"
