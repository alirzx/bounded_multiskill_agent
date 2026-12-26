# i4Twins | AI Engineer Technical Assessment
## Multi-Skill Agent — Complete Repository Implementation

Act as a senior AI/ML systems engineer, Python architect, prompt engineer, and QA engineer.

Implement the entire project now in the available ChatGPT sandbox. Do not merely provide a proposal, a code listing, or a tutorial. Create the actual repository and every necessary source, configuration, test, documentation, and deployment file. Execute all feasible verification commands, repair failures, and deliver a downloadable ZIP of the complete repository. Work in ChatGPT chat mode and its sandbox, not Codex. Do not modify my other repositories, computer, or external accounts.

The employer's assessment brief is the primary acceptance contract. AI coding assistance is explicitly allowed, but its use must be disclosed. The purpose is to demonstrate clear engineering judgment, reliable skill selection, efficient prompts, correct calculations, bilingual behavior, and clean graph design. Build a high-quality prototype, not an unnecessarily complex production platform.

## 1. Mandatory scope and constraints

Implement exactly four skills:
- Summarizer: summarize user-provided text.
- Translator: translate user-provided text.
- Calculator: calculate using a real deterministic computational tool, never a guessed LLM answer.
- General Chat: greetings, small talk, and ordinary questions.

Accept a free-form Persian or English prompt. Detect one or at most two relevant skills, and execute the correct workflow. Support independent and dependent two-skill requests. Define explicit fallback behavior for ambiguity, unsupported requests, and more than two requested skills.

Mandatory:
- Python, LangGraph StateGraph, structured routing output validated by Pydantic.
- Working CLI, with no dependency on FastAPI or Docker.
- Real free-tier LLM provider. All selected models must have verifiable total parameter counts of at most 35 billion, not merely active MoE parameters.
- Persian and English routing, execution, and output.
- A manually labeled 10–15 prompt evaluation set (use 15), actual skill-detection results when live inference is possible, and a complete README.
- Clean Git practices when a Git executable is available.
- Transparent AI usage disclosure.

Excluded: authentication, database, persistence or conversation history between requests, RAG, vector database, MCP server, generic autonomous agent harness, background workers, Redis, Kafka, Kubernetes, training and fine-tuning, more than four skills, and more than two skills per request.

The original assessment explicitly says not to spend time building a web API. Therefore implement the CLI and all core requirements FIRST. Include only a minimal optional FastAPI adapter over the same AgentService, in a logically separate commit or optional extension, and optional container deployment. Do not let these extras block or complicate the core submission. Do not claim production readiness, clinical safety, air-gapped operation, or enterprise security. Document production requirements separately.

## 2. Model and provider strategy

Use OpenRouter as the default provider with configuration-driven adapters. Do not hardcode secrets, invent model IDs, use paid models, or select an unrestricted free-model router that might exceed the parameter constraint.

Candidates to verify against current official model cards and live provider metadata before use:
- Generation and LLM routing baseline: qwen/qwen3.8-27b:free (27B language backbone, approximately 28B overall according to the model card; verify the total).
- Generation fallback: qwen/qwen3-32b:free (32.8B total).
- Optional alternative if necessary: google/gemma-3-27b-it:free, if current provider support and total size are confirmed.
- Primary decision-routing candidate: perplexity/pplx-decider-flash-v1.3:free (Qwen3.5-4B backbone; verify full model count, including any vision components).
- Optional decision candidate: perplexity/pplx-decider-v1.3:free (verify total), or nvidia/nemotron-3.5-decision-8b:free only if currently usable.
- Exclude paid Jev from the submitted configuration. Laya may be discussed as a possible local research alternative; do not download or integrate it as an extra runtime dependency.

Investigated Qwen4-35B-A3B: although its marketing name says 35B, the official model card specifies additional n-gram embedding and MTP parameters, making the full model larger than the allowed limit. Its ordinary OpenRouter endpoint is paid, too. Do not use it unless the employer explicitly authorizes a different parameter-count definition and a genuinely free eligible endpoint is independently verified.

Official references:
https://openrouter.ai/docs/guides/features/decisions
https://openrouter.ai/docs/guides/features/structured-outputs
https://openrouter.ai/docs/guides/routing/provider-selection
https://openrouter.ai/docs/api_reference/limits
https://openrouter.ai/docs/faq
https://openrouter.ai/perplexity/pplx-decider-flash-v1.3:free
https://huggingface.co/perplexity-ai/pplx-decider-flash-v1.3
https://huggingface.co/Qwen/Qwen3.8-27B
https://huggingface.co/Qwen/Qwen3-32B
https://huggingface.co/Qwen/Qwen4-35B-A3B

