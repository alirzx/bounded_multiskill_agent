.PHONY: install install-api run api test lint format-check evaluate verify build up down
install:
	uv sync --locked --extra dev
install-api:
	uv sync --locked --extra dev --extra api
run:
	.venv/bin/python -m multi_skill_agent --interactive
api:
	.venv/bin/python -m multi_skill_agent.api
test:
	.venv/bin/python -m pytest -q
lint:
	.venv/bin/ruff check .
format-check:
	.venv/bin/ruff format --check .
evaluate:
	.venv/bin/python -m evaluation.run_evaluation --live --router decision --phase router --budget 30 --out evaluation/results/decision-router
verify: lint format-check test
	.venv/bin/python -m compileall -q src evaluation
	.venv/bin/python -m multi_skill_agent --help
	uv lock --check
build:
	docker build -t multi-skill-agent:0.1.0 .
up:
	docker compose up --build -d
down:
	docker compose down
