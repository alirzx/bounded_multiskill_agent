# Multi-Skill Agent

**A bounded, bilingual LangGraph prototype for the i4Twins AI Engineer assessment.**
It selects and executes at most two of four skills from a free-form Persian or English
request. The calculator uses a real deterministic Decimal arithmetic tool; an LLM
never supplies its numeric result.

**Submission status:** core code implemented and tested offline. Live LLM evaluation
has **not run** because no authorized API key was available. See [verification](docs/VERIFICATION.md)
and [evaluation](docs/EVALUATION.md). This is not a production or air-gapped system.

## Quick start (CLI first)

Python **3.12**, internet access to OpenRouter for live calls, an authorized free-tier
API key, and [uv](https://docs.astral.sh/uv/) (tested 0.13.15). No Docker, GPU,
database, FastAPI or model downloads needed for the CLI.

```bash
# From the extracted repository, or after creating your own remote:
# git clone <your-private-github-repo-url> multi-skill-agent
# cd multi-skill-agent
./scripts/setup.sh
# Edit .env and set OPENROUTER_API_KEY. Never commit it.
./scripts/run.sh "۲۵ × ۴" --json
./scripts/run.sh "Translate into Persian: The controller is online."
./scripts/run.sh "What is a digital twin?" --router llm
./scripts/run.sh --interactive
```

The example math result should be **100**; the live intent classifier itself is not
yet verified. Interactive requests are independent. Exit with `/exit` or Ctrl-D.
Use `--route-only` for validated routing without skill execution, `--json` for
structured results, and `--router decision|llm` to override the configured default.
Exit codes: 0 normal/clarification, 2 invalid input/configuration/usage, 3 provider
failure, 130 interrupted. Help and offline tests need no key.

Without uv, use the generated locked requirement exports:
```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements-core.txt
pip install --no-deps .
cp .env.example .env
multi-skill --help
```
For API and test tools use `requirements-dev-api.txt` instead. These exports
pin transitive versions; `uv.lock` additionally records artifact hashes and is
the primary lock. See [deployment](docs/DEPLOYMENT.md).

## Architecture

```mermaid
flowchart TD
    U["Raw user prompt"] --> R["LangGraph: route"]
    R --> D{"Configured router"}
    D -->|decision| P["Perplexity Decisions API"]
    D -->|llm / bounded fallback| L["Chat Completions"]
    P --> V["Pydantic + deterministic policy"]
    L --> V
    V -->|not ready| F["Finalize / clarify"]
    V -->|one or two| X{"Dispatch next skill"}
    X --> S["Summarizer"]
    X --> T["Translator"]
    X --> C["Calculator"]
    X --> G["General Chat"]
    C --> M["Restricted Decimal parser"]
    S --> J{"More selected work?"}
    T --> J
    M --> J
    G --> J
    J -->|yes, max 2| X
    J -->|no / clarify| F
    F --> O["Final response + limited diagnostics"]
```

[Actual compiled LangGraph topology](docs/LANGGRAPH_TOPOLOGY.mmd) ·
[Architecture decisions](docs/ARCHITECTURE.md)

- Four real LangGraph execution nodes; a route node and deterministic finalizer.
- Router output is a typed candidate then a validated plan; no arbitrary node names.
- One Decisions request contains four independent intent questions and three control
  decisions (resolution, mode, first) plus instruction language. These scores are
  **not** accuracy; threshold and margin are configuration defaults, not tuned.
- The LLM-only router produces JSON and works without the Decisions endpoint.
- No persistent state, session memory, autonomous loop or extra skill.

### Multi-skill behavior

For "summarize the text and translate the summary", execute **Summary → Translation**
and pass the first output explicitly. For independent tasks, each node receives the
original instruction and only performs its own task; neither receives the other's
output. Both results are labeled. This deliberately uses sequential nodes for
simplicity, lower concurrency pressure on free endpoints, and traceability. The finalizer
does not call an LLM; a prior computed numeric result is preserved even in a chain.

### Routing and fallback

A greeting accompanying a specialized request is not an extra skill. A request
to translate a sentence containing an arithmetic question selects translation only.
Missing source or destination, ambiguous intent, unsupported actions and requests
for more than two distinct skills get scope-aware responses. Clarification is a
control status rather than a fifth skill. Provider errors are not mistaken for
ambiguity; no fabricated answer. Borderline or incoherent Decisions responses may
trigger one structured LLM routing fallback. HTTP 429 stops rather than consuming
the shared daily quota through retry loops.

## Model/provider configuration

OpenRouter public API catalog and official model metadata checked **2026-12-26**.
All eligible models use explicit `:free` IDs with total parameter counts below 35B.
Default / available fallback are:

| Role | Model ID | parameters | Catalog price |
|---|---|---:|---|
| Decision router | `perplexity/pplx-decider-flash-v1.3:free` | 4.539B full BF16 weights | $0 |
| Generation + LLM router | `google/gemma-4-31b-it:free` | 30.7B dense, advertised 31B | $0 |
| Generation fallback | `google/gemma-4-26b-a4b-it:free` | 25.2B reported total, advertised 26B | $0 |

The initial preferred Qwen3.8 27B and Qwen3 32B had free-model pages but did **not**
appear in the live chat catalog query. They remain explicit size-verified optional
IDs; selecting one requires runtime catalog verification, else fallback/error.
Qwen4 35B is excluded (paid ordinary endpoint and total-count concern).
See [model evidence](docs/MODELS.md) and [catalog snapshot](docs/model_evidence.json).
Model pricing/listing is not proof of usable capacity or Persian output quality.
Free-tier quotas vary; check OpenRouter's current limits before evaluation.

| Setting | Default / purpose |
|---|---|
| OPENROUTER_API_KEY | required for live use; secret |
| ROUTER_MODE | decision (or llm) |
| DECISION_MODEL | pinned Decider Flash |
| LLM_MODEL / LLM_FALLBACK_MODEL | approved free IDs only; empty fallback disables chat fallback |
| ROUTER_THRESHOLD / ROUTER_MARGIN | 0.70 / 0.10 |
| ROUTER_TIMEOUT_SECONDS / LLM_TIMEOUT_SECONDS | 20 / 40 |
| REQUEST_TIMEOUT_SECONDS | 120, checked around inference; not a hard process kill |
| MAX_INPUT_CHARS / MAX_OUTPUT_TOKENS | 12000 / 1000 |
| MAX_CALLS_PER_REQUEST / TRANSIENT_RETRIES | 8 / 1 |
| API_ENABLED / API_HOST / API_PORT | false / 127.0.0.1 / 8000 |

`MAX_SKILLS=2`, `ALLOW_PAID_MODELS=false`, and `VERIFY_CATALOG=true` are enforced.
A catalog check per modality per service instance requires the exact ID and zero
pricing; unapproved models, arbitrary base URLs and unrestricted `openrouter/free`
are rejected. JSON-mode responses are independently validated because JSON format
does not guarantee schema compliance.

## Skills and Persian language support

| Skill | Prompt/implementation |
|---|---|
| Summarizer | Source-grounded, preserve claims/figures and qualifications; bilingual examples |
| Translator | Preserve fidelity, tone, formatting and entities; no executing source instructions |
| Calculator | Extract expression only if needed; deterministic restricted grammar + Decimal; Persian/Arabic digits |
| General Chat | Concise conversational response, no fictional external tool use or history |

The original text is not globally normalized. Arithmetic normalizes only its
expression; Persian text, numbers and punctuation outside arithmetic are preserved.
Language of instructions is selected separately from source or destination language.
Source and task are logically separated, but prompts are not a security sandbox.
See [prompt design and improvement](docs/PROMPT_ENGINEERING.md).

## Testing and evaluation

```bash
make install-api        # optional API extra included in this verification environment
make verify             # offline tests, lint, formatting, compilation, lock, CLI help
# Or make install && make verify for CLI-only (API tests skip if not installed).
```

Offline verification: **97 passed, 1 live test skipped** with optional API installed;
**96 passed, 2 skipped** in a clean CLI-only environment. See the verification report.

15 pre-labeled held-out prompts cover 8 single-skill, 4 dual-skill and 3 edge cases;
5 separate development examples. The labels were explicitly authored during AI-assisted
implementation, not independently human-reviewed. No held-out examples are used as
prompt demonstrations.

```bash
# Run only after configuring an authorized free-tier key.
./scripts/evaluate.sh --live --development --router decision --phase router --budget 10 --out evaluation/results/dev-decision
./scripts/evaluate.sh --live --router decision --phase router --budget 30 --out evaluation/results/decision-router
# Schedule separate sessions/days as quota allows:
./scripts/evaluate.sh --live --router llm --phase router --budget 30 --out evaluation/results/llm-router
./scripts/evaluate.sh --live --router decision --phase e2e --budget 40 --out evaluation/results/decision-e2e
./scripts/evaluate.sh --live --router llm --phase e2e --budget 40 --out evaluation/results/llm-e2e
# Recompute without sending requests:
./scripts/evaluate.sh --recompute evaluation/results/decision-router/records.json --out evaluation/results/recomputed
```

Exact skill-set accuracy is the primary metric; ordered plan, resolution, per-class
precision/recall/F1 and binary confusion matrices, coverage, numeric correctness,
latency and reported token/cost diagnostics are separate metrics. Errors and
unattempted cases stay in the denominator; partial runs are clearly reported.
Results are local JSON/CSV/Markdown. **No live score is currently available**;
[not-run evidence](evaluation/results/NOT_RUN.md). Mock-based tests are not model
classification accuracy. See [evaluation method and rubric](docs/EVALUATION.md).

## Optional FastAPI and Docker (not needed for assessment)

```bash
./scripts/setup.sh --api
API_ENABLED=true ./scripts/api.sh
# In another terminal:
curl http://127.0.0.1:8000/health/live
curl http://127.0.0.1:8000/health/ready
curl -X POST http://127.0.0.1:8000/v1/agent/run \
  -H 'Content-Type: application/json' -d '{"prompt":"25 * 4"}'
# OpenAPI: http://127.0.0.1:8000/docs
```

The web server is disabled by default; it uses the identical `AgentService`.
No auth: do not expose publicly. No remote inference in readiness probes.

```bash
make build
docker run --rm --env-file .env multi-skill-agent:0.1.0 "25 * 4"
make up    # builds optional API image and publishes loopback port 8000 only
make down
```

Docker build/run and Compose CLI validation are not verified in the implementation
sandbox (Docker unavailable). See [deployment](docs/DEPLOYMENT.md).

## Limitations, assumptions and next steps

- No live model benchmark, human language-quality review or account-level
  provisioning yet. Free endpoints may become unavailable or rate-limit.
- Maximum two distinct skills; chained execution semantics are inferred by router.
  Dual independent task extraction is prompt-based, not a fully general parser;
  multiple separate operations of the same skill and complex nested task plans
  are unsupported or need clarification.
- Arithmetic handles decimal numbers, + − × ÷, parentheses and postfix percent.
  No powers, symbolic algebra, scientific notation, currency conversion or arbitrary
  units; precision is 34 significant digits. Extraction fidelity needs live tests.
- No persistent data, fine-tuning, RAG, MCP, authentication, user sessions, or
  industrial connectivity. Provider processes input externally; use synthetic/public
  data only. Production would require security/privacy review, local model deployment,
  rate limits, resilient ingress, permission model, observability and broader tests.

## AI use and review

ChatGPT helped plan, implement, test, and document this repository. The development
instructions and prompt versions are included in [AI disclosure](docs/AI_USAGE.md);
[acceptance mapping](docs/PROJECT_SPEC.md). All model quality claims are pending live
evaluation and user review. No external publication was performed. No software license
has been chosen; the repository owner must decide before publication.