Treat free pricing, parameter count, provider availability, and structured-output support as separate checks. A free model page does not prove access or successful inference. If a candidate is unavailable, choose only an explicitly verified free model within the size cap and document it. Never silently fall back to a paid model. Report unavailable credentials/network honestly. No provider account creation, purchases, or disclosure of confidential documents. Use synthetic/public test prompts only.

Use a thin shared HTTP client (e.g. httpx) with connection reuse, bounded timeout, bounded retries for transient errors, limited output size, and explicit error mapping. Keep chat-completions and Decisions API adapters separate: the latter uses POST /api/v1/decisions, not a chat completions SDK. Require structured output where supported, then independently validate it. Prefer non-thinking or low-effort generation where supported and appropriate.

Use two interchangeable router modes:
- decision: Perplexity Flash provides typed decisions; one request for the four independent skill predicates, plus a bounded order/dependency decision where supported.
- llm: a conventional LLM router produces a validated ordered plan using JSON schema (or validated JSON with bounded repair if necessary).

The entire application must work in LLM-only mode. The decision router is a measurable optimization, not a mandatory dependency. If the decision service fails or cannot produce a coherent plan, allow a single bounded free LLM routing fallback; do not treat provider failure as an ordinary user clarification or fabricate an answer. Keep fallback usage observable.

## 3. Repository layout and engineering conventions

Create a new repository directory, e.g. multi-skill-agent/. Use a src-layout Python package, a pyproject.toml and reproducible dependency constraints or lock file. Choose a stable supported Python version; verify dependency compatibility before pinning. Use explicit type hints, small cohesive modules, clear names, docstrings where useful, no unnecessary abstraction or global mutable request state.

Suggested layout (adjust only to improve clarity):
multi-skill-agent/
  src/multi_skill_agent/
    __init__.py
    __main__.py
    config.py
    schemas.py
    errors.py
    graph.py
    service.py
    cli.py
    api.py
    routing/
      contracts.py
      decision_router.py
      llm_router.py
      policy.py
    providers/
      base.py
      openrouter.py
    skills/
      summarizer.py
      translator.py
      calculator.py
      general_chat.py
    prompts/
      router_v1.txt
      router_v2.txt
      summarizer.txt
      translator.txt
      calculator.txt
      general_chat.txt
    tools/
      arithmetic.py
  tests/
  evaluation/
    dataset.jsonl
    development.jsonl
    run_evaluation.py
    metrics.py
    results/
  examples/
  scripts/
  docs/
  .github/workflows/ci.yml
  pyproject.toml
  dependency lock/constraints
  .env.example
  .gitignore
  .dockerignore
  Dockerfile
  compose.yaml
  Makefile
  README.md
  AGENTS.md

Avoid empty scaffolding. Each file must have a concrete purpose. No duplicate implementations. Do not invent a software license or copyright owner's permission; leave licensing for the repository owner to decide if not specified.

Use settings/env variables, e.g.:
  OPENROUTER_API_KEY=
  OPENROUTER_BASE_URL=https://openrouter.ai/api/v1
  LLM_MODEL=qwen/qwen3.8-27b:free
  LLM_FALLBACK_MODEL=qwen/qwen3-32b:free
  DECISION_MODEL=perplexity/pplx-decider-flash-v1.3:free
  ROUTER_MODE=decision
  ALLOW_PAID_MODELS=false
  ROUTER_THRESHOLD=0.70
  ROUTER_TIMEOUT_SECONDS=...
  LLM_TIMEOUT_SECONDS=...
  MAX_INPUT_CHARS=...
  MAX_OUTPUT_TOKENS=...
  MAX_SKILLS=2

Validate settings, fail closed for unapproved model IDs and price constraints, keep model metadata/allowlist explicit. Enforce the max skills hard limit regardless of config. Use environment or secret file injection. Do not copy .env into the image or commit API keys, raw prompts, credentials, or personal data. Do not log full user data by default. Allow simple diagnostic metadata (model ID, timings, usage, selected skills, error class; no private chain-of-thought).

## 4. LangGraph design and routing contract

