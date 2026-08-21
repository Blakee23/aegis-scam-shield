"""Domain objects shared by the policy engine, providers, and API."""

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import uuid4


class RiskLevel(str, Enum):
    LOW = "low"
    GUARDED = "guarded"
    HIGH = "high"
    CRITICAL = "critical"


class ValidationError(ValueError):
    """Raised when an intake payload cannot become a safe case object."""


@dataclass(frozen=True)
class CaseInput:
    description: str
    channel: str = "unknown"
    claimed_identity: str = ""
    requested_action: str = ""
    money_or_information_shared: bool = False
    caller_still_connected: bool = False
    clicked_link_or_installed_software: bool = False
    shared_credentials_or_codes: bool = False
    sent_money: bool = False

    @classmethod
    def from_mapping(cls, value: dict[str, Any]) -> "CaseInput":
        if not isinstance(value, dict):
            raise ValidationError("The request body must be a JSON object.")
        description = str(value.get("description", "")).strip()
        if len(description) < 12:
            raise ValidationError("Please provide at least 12 characters describing what happened.")
        if len(description) > 8_000:
            raise ValidationError("The description must be 8,000 characters or fewer.")
        allowed_channels = {"phone", "text", "email", "social", "website", "in_person", "unknown"}
        channel = str(value.get("channel", "unknown")).lower().strip()
        if channel not in allowed_channels:
            raise ValidationError(f"Unsupported channel: {channel}")
        claimed_identity = str(value.get("claimed_identity", "")).strip()[:240]
        requested_action = str(value.get("requested_action", "")).strip()[:500]
        boolean_fields = (
            "money_or_information_shared",
            "caller_still_connected",
            "clicked_link_or_installed_software",
            "shared_credentials_or_codes",
            "sent_money",
        )
        flags: dict[str, bool] = {}
        for name in boolean_fields:
            raw = value.get(name, False)
            if not isinstance(raw, bool):
                raise ValidationError(f"{name} must be true or false.")
            flags[name] = raw
        return cls(description, channel, claimed_identity, requested_action, **flags)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class Indicator:
    code: str
    label: str
    category: str
    weight: int
    evidence: str
    explanation: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class ScoreBreakdown:
    base_score: int
    synergy_bonus: int
    total_score: int
    risk_level: RiskLevel
    confidence: float
    reasons: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        result = asdict(self)
        result["risk_level"] = self.risk_level.value
        return result


@dataclass(frozen=True)
class Narrative:
    summary: str
    plain_language_reason: str
    questions_to_verify: tuple[str, ...] = ()
    provider: str = "template"

    def to_dict(self) -> dict[str, Any]:
        result = asdict(self)
        result["questions_to_verify"] = list(self.questions_to_verify)
        return result


@dataclass(frozen=True)
class TraceEvent:
    step: int
    component: str
    status: str
    duration_ms: float
    detail: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Assessment:
    case: CaseInput
    indicators: list[Indicator]
    score: ScoreBreakdown
    narrative: Narrative
    safety_steps: list[str]
    escalation_required: bool
    escalation_reason: str
    trace: list[TraceEvent]
    assessment_id: str = field(default_factory=lambda: f"ags_{uuid4().hex[:12]}")
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    policy_version: str = "2026.08.2"
    review: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "assessment_id": self.assessment_id,
            "created_at": self.created_at,
            "policy_version": self.policy_version,
            "case": self.case.to_dict(),
            "indicators": [item.to_dict() for item in self.indicators],
            "score": self.score.to_dict(),
            "narrative": self.narrative.to_dict(),
            "safety_steps": self.safety_steps,
            "escalation_required": self.escalation_required,
            "escalation_reason": self.escalation_reason,
            "trace": [event.to_dict() for event in self.trace],
            "review": self.review,
        }
