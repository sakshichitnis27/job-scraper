SHELL := /bin/bash

WORKSPACE_ROOT := /home/app/ovo
PYTHON := $(WORKSPACE_ROOT)/.venv/bin/python

COMPANY ?= all
MAX_JOBS ?=
MAX_PAGES ?=
MAX_AGE_DAYS ?= 7
LOG_LEVEL ?= WARNING

RUN_ARGS := --company $(COMPANY) --max-age-days $(MAX_AGE_DAYS) --ignore-robots --log-level $(LOG_LEVEL)
ifneq ($(strip $(MAX_JOBS)),)
RUN_ARGS += --max-jobs $(MAX_JOBS)
endif
ifneq ($(strip $(MAX_PAGES)),)
RUN_ARGS += --max-pages $(MAX_PAGES)
endif

.DEFAULT_GOAL := help

.PHONY: help check-env setup test run run-all-links smoke-live smoke-live-strict latest

help:
	@printf "Targets:\n"
	@printf "  make check-env                    Verify shared ovo Python exists\n"
	@printf "  make run                          Run all companies, fresh jobs only\n"
	@printf "  make run COMPANY=apple            Run one company\n"
	@printf "  make run MAX_JOBS=25 MAX_PAGES=2  Run with local caps\n"
	@printf "  make run-all-links                Telegram all fresh jobs, not only matches\n"
	@printf "  make test                         Run pytest with the shared ovo venv\n"
	@printf "  make smoke-live                   Fetch up to 1 recent job per source and write a smoke report\n"
	@printf "  make smoke-live-strict            Same as smoke-live, but fail if any source has no eligible job\n"
	@printf "  make latest                       Print latest output counts and report path\n"

check-env:
	@test -x "$(PYTHON)" || { \
		printf "Missing shared Python: %s\n" "$(PYTHON)"; \
		printf "Create/manage the shared environment from %s only.\n" "$(WORKSPACE_ROOT)"; \
		exit 1; \
	}

setup: check-env
	@printf "Using shared Python: %s\n" "$(PYTHON)"
	@printf "Install/update dependencies from %s with: make deps\n" "$(WORKSPACE_ROOT)"

test: check-env
	$(PYTHON) -m pytest

run: check-env
	$(PYTHON) -m src.main $(RUN_ARGS)

run-all-links: check-env
	$(PYTHON) -m src.main $(RUN_ARGS) --notify-all-fresh

smoke-live: check-env
	$(PYTHON) -m src.smoke --max-age-days 365 --max-jobs 10 --max-pages 1 --ignore-robots

smoke-live-strict: check-env
	$(PYTHON) -m src.smoke --max-age-days 365 --max-jobs 10 --max-pages 1 --ignore-robots --fail-on-missing

latest: check-env
	$(PYTHON) -c 'import json; from pathlib import Path; root=Path("."); n=root/"data/normalized/latest.json"; m=root/"data/matched/matched_jobs.json"; r=root/"artifacts/run_reports/latest.md"; normalized=json.loads(n.read_text()) if n.exists() else []; matched=json.loads(m.read_text()) if m.exists() else []; print(f"normalized={len(normalized)} matched={len(matched)}"); print(f"normalized_path={n.resolve()}"); print(f"matched_path={m.resolve()}"); print(f"report_path={r.resolve()}")'