Implement a genuine StateGraph with a routing node, validation/decision policy, four explicit skill execution nodes, bounded dispatch, and a result node. Use START, END, conditional edges and/or Command where appropriate. The graph itself must execute the selected nodes, rather than wrapping a monolithic if/else handler. Compile the graph once per service instance if practical, while creating fresh per-request state. No checkpoint backend or persistent memory.

Keep the original prompt, selected skill plan, execution mode, sanitized parsed task input, current step index, intermediate results, final response and diagnostics in request-scoped state. Define a typed plan with an enum for the four skills, at most two unique skills, execution ordering/dependency, optional target-language/clarification fields, and validated status. Do not conflate clarification or unsupported status with a fifth skill.

Decision routing:
- Four named binary questions about intent, not four mutually exclusive choices. Use concise definitions and semantic boundaries, not keywords alone.
- Classify the instructions' requested actions, not words occurring inside quoted source text.
- A text to translate that mentions math is NOT necessarily a calculation request.
- Handle mixed Persian/English, negation, greeting plus a real request, independent requests and dependent tasks.
- Add a small typed order/dependency question when necessary. Four independent probabilities alone do not determine execution order or distinguish independent tasks.
- Use deterministic code to turn results into a bounded plan, rejecting missing, invalid, refused, non-finite, or out-of-range values. Document how thresholds are selected; do not confuse confidence with measured accuracy. Reject more than two required skills explicitly instead of silently truncating.
- A clear general query routes to General Chat; a genuinely incomplete or ambiguous request returns a concise clarification; no-match or unsupported request returns a helpful scope-aware response.
- Distinguish semantic ambiguity, malformed router responses, and provider/network failures. One bounded retry/repair or approved free-model routing fallback only.

Execution:
- For dependent pair requests (e.g. summarize then translate), the second node consumes the first output and the original instruction. Preserve the requested order.
- For independent requests, execute sequentially for simplicity and predictable rate limits (parallelism is not required); each node receives its own task input, and the finalizer returns both outputs clearly labeled.
- Never pass an unrelated intermediate result as a downstream source.
- Avoid an unnecessary extra LLM call just to combine outputs; deterministic formatting is sufficient.
- No unbounded loops; dispatch each selected skill once per successful workflow, with bounded transient retries if needed.
- No cross-request history. Ensure concurrent or repeated requests cannot leak state.

## 5. Prompt engineering and skill quality

Write separate, versioned, concise, professional prompts. Use precise role/task constraints, bounded output schemas, bilingual few-shot examples and counterexamples, explicit separation of trusted task instructions from untrusted source data, and deterministic post-validation. Never request private reasoning traces or rely on long chain-of-thought output. Preserve user language and linguistic nuance.

Router: prioritize intent, explain exact skill boundaries, mixed intent, order, missing text/language, negation, and quoted content. Provide few-shot examples in Persian and English and at least one ambiguous example. Use a normalized valid JSON plan for the LLM baseline.

Summarizer: source-grounded, no invented entities/numbers/facts, preserve key points and qualifications; match requested length/language; handle missing source with clarification. Include few-shot short and structured summaries.

Translator: preserve meaning, names, terminology, numbers, formatting, and tone; translate only the requested source; ask for missing destination language where not inferable; avoid extra commentary. Include Persian-to-English and English-to-Persian examples, technical terminology, and a dependent summary/translation example outside the final evaluation set.

Calculator: extract a bounded expression or validated structured arithmetic arguments with the LLM only when necessary. Normalize Persian/Arabic digits, decimal separators, percent and common arithmetic signs without changing the source text used by other skills. Implement a deterministic arithmetic tool using a restricted parser, Decimal or a carefully specified safe numeric representation. Support common addition, subtraction, multiplication, division, parentheses, and percent calculations. If exponentiation is supported, bound exponent and result magnitude. Reject unsupported operators, names, imports, attribute access, function calls, arbitrary code execution, overly long/nested expressions, division by zero, and non-finite results. Never use unrestricted eval, exec or shell. Return the actual computed result directly, with units/rounding clearly stated when supported. Document numerical assumptions, unsupported cases, and exact tests. The LLM must not invent or alter the computed value.

General Chat: natural concise bilingual responses; no claim that external services or tools were used when they were not. No additional tools or unrestricted autonomous actions.

Document at least one genuine prompt-improvement example: initial prompt, observed error or design issue, final prompt, why it changed, and any measured change on development data. If live evaluation is unavailable, explain the design improvement without inventing measured improvements.

References:
https://docs.langchain.com/oss/python/langgraph/overview
https://docs.langchain.com/oss/python/langgraph/use-graph-api
https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices

