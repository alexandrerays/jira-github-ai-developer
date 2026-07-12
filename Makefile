.PHONY: install lint format test run-webhook run-worker run-mcp docker-build docker-up eval deploy-dev clean acr-login acr-push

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

# Azure Container Registry
ACR_NAME ?= $(error Set ACR_NAME, e.g. make acr-push ACR_NAME=myregistry)
ACR_TAG ?= latest

acr-login:
	az acr login --name $(ACR_NAME)

acr-push: acr-login
	docker build -f Dockerfile.webhook -t $(ACR_NAME).azurecr.io/webhook-api:$(ACR_TAG) .
	docker build -f Dockerfile.worker -t $(ACR_NAME).azurecr.io/worker:$(ACR_TAG) .
	docker build -f Dockerfile.mcp -t $(ACR_NAME).azurecr.io/mcp-server:$(ACR_TAG) .
	docker push $(ACR_NAME).azurecr.io/webhook-api:$(ACR_TAG)
	docker push $(ACR_NAME).azurecr.io/worker:$(ACR_TAG)
	docker push $(ACR_NAME).azurecr.io/mcp-server:$(ACR_TAG)

clean:
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .pytest_cache -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .ruff_cache -exec rm -rf {} + 2>/dev/null || true
	rm -rf .data/executions.db
