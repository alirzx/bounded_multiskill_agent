# Evaluation protocol

**Live assessment NOT RUN** — sandbox had no authorized API key. Catalog GET
requests and offline tests are not model inference or a quality benchmark. The
15-row final set is available and the runner is reproducible. No numbers have
been invented.

## Data

`evaluation/dataset.jsonl` contains 15 synthetic, explicitly labeled cases:
8 singles (two per skill), 4 duals (both summary/translation orders, independent
translation/calculator and chat/calculator), 3 edge cases (missing input,
unsupported action, >2). Persian, English and mixed instructions included.
The text and labels were authored by ChatGPT during implementation and are
pending human review; the frozen file is not training data. Five separate
development prompts are available in `development.jsonl`.

For non-executable >2 or unsupported cases the expected actionable plan is empty.
Raw detected labels are also recorded for analysis but not used in selected-plan
exact match. A known missing source can retain its intended skill with status
clarify. `expected_mode` is none for these cases. No post-test relabeling to
improve reported performance.

## Methods

- Primary: subset accuracy = number of exact skill-set matches / all examples.
  Provider failure or invalid schema counts as incorrect even if gold is empty.
- Micro and macro F1 use per-class binary TP/FP/FN/TN; null when mathematically
  undefined. Failed/unattempted predictions treated as no positive labels for F1;
  this cannot inflate exact match or coverage.
- Four binary confusion matrices, with row/column arrangement [[TN, FP],[FN, TP]].
  Separate single-skill matrix with an explicit other/error column to avoid
  dropping multi-label mistakes on single-label examples.
- Exact ordered skills and mode on pair cases; separate resolution accuracy.
- Schema validity and coverage (all rows denominator). E2E errors may lose a valid
  routed plan; router-only phase measures the router independently.
- Expected calculator numeric strings compared to actual tool result, not final
  prose. Numeric accuracy measured only in E2E phase.
- Latency p50 = median and p95 = nearest rank, with n shown; with 15 cases it is
  descriptive only. Counts include failed inference attempts, not catalog reads.
  Usage/cost only when provider reported it; no claimed zero cost if missing.
- E2E result text is retained for optional local human evaluation. The report
  flags failed rows and mismatches, including order. Output records may contain
  synthetic prompts; only use the supplied public/synthetic dataset.

`--budget` is an explicit maximum number of inference HTTP attempts (1–50);
shared provider 429 or exhausted budget stops and records all remaining rows as
not attempted. Catalog reads are not inference. Run separately across sessions
as quota allows, never abuse free rate limits. Each phase writes records.json,
records.csv, metrics.json and REPORT.md. Recompute from records without a key.

## Human review rubric (not yet performed)

| Skill | Dimension | 0 | 1 | 2 |
|---|---|---|---|---|
| Summary | factual faithfulness | misleading/invented | minor distortion | source-grounded |
| Summary | coverage | misses main point | partial | captures key claims/qualifications |
| Summary | format | violates length/language | minor issue | requested format |
| Translation | fidelity | wrong meaning | minor semantic shift | preserves meaning |
| Translation | terms/numbers | changed facts | small errors | preserved |
| Translation | fluency | unintelligible | understandable | natural and correct |
| Chat | relevance and language | wrong/off-topic | partially useful | appropriate |
| Calculator | numeric correctness | wrong/absent | n/a | exact tool result |

Report individual examples and reasons, not an invented aggregate; inspect
Persian and English separately. Do not send private assessment or industrial
data to a model for scoring. See README exact commands.

## References

[Scikit-learn multilabel subset accuracy](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.accuracy_score.html)
and [binary multilabel confusion matrices](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.multilabel_confusion_matrix.html).
The local metrics implementation is dependency-light and tested; no scikit-learn
runtime package is required.