## 6. Interfaces

CLI is the first-class interface. Support single-prompt and optional interactive modes, Persian text/Unicode, helpful --help, router mode selection, and a structured JSON output option for evaluation. Each interaction is independent. Return meaningful exit codes for invalid input or infrastructure errors. A clarification is a normal response, not a server fault. Do not require a key for --help, offline unit tests, or evaluating precomputed results. Never embed credentials in commands.

Optional FastAPI adapter:
- POST /v1/agent/run: validated prompt and response schemas, selected skills, result, clarification/status and limited diagnostics.
- GET /health/live: process health only.
- GET /health/ready: local configuration/readiness, not live inference or a remote API call on every probe.
- Use lifespan for shared clients/service and cleanup as appropriate, standard HTTP error handling, request size/time limits, and built-in OpenAPI docs. CLI and API must call the same AgentService. Keep it small, no frontend, no API-specific business logic, bind local/private by default. Explain that deployment without authentication must not be exposed publicly.

## 7. Evaluation and testing — do not fabricate results

Create a fixed held-out manually labeled dataset of exactly 15 diverse test prompts, with English, Persian, and mixed-language inputs. Include all four single skills (ideally at least two of each), at least four distinct two-skill cases (both orders, dependent and independent), and ambiguous, unsupported/no-match, and >2-skill cases. Balance the dataset as far as feasible; document distribution. Each record must include stable ID, language, original prompt, expected skill set, expected ordered plan/execution mode where applicable, expected resolution/fallback, and optional exact expected calculation. Ensure the final set is not copied into few-shot prompts.

Create a separate small development set for prompt and threshold refinement. Freeze final labels before running the final test. Do not tune against the held-out results or relabel failed cases to improve scores.

Implement the evaluation runner for both router modes against the same dataset:
- Exact-match skill-set accuracy, per-class precision/recall/F1, macro and micro F1, support.
- Four-class confusion matrix for unambiguous single-skill rows only, and per-skill binary confusion matrices over multi-label rows.
- Order/dependency accuracy on relevant cases separately from label-set accuracy.
- Fallback/clarification correctness, valid schema rate, failures/refusals and coverage.
- Calculator numerical correctness independently, plus a documented small human-review rubric for summary/translation fidelity, coverage and naturalness.
- Router and end-to-end latency (p50/p95 with small-sample caveat), API calls, tokens and actual reported cost where available. Separate router-only evaluation from complete workflow evaluation.

Write machine-readable JSON/CSV outputs and readable Markdown; generate a small SVG/PNG chart or tables from actual results, not placeholders styled as results. Include example errors and failure analysis. No invented measurements or claims of Persian capability without actual evidence. Never count mocked outputs as real accuracy. If live endpoints are unavailable, save an explicitly marked not-run report with reason, and exact reproducible commands for the owner.

Unit/integration tests must run offline with mock provider clients: schema validation, multidimensional routing, correct node execution and independence, ordered/dependent and independent two-skill plans, no third skill, ambiguity, no-match, malformed JSON/refusal, retry/timeout/429 handling, invalid config, no state leakage, arithmetic security and Persian numerals, CLI error handling and optional API contract. Verify actual calculations without LLM. Add a small explicitly opt-in live test suite using a supplied key, capped requests, and synthetic inputs only. Respect the free quota; use recorded results for repeated metric computation, budget live evaluation across runs, and avoid arbitrary retries. Do not abuse rate limits.

## 8. Packaging, deployment, quality and Git

Use pyproject.toml for packaging and quality tools (pytest, Ruff, optional lightweight type checking). Pin compatible versions without guessing. Prefer minimal dependencies; avoid heavy model packages, Torch, GPU drivers, or local model downloads. Do not introduce paid dependencies.

Create:
- .env.example documented defaults, .gitignore, .dockerignore.
- Makefile targets for install, run, test, lint, format-check, evaluate, build, up, down, and optionally verify; commands must reflect actual files.
- Simple executable bash scripts for local environment setup, running CLI/API and evaluation (set -euo pipefail and clear error messages); no hidden model downloads, secrets, or system-wide installation.
- One slim Dockerfile with non-root user, deterministic dependency installation, secrets excluded from build context, appropriate entrypoint, and optional API command.
- compose.yaml for optional service only; use dev override only if meaningfully different. Bind published ports to localhost, configure healthcheck, no privileged mode or unnecessary volumes. A CLI-only container invocation must be documented. No external infrastructure dependencies.
- Lightweight GitHub Actions CI for import/compile checks, offline tests, lint and optional compose validation, no live API requests on every commit.
- Local development commands and clean startup/shutdown.

