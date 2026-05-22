.PHONY: venv install dev test run db-up db-down db-init migrate

venv:
	python3 -m venv .venv
	@echo "Run: source .venv/bin/activate"

install:
	pip install -r requirements.txt

dev:
	uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

test:
	python -m pytest tests/ -v

db-up:
	docker compose up -d postgres

db-down:
	docker compose down

db-init:
	python -m app.init_db

migrate:
	alembic upgrade head
