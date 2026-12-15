# Commands for Linux/macOS (or Windows with make). README.md lists PowerShell equivalents.
PYTHON ?= python3

.PHONY: install migrate seed run openapi lint audit test

install:
	$(PYTHON) -m pip install -r requirements-dev.txt

migrate:
	$(PYTHON) -m alembic upgrade head

seed:
	$(PYTHON) -m app.seed

run:
	$(PYTHON) -m uvicorn app.main:app --reload --no-access-log

openapi:
	$(PYTHON) -m app.export_openapi

lint:
	$(PYTHON) -m ruff check .

audit:
	$(PYTHON) -m pip_audit -r requirements.txt

test:
	$(PYTHON) -m pytest
