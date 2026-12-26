# System design

## Components & boundaries

```mermaid
flowchart LR
    CLI["CLI / evaluation"] --> S["AgentService"]
    API["Optional FastAPI"] --> S
    S --> G["Compiled StateGraph"]
    G --> R["Routing adapters + policy"]
    R --> H["OpenRouter HTTP client"]
    G --> K["Four skills"]
    K --> H
    K --> A["Deterministic arithmetic"]
    H --> C["Chat completions"]
    H --> D["Decisions"]
```

AgentService compiles the graph once and invokes it with a fresh TypedDict state.
There are no checkpointers, stores, task queues or histories. A per-instance HTTP
client reuses connections; a lock protects model-catalog cache initialization.
The specific graph nodes route, summarizer, translator, calculator, general_chat,
and finalize are real LangGraph nodes. `dispatch` chooses the next node from the
validated plan and stops after two steps or clarification. The exported actual
topology is [LANGGRAPH_TOPOLOGY.mmd](LANGGRAPH_TOPOLOGY.mmd).

## Request dataflow

| State field | Owner / meaning |
|---|---|
| prompt | exact original source, not mutated |
| trace | request-local timings, usage and budgets |
| route_only | exit immediately after selection for evaluation |
| detected_skills | raw semantic labels, can record >2 for analysis |
| plan | Pydantic validated mode/status/language and at most 2 ordered skills |
| index | sequential step cursor |
| results | immutable list replacement on each skill result |
| final | plan, result list, status, response and diagnostics |

```mermaid
sequenceDiagram
    participant U as CLI
    participant S as AgentService
    participant G as StateGraph
    participant R as Router
    participant P as OpenRouter
    U->>S: raw prompt
    S->>G: new state
    G->>R: semantic intent
    R->>P: typed decisions or JSON classification
    P-->>R: candidate data
    R-->>G: validated plan
    alt Two dependent tasks
      G->>P: skill 1, original prompt
      P-->>G: result 1
      G->>P: skill 2, original prompt + result 1
      P-->>G: result 2
    else Calculator
      G->>G: parse restricted expression and Decimal calculation
    else Independent tasks
      G->>P: skill-specific task(s) using original input
      P-->>G: results
    end
    G-->>S: deterministic finalization
    S-->>U: response + diagnostics
```

The diagram simplifies extraction: a natural-language arithmetic request may make
one LLM expression extraction call before a tool computes the real answer.

## ADRs

1. **Bounded workflow instead of autonomous agent.** Known four skills and two-step
   upper bound allow predictable control and validation. No hand-built generic harness.
2. **Decision router + LLM baseline.** Four independent binary judgments avoid
   forced single labels. Additional typed questions determine resolution, dependency,
   first skill and language. Uncertain/borderline scores or contradictory choices
   invoke one LLM route fallback. The selected-skill list is validated after decoding.
   A false positive across more than two labels returns a limit response rather than
   silently dropping work. The .70/.10 parameters are engineering starting points,
   not calibrated thresholds.
3. **JSON-mode rather than assumed strict schema support.** The selected Gemma free
   endpoint advertises JSON formatting but not schema enforcement. Models receive the
   schema and Pydantic checks it; malformed/refused results are errors. No text regex
   guessing, no private chain-of-thought or prompt history in diagnostics.
4. **Sequential independent execution.** Lower complexity, predictable API quotas,
   no reducer or racing state update needed. Chained mode passes previous output;
   independent mode passes original prompt only. Each skill isolates its relevant
   subtask through its own instructions. This is intentionally not general multi-agent
   concurrency or multi-intent extraction infrastructure.
5. **Calculator is tool-driven.** A compact recursive descent parser handles
   bounded tokens, length, nesting and numeric magnitude with Decimal. No dynamic
   execution. Only numeric extraction may rely on the LLM; formatter cannot change
   a numeric result. A chain with first Calculator includes the verified number separately.
6. **CLI first, API adapter optional.** One shared service, independent configuration.
   No authentication, so use loopback/private isolated environment only.

## Failure paths

| Condition | Handling |
|---|---|
| Ambiguous/missing data | clarify (control status, no fifth skill) |
| Outside capability | unsupported message |
| >2 distinct intents | too_many; zero executed nodes |
| Invalid plan or model JSON | bounded alternate routing/model where eligible |
| Inference timeout/5xx | max 1 short retry per upstream request; then controlled error/fallback |
| 429 | report rate limit immediately; no retry or cross-provider evasion |
| Missing/free-ineligible model | fail closed; try only configured approved fallback |
| Division by zero/unsupported expression | calculator clarification/error; never guess |
| No auth/key | startup config error; no provider request |
| Request too large | input validation; API body cap also applies before parsing |
| Live budget exhausted | stop evaluation and account for unattempted rows |

The request deadline is best-effort around HTTP calls and streaming chunks; catalog
requests have their own bounded timeout. No hard deadline for serving a slow HTTP
request body, no production admission control or distributed quotas. Provider calls
are bounded but local readiness does not guarantee remote availability.

## Privacy and limitations

Only necessary original user request, skill instructions and explicit intermediate
output are sent to the configured external provider. Do not send sensitive industrial
data. No application request persistence, external tracing is disabled explicitly.
Provider-side retention is outside this prototype's control. This is not air-gapped.
For real production: security review, data policy, local validated inference,
auth/authorization, ingress limits, audited telemetry, more rigorous language and
calculation testing, model version pinning, separate worker capacity planning.
