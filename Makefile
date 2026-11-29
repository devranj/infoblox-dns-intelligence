
.PHONY: help install install-dev lint format typecheck test test-unit test-integration test-contract test-model test-security coverage validate clean

PYTHON ?= python3
PIP ?= $(PYTHON) -m pip
PYTEST ?= $(PYTHON) -m pytest

help:
	@echo "Infoblox DNS Intelligence - Development Commands"
	@echo "install          Install runtime dependencies"
	@echo "install-dev      Install development dependencies"
	@echo "lint             Run Ruff lint checks"
	@echo "format           Format Python source files"
	@echo "typecheck        Run MyPy type checks"
	@echo "test             Run all tests"
	@echo "test-unit        Run unit tests"
	@echo "test-integration Run integration tests"
	@echo "test-contract    Run contract tests"
	@echo "test-model       Run model tests"
	@echo "test-security    Run security tests"
	@echo "coverage         Run tests with coverage"
	@echo "validate         Run lint, type checks and tests"
	@echo "clean            Remove generated cache files"

install:
	$(PIP) install -r requirements.txt

install-dev:
	$(PIP) install -r requirements-dev.txt
	$(PIP) install -e .

lint:
	$(PYTHON) -m ruff check src tests

format:
	$(PYTHON) -m ruff format src tests

typecheck:
	$(PYTHON) -m mypy src

test:
	$(PYTEST) tests

test-unit:
	$(PYTEST) tests/unit

test-integration:
	$(PYTEST) tests/integration

test-contract:
	$(PYTEST) tests/contract

test-model:
	$(PYTEST) tests/model

test-security:
	$(PYTEST) tests/security

coverage:
	$(PYTEST) --cov=src --cov-report=term-missing --cov-report=xml tests

validate: lint typecheck test

clean:
	find . -type d \( -name "__pycache__" -o -name ".pytest_cache" -o -name ".mypy_cache" -o -name ".ruff_cache" \) -prune -exec rm -rf {} +
	rm -f .coverage coverage.xml

