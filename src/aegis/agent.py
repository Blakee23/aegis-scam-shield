"""Explicit Aegis orchestration with observable tool boundaries."""

from time import perf_counter

from .domain import Assessment, CaseInput, TraceEvent
from .providers import NarrativeProvider, ProviderError, TemplateProvider
from .tools import build_safety_plan, extract_indicators, score_risk


class AegisAgent:
    """Coordinates deterministic safety tools and a bounded narrative model."""

    def __init__(self, provider: NarrativeProvider | None = None):
        self.provider = provider or TemplateProvider()
        self.fallback = TemplateProvider()

    def analyze(self, case: CaseInput) -> Assessment:
        trace: list[TraceEvent] = []

        def run(step: int, component: str, detail: str, fn):
            started = perf_counter()
            try:
                result = fn()
                trace.append(TraceEvent(step, component, "complete", round((perf_counter() - started) * 1000, 2), detail))
                return result
            except Exception:
                trace.append(TraceEvent(step, component, "error", round((perf_counter() - started) * 1000, 2), detail))
                raise

        indicators = run(1, "indicator_extractor", "Pattern and context signals extracted", lambda: extract_indicators(case))
        score = run(2, "risk_policy", "Versioned weights and combination rules applied", lambda: score_risk(indicators))
        safety_steps, escalation, escalation_reason = run(
            3, "safety_policy", "Non-negotiable safety plan produced before model generation",
            lambda: build_safety_plan(case, indicators, score),
        )

        started = perf_counter()
        try:
            narrative = self.provider.generate(case, indicators, score)
            trace.append(TraceEvent(4, self.provider.name, "complete", round((perf_counter() - started) * 1000, 2), "Bounded plain-language narrative generated"))
        except ProviderError:
            narrative = self.fallback.generate(case, indicators, score)
            trace.append(TraceEvent(4, self.provider.name, "fallback", round((perf_counter() - started) * 1000, 2), "Provider failed safely; deterministic narrative used"))

        trace.append(TraceEvent(
            5, "human_review_gate", "required" if escalation else "not_required", 0.0,
            escalation_reason,
        ))
        return Assessment(case, indicators, score, narrative, safety_steps, escalation, escalation_reason, trace)
