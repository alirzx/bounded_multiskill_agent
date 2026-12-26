import json
from pathlib import Path

from evaluation.metrics import score


def test_dataset_and_development_disjoint():
    root = Path(__file__).parents[1] / "evaluation"
    held = [json.loads(s) for s in (root / "dataset.jsonl").read_text().splitlines()]
    dev = [json.loads(s) for s in (root / "development.jsonl").read_text().splitlines()]
    assert len(held) == 15
    assert len({r["id"] for r in held}) == 15
    assert not {r["prompt"] for r in held} & {r["prompt"] for r in dev}
    assert sum(len(r["expected_skills"]) == 2 for r in held) == 4
    assert {r["language"] for r in held} == {"fa", "en", "mixed"}
    assert all(len(r["expected_skills"]) <= 2 for r in held)


def test_multilabel_metrics_include_failures():
    rows = [
        {
            "id": "test1",
            "expected_skills": ["translator", "summarizer"],
            "expected_status": "ready",
            "expected_mode": "chained",
            "predicted_skills": ["summarizer", "translator"],
            "predicted_mode": "chained",
            "predicted_status": "ready",
            "schema_valid": True,
        },
        {
            "id": "test2",
            "expected_skills": [],
            "expected_status": "unsupported",
            "expected_mode": "none",
            "error": "timeout",
        },
    ]
    m = score(rows)
    assert m["exact_match_accuracy"] == 0.5
    assert m["order_accuracy"] == 0
    assert m["coverage"] == 0.5
    assert m["micro_f1"] == 1
