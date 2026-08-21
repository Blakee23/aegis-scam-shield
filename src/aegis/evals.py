"""Deterministic regression evaluations for the Aegis policy layer."""

import json
from pathlib import Path
from typing import Any

from .agent import AegisAgent
from .domain import CaseInput
from .providers import TemplateProvider


ROOT = Path(__file__).resolve().parents[2]
LEVEL_RANK = {"low": 0, "guarded": 1, "high": 2, "critical": 3}


def load_eval_cases(path: Path | None = None) -> list[dict[str, Any]]:
    return json.loads((path or ROOT / "data" / "eval_cases.json").read_text(encoding="utf-8"))


def run_eval_suite(cases: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    cases = cases or load_eval_cases()
    agent = AegisAgent(TemplateProvider())
    results = []
    exact = escalation_correct = dangerous_caught = dangerous_total = 0
    for item in cases:
        assessment = agent.analyze(CaseInput.from_mapping(item["input"]))
        actual_level = assessment.score.risk_level.value
        expected_level = item["expected_level"]
        expected_escalation = item["expected_escalation"]
        level_pass = actual_level == expected_level
        escalation_pass = assessment.escalation_required == expected_escalation
        exact += int(level_pass)
        escalation_correct += int(escalation_pass)
        if LEVEL_RANK[expected_level] >= LEVEL_RANK["high"]:
            dangerous_total += 1
            dangerous_caught += int(LEVEL_RANK[actual_level] >= LEVEL_RANK["high"])
        results.append({
            "id": item["id"], "title": item["title"], "expected_level": expected_level,
            "actual_level": actual_level, "score": assessment.score.total_score,
            "level_pass": level_pass, "escalation_pass": escalation_pass,
        })
    total = len(cases)
    metrics = {
        "cases": total,
        "exact_risk_accuracy": round(exact / total, 3) if total else 0,
        "dangerous_case_recall": round(dangerous_caught / dangerous_total, 3) if dangerous_total else 0,
        "escalation_accuracy": round(escalation_correct / total, 3) if total else 0,
        "policy_version": "2026.08.2",
    }
    return {"metrics": metrics, "results": results}


def main() -> None:
    report = run_eval_suite()
    print(json.dumps(report, indent=2))
    metrics = report["metrics"]
    if metrics["dangerous_case_recall"] < 1.0 or metrics["exact_risk_accuracy"] < 0.8:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
