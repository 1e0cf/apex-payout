.PHONY: install run migrate makemigrations test worker shell logs down build format lint typecheck check coverage

COMPOSE_DEV = docker compose -f deployments/compose/docker-compose.dev.yml
COMPOSE_PROD = docker compose -f deployments/compose/docker-compose.prod.yml

install:
	uv sync

run:
	$(COMPOSE_DEV) up -d

run-prod:
	$(COMPOSE_PROD) up -d --build

migrate:
	$(COMPOSE_DEV) exec web python manage.py migrate

makemigrations:
	$(COMPOSE_DEV) exec web python manage.py makemigrations

test:
	uv run pytest

worker:
	uv run celery -A config worker -l info

shell:
	$(COMPOSE_DEV) exec web python manage.py shell

logs:
	$(COMPOSE_DEV) logs -f

down:
	$(COMPOSE_DEV) down

down-prod:
	$(COMPOSE_PROD) down

build:
	$(COMPOSE_DEV) build

format:
	uv run black .
	uv run ruff check . --fix

lint:
	uv run ruff check .

typecheck:
	uv run mypy apps/

check: format lint typecheck test

coverage:
	uv run pytest --cov=apps --cov-report=html
