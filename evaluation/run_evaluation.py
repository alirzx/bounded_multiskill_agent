"""Opt-in live evaluation with safety budget; recompute metrics without a key."""

import argparse
import csv
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from pydantic import ValidationError

from multi_skill_agent.config import Settings
from multi_skill_agent.errors import AgentError, BudgetError, RateLimitError
from multi_skill_agent.service import AgentService
from multi_skill_agent.trace import CallBudget

from .metrics import score

ROOT = Path(__file__).parent


def read_dataset(path):
    return [
        json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()
    ]


def report(rows, out, *, metadata):
    out.mkdir(parents=True, exist_ok=True)
    metrics = score(rows)
    (out / "records.json").write_text(
        json.dumps({"metadata": metadata, "rows": rows}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    (out / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    columns = [
        "id",
        "language",
        "expected_skills",
        "predicted_skills",
        "expected_mode",
        "predicted_mode",
        "expected_status",
        "predicted_status",
        "schema_valid",
        "error",
    ]
    with (out / "records.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    k: json.dumps(v, ensure_ascii=False) if isinstance(v, list) else v
                    for k, v in row.items()
                }
            )
    lines = [
        "# Evaluation",
        "",
        f"Source: {metadata.get('source')}",
        f"Mode: {metadata.get('router')}; phase: {metadata.get('phase')}",
        f"Dataset SHA256: {metadata.get('dataset_sha256')}",
        "",
        "| Metric | Value |",
        "|---|---|",
    ]
    for k in (
        "samples",
        "coverage",
        "exact_match_accuracy",
        "micro_f1",
        "macro_f1",
        "resolution_accuracy",
        "order_accuracy",
        "calculator_accuracy",
        "api_calls",
        "fallback_count",
    ):
        lines.append(f"| {k} | {metrics[k]} |")
    lines += [
        "",
        "| Skill | Precision | Recall | F1 | Support | TN/FP/FN/TP |",
        "|---|---:|---:|---:|---:|---|",
    ]
    for s, m in metrics["classes"].items():
        lines.append(
            f"| {s} | {m['precision']} | {m['recall']} | {m['f1']} | {m['support']} | {m['confusion_matrix']} |"
        )
    lines += ["", "## Failures and mismatches"]
    for r in rows:
        if (
            r.get("error")
            or set(r["expected_skills"]) != set(r.get("predicted_skills", []))
            or r["expected_status"] != r.get("predicted_status")
            or (
                len(r["expected_skills"]) == 2
                and (
                    r["expected_skills"] != r.get("predicted_skills")
                    or r["expected_mode"] != r.get("predicted_mode")
                )
            )
        ):
            lines.append(
                f"- {r['id']}: expected {r['expected_skills']} / {r['expected_status']}; "
                f"got {r.get('predicted_skills')} / {r.get('predicted_status')}; "
                f"error={r.get('error', '')}"
            )
    lines += [
        "",
        "Missing metrics are null, not zero. Small sample; p95 is nearest rank.",
        "Costs include only returned usage. This is not a Persian-language quality certification.",
    ]
    (out / "REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Report: {out}; exact-match={metrics['exact_match_accuracy']}")


def run(args):
    if args.recompute:
        payload = json.loads(args.recompute.read_text(encoding="utf-8"))
        report(payload["rows"], args.out, metadata=payload["metadata"])
        return 0
    if not args.live:
        raise SystemExit("Use --live with authorized key, or --recompute records.json.")
    settings = Settings(router_mode=args.router)
    settings.require_key()
    budget = CallBudget(args.budget)
    dataset_path = ROOT / ("development.jsonl" if args.development else "dataset.jsonl")
    data = read_dataset(dataset_path)
    rows = []
    stopped = None
    with AgentService(settings, budget=budget) as service:
        for record in data:
            row = {**record, "end_to_end": args.phase == "e2e", "schema_valid": False}
            if stopped:
                row["error"] = "not_attempted:" + stopped
            else:
                try:
                    result = (
                        service.route(record["prompt"])
                        if args.phase == "router"
                        else service.run(record["prompt"])
                    )
                    row.update(
                        schema_valid=True,
                        predicted_skills=result.plan.model_dump(mode="json")["skills"],
                        predicted_mode=result.plan.mode.value,
                        predicted_status=result.plan.status.value,
                        detected_skills=[s.value for s in result.detected_skills],
                        diagnostics=result.diagnostics.model_dump(mode="json"),
                    )
                    if args.phase == "e2e":
                        row.update(
                            response=result.response,
                            execution_status=result.status,
                            numeric_results=[
                                r.numeric_result
                                for r in result.results
                                if r.numeric_result is not None
                            ],
                        )
                except AgentError as exc:
                    row["error"] = exc.code
                    if hasattr(exc, "diagnostics"):
                        row["diagnostics"] = exc.diagnostics.model_dump(mode="json")
                    if isinstance(exc, (BudgetError, RateLimitError)):
                        stopped = exc.code
            rows.append(row)
    report(
        rows,
        args.out,
        metadata={
            "source": "live_openrouter",
            "router": args.router,
            "phase": args.phase,
            "dataset": dataset_path.name,
            "dataset_sha256": hashlib.sha256(dataset_path.read_bytes()).hexdigest(),
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "inference_budget": args.budget,
            "attempted_calls": budget.count,
            "generation_model": settings.llm_model,
            "decision_model": settings.decision_model,
        },
    )
    return 0


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--live", action="store_true")
    p.add_argument("--router", choices=["decision", "llm"], default="decision")
    p.add_argument("--phase", choices=["router", "e2e"], default="router")
    p.add_argument("--development", action="store_true")
    p.add_argument("--budget", type=int, choices=range(1, 51), default=30, metavar="1..50")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--recompute", type=Path)
    try:
        return run(p.parse_args())
    except ValidationError:
        p.exit(2, "configuration_error: invalid settings; check .env.example\n")
    except AgentError as exc:
        p.exit(2, f"{exc.code}: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
