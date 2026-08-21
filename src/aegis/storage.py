"""Small SQLite audit store with no external dependencies."""

from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
from typing import Any

from .domain import Assessment, ValidationError
from .privacy import minimize_assessment_payload


class AssessmentStore:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path, timeout=5)
        connection.row_factory = sqlite3.Row
        return connection

    def _initialize(self) -> None:
        with self._connect() as connection:
            connection.execute("PRAGMA journal_mode=WAL")
            connection.execute(
                "CREATE TABLE IF NOT EXISTS assessments ("
                "assessment_id TEXT PRIMARY KEY, created_at TEXT NOT NULL, risk_level TEXT NOT NULL, "
                "risk_score INTEGER NOT NULL, escalation_required INTEGER NOT NULL, payload TEXT NOT NULL)"
            )

    def save(self, assessment: Assessment) -> dict[str, Any]:
        payload = minimize_assessment_payload(assessment.to_dict())
        with self._connect() as connection:
            connection.execute(
                "INSERT OR REPLACE INTO assessments VALUES (?, ?, ?, ?, ?, ?)",
                (assessment.assessment_id, assessment.created_at, assessment.score.risk_level.value,
                 assessment.score.total_score, int(assessment.escalation_required), json.dumps(payload)),
            )
        return payload

    def get(self, assessment_id: str) -> dict[str, Any] | None:
        with self._connect() as connection:
            row = connection.execute("SELECT payload FROM assessments WHERE assessment_id = ?", (assessment_id,)).fetchone()
        return json.loads(row["payload"]) if row else None

    def recent(self, limit: int = 20) -> list[dict[str, Any]]:
        limit = max(1, min(limit, 100))
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT payload FROM assessments ORDER BY created_at DESC LIMIT ?", (limit,)
            ).fetchall()
        return [json.loads(row["payload"]) for row in rows]

    def add_review(self, assessment_id: str, review: dict[str, Any]) -> dict[str, Any]:
        payload = self.get(assessment_id)
        if payload is None:
            raise KeyError(assessment_id)
        reviewer = str(review.get("reviewer", "")).strip()[:100]
        decision = str(review.get("decision", "")).strip().lower()
        notes = str(review.get("notes", "")).strip()[:1_000]
        if len(reviewer) < 2:
            raise ValidationError("A reviewer name or role is required.")
        if decision not in {"confirmed_scam", "likely_safe", "needs_follow_up"}:
            raise ValidationError("Decision must be confirmed_scam, likely_safe, or needs_follow_up.")
        payload["review"] = {
            "reviewer": reviewer,
            "decision": decision,
            "notes": notes,
            "reviewed_at": datetime.now(timezone.utc).isoformat(),
        }
        with self._connect() as connection:
            connection.execute(
                "UPDATE assessments SET payload = ? WHERE assessment_id = ?",
                (json.dumps(payload), assessment_id),
            )
        return payload
