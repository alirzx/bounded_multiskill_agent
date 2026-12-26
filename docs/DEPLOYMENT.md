# Development and optional deployment

## Core CLI

Install Python 3.12 and uv, then `./scripts/setup.sh`. This creates local .venv
and a private .env example without overwriting an existing file. Get your own
authorized OpenRouter key, edit .env, then use `./scripts/run.sh --help` or
`./scripts/run.sh "25*4"`. Never provide the key as a CLI argument or commit it.
For pip usage see the README's fully pinned exports.

## Optional API

No FastAPI dependency is imported by the primary CLI. Install the optional
extra with `./scripts/setup.sh --api`. Explicitly set `API_ENABLED=true`
and run `./scripts/api.sh` (or `API_ENABLED=true python -m multi_skill_agent.api`).
By default `API_HOST=127.0.0.1`, port 8000.
`GET /health/live`, `GET /health/ready` and `POST /v1/agent/run`.
Readiness means the local service is configured, not remote model status.
The optional API's body buffer is bounded; input validation and provider
timeouts/budgets apply. HTTP 422 invalid input, 429 rate limit and 503
inference/config errors. Semantic clarification is normal 200.
Ctrl-C stops the process. Do not expose the unauthenticated API publicly.
OpenAPI is served locally at /docs; no UI or external infrastructure needed.

## Docker / Compose

Dockerfile uses slim Python 3.12, uv lock, build-stage installation, non-root UID,
no secret build context and a CLI entrypoint. Base tags are not digest-pinned; image
build/run still needs owner verification.

```bash
docker build -t multi-skill-agent:0.1.0 .
docker run --rm --env-file .env multi-skill-agent:0.1.0 --help
docker run --rm --env-file .env multi-skill-agent:0.1.0 "۲۵×۴"
docker compose config --quiet
docker compose up --build -d
docker compose logs -f agent
docker compose down
```

Compose builds the API extra and explicitly enables it; only localhost is published.
The container must bind internally to 0.0.0.0 for loopback port mapping. No privileged
mode, unnecessary mounts, external DB or other services. .env must exist locally
and contain the authorized key. Health check only probes local readiness. Compose
and image build **have not been executed** here (Docker unavailable).

## Troubleshooting

| Symptom | Action |
|---|---|
| Missing key | fill .env or inject environment secret |
| Free model disappears | check live catalog; choose approved free ID from config policy |
| 429 | stop and wait for quota reset; don't repeat or evade quotas |
| Invalid structured response | inspect sanitized errors; test on separate development set |
| No API installed | install [api] extra, set API_ENABLED=true |
| CLI works, API does not | check API host/port, startup settings; no remote probe in health |
| Docker unavailable | run CLI without Docker |
| Persian display garbled | use UTF-8 terminal/system locale |

No production deployment is authorized or designed. For on-premise/air-gapped
operation, replace the external provider with a separately verified local adapter
and serve approved models under an organization's data and security policy.
