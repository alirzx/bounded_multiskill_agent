# Repository instructions

- Primary contract: docs/PROJECT_SPEC.md. CLI first. Exactly four skills,
  maximum two per request; no storage or history. API is optional and disabled
  by default. Keep LangGraph actual node dispatch, Pydantic validation and safe
  arithmetic invariant. Do not add a generic agent harness or infrastructure.
- Use only explicitly approved free-tier model IDs under the total-size cap;
  verify catalog prices; no paid or unrestricted router. No hardcoded secrets.
- Use `make install-api`, `make verify`; live runs are explicitly opt-in and
  budgeted, use synthetic inputs only. Never fabricate results or count mocks as
  LLM accuracy. Keep held-out labels frozen; tune on development set.
- Keep source in src/multi_skill_agent, prompts in packaged prompts/, tests in
  tests/, evaluation outside runtime. Use concise type-safe modules and Ruff.
- Keep git commits focused; do not make a remote or publish without user approval.
  Do not commit .env, keys, private employer documents, raw private user data,
  virtual environments, caches or model weights. Document new AI assistance.
