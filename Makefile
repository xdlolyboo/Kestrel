.PHONY: backend frontend pipeline pipeline-dry test lint

backend:
	backend/.venv/bin/uvicorn app.main:app --app-dir backend --reload --reload-dir backend/app --port 8000

frontend:
	cd frontend && npm run dev

pipeline:
	worker/.venv/bin/python -m worker.pipeline

pipeline-dry:
	worker/.venv/bin/python -m worker.pipeline --dry-run --skip-network --digest

test:
	worker/.venv/bin/pytest -c worker/pyproject.toml worker/tests -v
	backend/.venv/bin/pytest -c backend/pyproject.toml backend/tests -v
	cd frontend && npm run build

lint:
	worker/.venv/bin/ruff check --config worker/pyproject.toml worker
	backend/.venv/bin/ruff check --config backend/pyproject.toml backend api
