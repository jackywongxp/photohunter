.PHONY: install dev dev-backend dev-frontend test lint migrate

install:
	cd backend && uv venv .venv && uv pip install -e ".[dev]"
	cd frontend && pnpm install

dev-backend:
	cd backend && .venv/bin/uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

dev-frontend:
	cd frontend && pnpm dev --host 127.0.0.1 --port 5173

dev:
	@echo "Run 'make dev-backend' and 'make dev-frontend' in separate terminals."

test:
	cd backend && .venv/bin/pytest -q
	cd frontend && pnpm test

lint:
	cd backend && .venv/bin/ruff check .
	cd frontend && pnpm run lint

migrate:
	cd backend && .venv/bin/alembic upgrade head

build:
	cd frontend && pnpm build
	mkdir -p backend/static
	cp -r frontend/dist/* backend/static/
