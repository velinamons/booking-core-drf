.PHONY: help local-up local-down dev-up dev-down test-up test-down test-run migrate migrate-create run clean

help:
	@echo "Available commands:"
	@echo "  make local-up       - Start local setup (DB only)"
	@echo "  make local-down     - Stop local setup"
	@echo "  make dev-up         - Start dev setup (DB + App)"
	@echo "  make dev-down       - Stop dev setup"
	@echo "  make test-up        - Start test setup (DB + Tests)"
	@echo "  make test-run       - Run tests in setup"
	@echo "  make test-down      - Stop test setup"
	@echo "  make migrate        - Run migrations"
	@echo "  make migrate-create - Create new migration"
	@echo "  make run            - Run app locally"

# === Local Development (DB only) ===
local-up:
	docker-compose -f docker-compose.local.yml up -d
	@echo "✅ Local DB started on localhost:5432"
	@echo "Run: make run"

local-down:
	docker-compose -f docker-compose.local.yml down

local-logs:
	docker-compose -f docker-compose.local.yml logs -f

# === Full Dev Environment (DB + App) ===
dev-up:
	docker-compose -f docker-compose.dev.yml up -d --build
	@echo "✅ Dev environment started"
	@echo "App: http://127.0.0.1:8080"
	@echo "Docs: http://127.0.0.1:8080/docs"

dev-down:
	docker-compose -f docker-compose.dev.yml down

dev-logs:
	docker-compose -f docker-compose.dev.yml logs -f app

dev-rebuild:
	docker-compose -f docker-compose.dev.yml up -d --build

# === Test Environment ===
test-up:
	docker-compose -f docker-compose.test.yml up -d --build db_test
	@echo "✅ Test DB started on localhost:5433"

test-run:
	docker-compose -f docker-compose.test.yml up --build test_runner
	@echo "✅ Tests complete"

test-down:
	docker-compose -f docker-compose.test.yml down

test-logs:
	docker-compose -f docker-compose.test.yml logs -f test_runner

test-clean:
	docker-compose -f docker-compose.test.yml down -v

# === Migrations ===
migrate:
	poetry run alembic upgrade head

migrate-create:
	@read -p "Enter migration message: " message; \
	poetry run alembic revision --autogenerate -m "$$message"

migrate-downgrade:
	poetry run alembic downgrade -1

# === Run Locally ===
run:
	poetry run uvicorn app.main:app --reload --host 0.0.0.0 --port 8080

# === Linting & Formatting ===
lint:
	poetry run ruff check app/ tests/

format:
	poetry run ruff format app/ tests/
	poetry run ruff check app/ tests/ --fix

# === Cleanup ===
clean:
	docker-compose -f docker-compose.local.yml down -v
	docker-compose -f docker-compose.dev.yml down -v
	docker-compose -f docker-compose.test.yml down -v
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	rm -rf .pytest_cache .coverage htmlcov .ruff_cache test-results
