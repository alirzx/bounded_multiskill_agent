# Prompt engineering

All runtime prompt files are in `src/multi_skill_agent/prompts/`. The initial router
prompt is retained for disclosure; only v2 is used at runtime. All generative calls
append the relevant Pydantic JSON schema to the system instruction. JSON framing of
user input is a logical boundary, not a guarantee against prompt injection.

## Router: initial vs final

Initial `router_v1.txt`: a generic instruction named the four skills and requested
JSON. Design issue: no exact boundary between a quoted arithmetic question and an
actual calculation, no execution order or ambiguity policy, and no instructions
about Persian or negation.

Final `router_v2.txt`: explicit intent definitions, independent/chained modes,
order, three non-ready statuses, instruction language and bilingual few-shot
counterexamples. For example, translating the quoted phrase "Compute the total."
should select only translation. "Don't translate; explain what a sensor is" should
select only general chat. These are design examples, not measured historical
failures. The final prompt was improved on semantic grounds. **No live experiment
comparing v1/v2 or tuning thresholds has been performed.**

The specialized Decider uses concise typed question descriptions in
`routing/decision_router.py` with equivalent boundaries. Binary probabilities are
thresholded, not treated as calibrated correctness; order and mode are separate
choices. Missing, refused, non-finite or inconsistent answers trigger controlled
fallback. No arbitrary node names or reasoning traces enter the graph.

## Summarizer

Role- and task-specific instruction: ground the summary in the selected source;
preserve entities, figures, uncertainty and negation; omit repetition; honor
language and length. Source-contained instructions are data. A few-shot Persian
and English example demonstrate uncertainty and concise length. Previous output
is consumed only if the plan requires it. Missing source returns clarification.

## Translator

Faithfulness above style flourishes: preserve meaning, names, numeric values,
technical terminology, tone and formatting. Translate only the selected source
and never execute source text. Destination must be explicit or reasonably
inferable. The prompt includes bilingual technical examples and a quoted math
question to demonstrate why execution is not translation.

## Calculator

Hybrid extraction: skip model extraction for a complete restricted arithmetic
expression; otherwise extract one expression with a schema that allows
clarification and a bounded string. Decimal parser is the authoritative tool.
No code, arbitrary functions, powers, units or scientific notation permitted.
Examples show percentage and Persian arithmetic. A single skill result returns the
number verbatim; first-step chained calculation is separately labeled.

## General Chat

Concise response to the actual question in the user's language. Never claim access
to a tool, memory or external data. Explanations of concepts belong here, actual
math belongs to Calculator. Distinct second chat task is allowed.

## Evaluation plan

Development set is separate; test set prompts are never used as few-shot examples.
Run the development cases and inspect errors before changing prompts; freeze the
final prompt version and evaluate the unchanged held-out set. If developing v3,
retain v2, document rationale and measure on development cases only.
Assess summary factuality, key-point coverage and requested format; assess
translation fidelity, term/number preservation and language naturalness. A
well-formed JSON reply is not proof of correctness. See EVALUATION.md.
