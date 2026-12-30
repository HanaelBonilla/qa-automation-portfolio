PYTHON ?= python3
WORKERS ?= 4
BIN := .venv/bin

.PHONY: setup test lint run prove perf

setup: ## Create the virtual environment and install dependencies and Chromium
	$(PYTHON) -m venv .venv
	$(BIN)/python -m pip install --quiet --upgrade pip
	$(BIN)/python -m pip install --quiet -r requirements.txt
	$(BIN)/python -m playwright install chromium

test: ## Run the whole suite; pass options with ARGS, for example ARGS="-m api"
	$(BIN)/python -m pytest -n $(WORKERS) --html=reports/report.html --self-contained-html $(ARGS)

lint: ## Check style, formatting and the workflow file
	$(BIN)/ruff check .
	$(BIN)/ruff format --check .
	$(BIN)/actionlint

run: ## Start the demo app on http://127.0.0.1:8000
	$(BIN)/python -m uvicorn demo_app.main:app --port 8000

prove: ## Plant known bugs in a temporary copy and check that the suite catches them
	$(BIN)/python scripts/prove_detection.py

perf: ## Run the k6 smoke test against a running app (needs k6 and "make run")
	k6 run perf/smoke.js
