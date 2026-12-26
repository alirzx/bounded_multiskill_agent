# Verification report — 2026-12-26

## Environment and dependencies

Implementation in a fresh isolated workspace. Python 3.12.16; uv 0.13.15;
locked packages tested: LangGraph 1.3.6, LangChain Core 1.9.6, Pydantic 2.13.4,
Pydantic Settings 2.15.0, HTTPX 0.28.1, pytest 9.2.0, Ruff 0.17.8,
FastAPI 0.141.1 and Uvicorn 0.52.1 (optional). No local LLM weights or GPU
packages were downloaded. Model metadata and public pricing checked separately.

## Actual executed checks

| Command / check | Result |
|---|---|
| `uv lock`; `uv sync --locked --extra dev --extra api` | pass |
| `make verify` | pass |
| `.venv/bin/python -m pytest -q` | **97 passed, 1 skipped**, explicit live opt-in |
| Separate clean core-only environment, `uv sync --locked --extra dev` | pass |
| Core-only `python -m pytest -q` | **96 passed, 2 skipped**: optional API not installed and live opt-in |
| Ruff lint / format --check | pass |
| Python compileall; CLI --help; eval --help | pass |
| `uv lock --check` | pass |
| Scripts syntax `bash -n` | pass |
| Compose and CI YAML syntax parsed with PyYAML | pass (not Docker Compose semantic validation) |
| `uv build --wheel`, inspect wheel archive | pass; all six prompt files included |
| Actual LangGraph topology export | pass |
| Public model and decisions catalog GET | pass; default/fallback listed zero price |
| Live runner without key | exit 2 with safe config message, no inference |
| Actual live LLM routing / skills / benchmark | **not run**, no authorized key |
| Docker build / Docker Compose CLI validation / running container | **not run**, Docker command absent |
| GitHub Actions remote run | not run (no remote published) |

The first full pytest collection failed because the root evaluation module was not
on the import path of the pytest executable; fixed with explicit pytest pythonpath.
The first core-only pass identified an API disabled check happening after optional
imports; fixed by validating API_ENABLED before importing FastAPI. Re-ran full and
core-only suites successfully. Tests use mock routing/provider responses for
software correctness, real Decimal operations for arithmetic.

## Next acceptance steps for owner

1. Review prompt definitions, 15 labels, dependencies, and scope against assessment.
2. Configure authorized free-tier key locally. Run development cases then the frozen
   held-out set, both router modes, and an E2E run within quota.
3. Inspect the error analysis and human review rubric for Persian and English
   summaries/translations; do not claim model quality before measuring.
4. If choosing optional Docker delivery, validate Compose and build locally.
5. Review the disclosure/commit history and push to the private GitHub repository.

No live accuracy, hallucination reduction benchmark, measured latency, cost, or
production-readiness claim is made. The code is a prototype, not an air-gapped agent.
