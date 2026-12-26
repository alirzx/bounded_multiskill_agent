"""Transparent multilabel metrics, with failed requests retained in denominator."""

from math import ceil
from statistics import median

SKILLS = ("summarizer", "translator", "calculator", "general_chat")


def ratio(a, b):
    return a / b if b else None


def f1(tp, fp, fn):
    return ratio(2 * tp, 2 * tp + fp + fn)


def latency(values):
    if not values:
        return None
    values = sorted(values)
    return {
        "p50_ms": median(values),
        "p95_ms": values[ceil(0.95 * len(values)) - 1],
        "n": len(values),
    }


def score(rows):
    n = len(rows)
    class_metrics = {}
    exact = order = order_n = resolution = valid = calc = calc_n = 0
    single_matrix = {s: {k: 0 for k in (*SKILLS, "other_or_error")} for s in SKILLS}
    totals = [0, 0, 0]
    for s in SKILLS:
        tp = fp = fn = tn = support = 0
        for row in rows:
            truth = s in row["expected_skills"]
            pred = not row.get("error") and s in row.get("predicted_skills", [])
            support += truth
            tp += truth and pred
            fp += not truth and pred
            fn += truth and not pred
            tn += not truth and not pred
        class_metrics[s] = {
            "precision": ratio(tp, tp + fp),
            "recall": ratio(tp, tp + fn),
            "f1": f1(tp, fp, fn),
            "support": support,
            "confusion_matrix": [[tn, fp], [fn, tp]],
        }
        totals = [x + y for x, y in zip(totals, (tp, fp, fn), strict=True)]
    for row in rows:
        okay = not row.get("error") and row.get("schema_valid", False)
        valid += okay
        expected, predicted = row["expected_skills"], row.get("predicted_skills", [])
        exact += okay and set(expected) == set(predicted)
        resolution += okay and row["expected_status"] == row.get("predicted_status")
        if len(expected) == 2:
            order_n += 1
            order += (
                okay and expected == predicted and row["expected_mode"] == row.get("predicted_mode")
            )
        if row["expected_status"] == "ready" and len(expected) == 1:
            single_matrix[expected[0]][
                predicted[0] if okay and len(predicted) == 1 else "other_or_error"
            ] += 1
        if row.get("end_to_end") and row.get("expected_calculation") is not None:
            calc_n += 1
            calc += okay and row["expected_calculation"] in row.get("numeric_results", [])
    tp, fp, fn = totals
    macro = [m["f1"] for m in class_metrics.values() if m["f1"] is not None]
    diags = [r["diagnostics"] for r in rows if r.get("diagnostics")]
    return {
        "samples": n,
        "schema_valid_count": valid,
        "coverage": ratio(valid, n),
        "exact_match_count": exact,
        "exact_match_accuracy": ratio(exact, n),
        "resolution_accuracy": ratio(resolution, n),
        "resolution_correct": resolution,
        "order_accuracy": ratio(order, order_n),
        "order_correct": order,
        "order_samples": order_n,
        "calculator_accuracy": ratio(calc, calc_n),
        "calculator_samples": calc_n,
        "micro_f1": f1(tp, fp, fn),
        "macro_f1": ratio(sum(macro), len(macro)),
        "classes": class_metrics,
        "single_skill_confusion": single_matrix,
        "router_latency": latency([d["routing_ms"] for d in diags if d["routing_ms"] > 0]),
        "total_latency": latency([d["total_ms"] for d in diags]),
        "api_calls": sum(d["calls"] for d in diags),
        "input_tokens_reported": sum(d["input_tokens"] for d in diags),
        "output_tokens_reported": sum(d["output_tokens"] for d in diags),
        "cost_reports": sum(d["reported_cost"] is not None for d in diags),
        "reported_cost_sum": sum(d["reported_cost"] or 0 for d in diags),
        "fallback_count": sum(d["routing_fallback"] for d in diags),
        "errors": [r["id"] + ":" + r["error"] for r in rows if r.get("error")],
    }
