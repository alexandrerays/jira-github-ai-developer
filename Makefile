.PHONY: install lint format test run-webhook run-worker run-mcp docker-build docker-up eval deploy-dev clean

install:
	pip install -e ".[dev]"

lint:
	ruff check .

format:
	ruff format .

test:
	pytest tests/ -v --tb=short

test-unit:
	pytest tests/unit/ -v --tb=short

test-coverage:
	pytest tests/ --cov=apps --cov=agents --cov=clients --cov=schemas --cov=config --cov=persistence --cov-report=term-missing

run-webhook:
	uvicorn apps.webhook_api.main:app --reload --host 0.0.0.0 --port 8000

run-worker:
	python -m apps.worker.main

run-mcp:
	uvicorn apps.mcp_server.main:app --reload --host 0.0.0.0 --port 8001

docker-build:
	docker compose build

docker-up:
	docker compose up

eval:
	python -m evals.run_evaluations

deploy-dev:
	./infra/scripts/deploy.sh dev

clean:
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .pytest_cache -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .ruff_cache -exec rm -rf {} + 2>/dev/null || true
	rm -rf .data/executions.db