Use a dedicated sandbox virtual environment if supported. Install only required small dependencies if allowed. Run static checks, test suite, compilation, CLI smoke tests, mocked end-to-end tests, optional API tests, and compose config validation when available. Run container build only if Docker and the sandbox permit it; otherwise document it as unverified. Run live tests only if an authorized key exists and supported free endpoints are reachable. Do not expose credentials or spend money. Fix concrete failures until feasible checks pass. Distinguish blocked checks from failures and passes.

If Git is available, initialize a local Git repository and create focused logical commits (e.g. scaffold/config; providers/router/graph; skills/CLI; evaluation/tests; optional API/deployment; docs). Use existing valid Git identity or ask the owner to commit if identity is missing; do not impersonate me. No remote creation, publishing, pushing, or other external changes. Optionally create a Git bundle if commits were created. Provide commands for me to create a private GitHub repo, add origin and push after reviewing. Do not include the employer's private original assessment in any public repository.

## 9. Documentation and AI-assisted development

Write a polished English README, with a clear title and product/purpose summary, quick start, prerequisites, exact commands for cloning after a remote exists, local virtual environment installation, configuration, CLI sample requests and outputs, optional API and Docker instructions, architecture diagram, routing rationale, skill prompt design, Persian support, multi-skill/fallback policy, model IDs and verified parameter counts/prices, test/evaluation results, limitations/assumptions, and production-readiness gaps. Keep it evaluator-friendly, not a marketing document.

Provide:
- docs/PROJECT_SPEC.md: public-safe paraphrased requirements, acceptance criteria, traceability matrix. Clearly mark mandatory vs optional.
- docs/ARCHITECTURE.md: components, typed state and dataflow, interfaces, failure modes, design decisions and tradeoffs.
- docs/PROMPT_ENGINEERING.md: prompt versions, examples, rationale and supported languages.
- docs/EVALUATION.md: dataset design, method, reproducibility, results and error analysis.
- docs/DEPLOYMENT.md: local and Docker commands, configuration, health checks, troubleshooting and safety limitations.
- docs/AI_USAGE.md: accurate disclosure that ChatGPT assisted in planning, code generation, testing and documentation as actually performed, and list the spec/prompt/instruction artifacts. Distinguish work performed by the assistant from user review. Do not claim human validation or tools that were not used.
- AGENTS.md: repository-specific development rules, structure, commands, test gates and no-secrets policy. Save this development prompt as a disclosure artifact (with any private data/secrets removed) in docs/AI_DEVELOPMENT_PROMPT.md.
- Use professional Mermaid architecture, graph, data flow and sequence diagrams. Export a small actual LangGraph topology diagram if feasible. Optional self-contained local HTML diagram only if it adds clarity without external scripts or core runtime dependencies.
- Graphify may optionally be used for source structure review if already installed and permitted (https://github.com/Graphify-Labs/graphify). It must not be a runtime dependency or transmit the repository/private assessment to another service. If it's not used, document it as an optional future local developer tool, not as completed work.

## 10. Final acceptance and delivery

Do not stop after plans. Implement all mandatory source and tests, then bounded optional extras, then verify and document. Use actual sandbox file and terminal capabilities where available. Do not pretend to create files, run tests, create commits, validate APIs, or build containers if you cannot.

Return:
1. One downloadable ZIP containing the entire project with sources, tests, docs, config examples, scripts, diagrams and any real evaluation outputs. Exclude .env, secrets, virtual environments, caches, downloaded models, private employer documents, and unnecessary build artifacts. Check archive contents and extractability.
2. A Git bundle only if local commits actually exist, plus exact local GitHub push commands. No external publication.
3. Concise implementation report: file tree, exact tested versions, actual commands and pass/fail/skip counts, real model/provisioning status, evaluation results (or explicit not-run reason), and remaining local acceptance steps.
4. A short assessor-facing checklist mapping each employer requirement to the relevant file/test. Indicate the optional API/Docker additions separately.
5. Exact commands to run the project and the live evaluation locally with a valid authorized free-tier API key.

Quality bar: clear, small, reliable code; focused scope; real tool-based arithmetic; validated bilingual multi-label routing; reproducible honest evaluation; no unsupported claims. Apply the specified constraints throughout. Begin implementation immediately.
