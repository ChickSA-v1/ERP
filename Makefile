# DataWeave ERP - Development Commands
# Usage: make <target>

.PHONY: help up down restart logs build clean migrate seed test lint format

# Default target
help:
	@echo "DataWeave ERP - Available Commands"
	@echo ""
	@echo "Development:"
	@echo "  make up              Start all services"
	@echo "  make up-ollama       Start all services including Ollama (local LLM)"
	@echo "  make down            Stop all services"
	@echo "  make restart         Restart all services"
	@echo "  make logs            View all logs"
	@echo "  make logs-api        View backend logs"
	@echo "  make logs-worker     View worker logs"
	@echo ""
	@echo "Database:"
	@echo "  make migrate         Run database migrations"
	@echo "  make migrate-create  Create new migration (NAME=migration_name)"
	@echo "  make seed            Seed database with initial data"
	@echo "  make reset-db        Reset database (WARNING: destroys data)"
	@echo ""
	@echo "Testing:"
	@echo "  make test            Run all tests"
	@echo "  make test-unit       Run unit tests"
	@echo "  make test-int        Run integration tests"
	@echo "  make test-cov        Run tests with coverage"
	@echo "  make test-security   Run security tests"
	@echo ""
	@echo "Code Quality:"
	@echo "  make lint            Run linters"
	@echo "  make format          Auto-format code"
	@echo ""
	@echo "Build:"
	@echo "  make build           Rebuild all containers"
	@echo "  make build-api       Rebuild backend container"
	@echo "  make build-frontend  Rebuild frontend container"
	@echo ""
	@echo "Utilities:"
	@echo "  make shell-api       Open shell in backend container"
	@echo "  make shell-db        Open psql shell"
	@echo "  make clean           Remove containers and volumes"

# ===========================================
# Development
# ===========================================

up:
	docker-compose up -d
	@echo "Services started. Access:"
	@echo "  Frontend:    http://localhost:3000"
	@echo "  Backend API: http://localhost:8000"
	@echo "  API Docs:    http://localhost:8000/docs"
	@echo "  MinIO:       http://localhost:9001"

up-ollama:
	docker-compose --profile with-ollama up -d
	@echo "Services started with Ollama (local LLM)."
	@echo "Run 'docker exec -it dataweave-ollama ollama pull llama3' to download the model."

down:
	docker-compose down

restart:
	docker-compose restart

logs:
	docker-compose logs -f

logs-api:
	docker-compose logs -f backend

logs-worker:
	docker-compose logs -f worker

logs-frontend:
	docker-compose logs -f frontend

# ===========================================
# Database
# ===========================================

migrate:
	docker-compose exec backend alembic upgrade head

migrate-create:
	@if [ -z "$(NAME)" ]; then \
		echo "Usage: make migrate-create NAME=migration_name"; \
		exit 1; \
	fi
	docker-compose exec backend alembic revision --autogenerate -m "$(NAME)"

migrate-down:
	docker-compose exec backend alembic downgrade -1

seed:
	docker-compose exec backend python -m app.db.seed

reset-db:
	@echo "WARNING: This will destroy all data in the database!"
	@read -p "Are you sure? [y/N] " confirm && [ "$$confirm" = "y" ]
	docker-compose down -v
	docker-compose up -d db
	sleep 5
	docker-compose exec backend alembic upgrade head
	docker-compose exec backend python -m app.db.seed

# ===========================================
# Testing
# ===========================================

test:
	docker-compose exec backend pytest -v

test-unit:
	docker-compose exec backend pytest tests/unit -v

test-int:
	docker-compose exec backend pytest tests/integration -v

test-cov:
	docker-compose exec backend pytest --cov=app --cov-report=html --cov-report=term-missing
	@echo "Coverage report: backend/htmlcov/index.html"

test-security:
	docker-compose exec backend pytest tests/security -v
	docker-compose exec backend bandit -r app/

test-extraction:
	docker-compose exec backend pytest tests/extraction -v

test-frontend:
	docker-compose exec frontend npm run test

test-e2e:
	docker-compose exec frontend npm run cypress:run

# ===========================================
# Code Quality
# ===========================================

lint:
	docker-compose exec backend ruff check app/
	docker-compose exec frontend npm run lint

lint-fix:
	docker-compose exec backend ruff check --fix app/
	docker-compose exec frontend npm run lint:fix

format:
	docker-compose exec backend ruff format app/
	docker-compose exec frontend npm run format

type-check:
	docker-compose exec backend mypy app/
	docker-compose exec frontend npm run type-check

# ===========================================
# Build
# ===========================================

build:
	docker-compose build

build-api:
	docker-compose build backend worker

build-frontend:
	docker-compose build frontend

build-no-cache:
	docker-compose build --no-cache

# ===========================================
# Utilities
# ===========================================

shell-api:
	docker-compose exec backend /bin/bash

shell-worker:
	docker-compose exec worker /bin/bash

shell-db:
	docker-compose exec db psql -U postgres -d dataweave

shell-redis:
	docker-compose exec redis redis-cli

# Open MinIO console
minio-console:
	@echo "Opening MinIO console at http://localhost:9001"
	@echo "Login: minioadmin / minioadmin"
	open http://localhost:9001 || xdg-open http://localhost:9001

# Check service health
health:
	@echo "Checking service health..."
	@curl -s http://localhost:8000/health | jq . || echo "Backend: DOWN"
	@curl -s http://localhost:3000 > /dev/null && echo "Frontend: UP" || echo "Frontend: DOWN"
	@docker-compose exec db pg_isready -U postgres > /dev/null && echo "Database: UP" || echo "Database: DOWN"
	@docker-compose exec redis redis-cli ping > /dev/null && echo "Redis: UP" || echo "Redis: DOWN"

# Clean up everything
clean:
	docker-compose down -v --remove-orphans
	docker system prune -f
	rm -rf backend/__pycache__ backend/.pytest_cache backend/htmlcov
	rm -rf frontend/.next frontend/node_modules

# Install pre-commit hooks
setup-hooks:
	cd backend && pip install pre-commit && pre-commit install
	cd frontend && npm install

# Generate API client from OpenAPI spec
generate-api-client:
	docker-compose exec backend python -c "from app.main import app; import json; print(json.dumps(app.openapi()))" > frontend/src/lib/openapi.json
	cd frontend && npm run generate-api

# ===========================================
# Production
# ===========================================

prod-build:
	docker-compose -f docker-compose.prod.yml build

prod-up:
	docker-compose -f docker-compose.prod.yml up -d

prod-down:
	docker-compose -f docker-compose.prod.yml down

# ===========================================
# Quick Start
# ===========================================

quickstart:
	@echo "Starting DataWeave ERP for the first time..."
	cp -n .env.example .env || true
	docker-compose up -d
	@echo "Waiting for services to start..."
	sleep 10
	make migrate
	make seed
	@echo ""
	@echo "==================================="
	@echo "DataWeave ERP is ready!"
	@echo "==================================="
	@echo ""
	@echo "  Frontend:    http://localhost:3000"
	@echo "  Backend API: http://localhost:8000"
	@echo "  API Docs:    http://localhost:8000/docs"
	@echo ""
	@echo "Default admin login:"
	@echo "  Email:    admin@dataweave.com"
	@echo "  Password: admin123"
	@echo ""
