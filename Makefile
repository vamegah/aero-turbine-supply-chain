.PHONY: help install install-dev clean test test-unit test-integration test-e2e lint type-check format check-all run dev db-migrate db-upgrade db-downgrade docker-build docker-up docker-down docker-test security-check generate-docs

# Default target
help:
	@echo "AeroTurbine Supply Chain Agentic System"
	@echo ""
	@echo "Available commands:"
	@echo "  install          Install production dependencies"
	@echo "  install-dev      Install development dependencies"
	@echo "  clean            Clean build artifacts"
	@echo "  test             Run all tests"
	@echo "  test-unit        Run unit tests only"
	@echo "  test-integration Run integration tests only"
	@echo "  test-e2e         Run end-to-end tests only"
	@echo "  lint             Run code linter"
	@echo "  type-check       Run type checking"
	@echo "  format           Format code with black and isort"
	@echo "  check-all        Run all checks (lint, type, format)"
	@echo "  run              Run the application"
	@echo "  dev              Run in development mode with hot reload"
	@echo "  db-migrate       Create new database migration"
	@echo "  db-upgrade       Apply database migrations"
	@echo "  db-downgrade     Rollback database migrations"
	@echo "  docker-build     Build Docker image"
	@echo "  docker-up        Start Docker containers"
	@echo "  docker-down      Stop Docker containers"
	@echo "  docker-test      Run tests in Docker"
	@echo "  security-check   Run security checks"
	@echo "  generate-docs    Generate documentation"
	@echo ""

# Installation
install:
	poetry install --no-dev

install-dev:
	poetry install

# Cleanup
clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type d -name "*.pyc" -delete
	find . -type d -name ".pytest_cache" -exec rm -rf {} +
	find . -type d -name ".mypy_cache" -exec rm -rf {} +
	find . -type d -name ".coverage" -delete
	find . -type d -name "htmlcov" -exec rm -rf {} +
	find . -type d -name ".ipynb_checkpoints" -exec rm -rf {} +
	find . -type d -name "dist" -exec rm -rf {} +
	find . -type d -name "build" -exec rm -rf {} +
	find . -type d -name "*.egg-info" -exec rm -rf {} +

# Testing
test:
	poetry run pytest tests/ -v --cov=src --cov-report=term --cov-report=html

test-unit:
	poetry run pytest tests/unit/ -v -m unit

test-integration:
	poetry run pytest tests/integration/ -v -m integration

test-e2e:
	poetry run pytest tests/e2e/ -v -m e2e

# Testing commands
.PHONY: test test-unit test-integration test-e2e test-all coverage

test-unit:
	@pytest tests/unit -m "unit" -v

test-integration:
	@pytest tests/integration -m "integration" -v

test-e2e:
	@pytest tests/e2e -m "e2e" -v

test-all:
	@pytest tests/ -v

coverage:
	@pytest tests/ --cov=src --cov-report=html --cov-report=term-missing

test-slow:
	@pytest tests/ -m "slow" -v --timeout=60

test-azure:
	@pytest tests/integration/test_azure_integration.py -m "azure" -v

# Run tests with specific markers
test-agents:
	@pytest tests/unit/test_agents -v

test-workflows:
	@pytest tests/unit/test_workflows -v

test-services:
	@pytest tests/unit/test_services -v

# Performance testing
test-performance:
	@python -m pytest tests/e2e/test_supply_chain_workflow.py::TestSupplyChainWorkflowE2E::test_concurrent_multiple_workflows -v -s

# Generate test report
test-report:
	@pytest tests/ --junitxml=test-results/junit.xml --html=test-results/report.html --self-contained-html

# Clean test results
clean-test:
	@rm -rf test-results/
	@rm -rf .coverage
	@rm -rf htmlcov/
	@rm -rf .pytest_cache/

# Code Quality
lint:
	poetry run flake8 src/ tests/ --max-line-length=88 --extend-ignore=E203,W503

type-check:
	poetry run mypy src/ --ignore-missing-imports

format:
	poetry run black src/ tests/
	poetry run isort src/ tests/

check-all: format lint type-check

# Development
run:
	poetry run uvicorn src.api.main:app --host $(APP_HOST) --port $(APP_PORT)

dev:
	poetry run uvicorn src.api.main:app --host $(APP_HOST) --port $(APP_PORT) --reload

# Database
db-migrate:
	@read -p "Enter migration message: " message; \
	poetry run alembic revision --autogenerate -m "$$message"

db-upgrade:
	poetry run alembic upgrade head

db-downgrade:
	poetry run alembic downgrade -1

# Docker
docker-build:
	docker build -t aeroturbine-supply-chain:latest .

docker-up:
	docker-compose up -d

docker-down:
	docker-compose down

docker-test:
	docker-compose run --rm app make test

# Security
security-check:
	poetry run bandit -r src/ -c pyproject.toml
	poetry run safety check

# Documentation
generate-docs:
	cd docs && poetry run sphinx-build -b html source build/html
	@echo "Documentation generated at docs/build/html/index.html"

# Workflow Execution
run-workflow:
	poetry run python -m src.workflows.supply_chain_orchestrator

# Agent Testing
test-bom-agent:
	poetry run python -m src.agents.bom_generator_agent

test-inventory-agent:
	poetry run python -m src.agents.inventory_agent

test-supplier-agent:
	poetry run python -m src.agents.supplier_analyzer_agent

# Performance Testing
benchmark:
	poetry run pytest tests/performance/ -v --benchmark-only

# Setup
setup-pre-commit:
	poetry run pre-commit install

# Environment
create-env:
	cp .env.example .env
	@echo "Created .env file. Please update with your configuration."

# Seed Data
seed-data:
	poetry run python scripts/data/seed_sample_data.py

# Azure Deployment
deploy-azure:
	az webapp up --name aeroturbine-supply-chain --resource-group aeroturbine-rg --runtime PYTHON:3.10

# Monitoring
monitor-logs:
	az webapp log tail --name aeroturbine-supply-chain --resource-group aeroturbine-rg