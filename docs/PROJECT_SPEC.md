# Public-safe project specification

Goal: evaluate engineering judgment with a small bilingual intent router and reliable
four-skill execution. This is a paraphrase, not the employer's original document.

## Acceptance and traceability

| Requirement | Implementation | Evidence / status |
|---|---|---|
| Four exact skills | `schemas.Skill`, `skills/` | explicit node tests pass |
| Initial structured routing | `routing/`, `schemas.RouteCandidate/RoutePlan` | schema and mock API contract tests |
| Original request and selected nodes | `graph.py`, `skills/common.py` | input propagation tests |
| At most 2 skills | `routing/policy.py`, `graph.dispatch` | >2 and invalid plan tests |
| Independent & dependent pair | `graph.skill_node` | both ordering and separate input tests |
| Real calculator tool | `tools/arithmetic.py`, `skills/calculator.py` | actual offline arithmetic assertions |
| Persian and English | `prompts/`, Unicode CLI, arithmetic normalization, dataset | offline Unicode tests pass; live quality pending |
| Free model ≤35B | `config.py`, `providers/openrouter.py` | public catalog verified; inference pending |
| CLI | `cli.py` | help, validation, error-exit tests |
| Defined fallback | `routing/router.py`, `graph.finalize` | ambiguity, 429, malformed decision tests |
| 10–15 eval prompts + accuracy | `evaluation/dataset.jsonl`, runner and metrics | 15 labels frozen; live accuracy not run |
| Prompt improvement | `prompts/router_v1.txt`, `router_v2.txt`, docs | design rationale; live comparison pending |
| Documentation | README and docs | written; owner review pending |
| AI disclosure | AGENTS, AI_USAGE, AI_DEVELOPMENT_PROMPT | included |
| Git workflow (bonus) | incremental local commits, feature branch | local only |
| Docker / FastAPI (optional) | Dockerfile, compose, api adapter | mocked API tested; Docker unverified |
| GitHub delivery | local ZIP and bundle | owner must create private remote after review |

No database, cross-request memory, more than four skills, more than two executed per request,
RAG, MCP, auth, training, queue or deployment infrastructure. The optional API is a thin
adapter over the core, not part of the main assessment path.
