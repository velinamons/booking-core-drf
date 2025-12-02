.PHONY: help local-up local-down dev-up dev-down test-up test-down test-run migrate makemigrations shell clean

help:
	@echo "Available commands:"
	@echo "  make local-up       - Start local DB only"
	@echo "  make local-down     - Stop local DB"
	@echo "  make dev-up         - Start dev environment (DB + App)"
	@echo "  make dev-down       - Stop dev environment"
	@echo "  make test-up        - Start test DB"
	@echo "  make test-run       - Run tests"
	@echo "  make test-down      - Stop test environment"
	@echo "  make migrate        - Run Django migrations"
	@echo "  make makemigrations - Create new migration"
	@echo "  make shell          - Open Django shell"
	@echo "  make superuser      - Create Django superuser"
	@echo "  make run            - Run app locally"
	@echo "  make clean          - Clean all containers and volumes"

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
	@echo "Admin: http://127.0.0.1:8080/admin"
	@echo "API Docs: http://127.0.0.1:8080/api/docs/"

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

test-clean:
	docker-compose -f docker-compose.test.yml down -v

# === Django Commands ===
migrate:
	poetry run python manage.py migrate

makemigrations:
	poetry run python manage.py makemigrations

shell:
	poetry run python manage.py shell

superuser:
	poetry run python manage.py createsuperuser

collectstatic:
	poetry run python manage.py collectstatic --noinput

# === Run Locally ===
run:
	poetry run python manage.py runserver 0.0.0.0:8080

# === Linting & Formatting ===
lint:
	poetry run ruff check apps/ config/

format:
	poetry run ruff format apps/ config/
	poetry run ruff check apps/ config/ --fix

# === Cleanup ===
clean:
	docker-compose -f docker-compose.local.yml down -v
	docker-compose -f docker-compose.dev.yml down -v
	docker-compose -f docker-compose.test.yml down -v
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	rm -rf .pytest_cache .coverage htmlcov .ruff_cache test-results
