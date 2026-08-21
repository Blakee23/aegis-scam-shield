"""Narrative providers for offline, hosted OpenAI, and local vLLM use."""

from abc import ABC, abstractmethod
import json
import urllib.error
import urllib.request

from .config import Settings
from .domain import CaseInput, Indicator, Narrative, RiskLevel, ScoreBreakdown


class ProviderError(RuntimeError):
    """Raised when a narrative provider cannot return a valid result."""


class NarrativeProvider(ABC):
    name = "provider"

    @abstractmethod
    def generate(self, case: CaseInput, indicators: list[Indicator], score: ScoreBreakdown) -> Narrative:
        raise NotImplementedError


def _provider_prompt(case: CaseInput, indicators: list[Indicator], score: ScoreBreakdown) -> str:
    evidence = [{"label": item.label, "evidence": item.evidence, "explanation": item.explanation} for item in indicators]
    return json.dumps({
        "case": case.to_dict(),
        "policy_result": score.to_dict(),
        "detected_indicators": evidence,
        "task": (
            "Explain this policy result in calm, plain language for an older adult or community staff member. "
            "Do not diagnose with certainty, invent facts, contact anyone, advise payment, or suggest using contact "
            "details from the suspicious message. Ask up to three short questions that support independent verification."
        ),
    }, ensure_ascii=False)


def _narrative_schema() -> dict:
    return {
        "type": "object",
        "properties": {
            "summary": {"type": "string"},
            "plain_language_reason": {"type": "string"},
            "questions_to_verify": {"type": "array", "items": {"type": "string"}, "maxItems": 3},
        },
        "required": ["summary", "plain_language_reason", "questions_to_verify"],
        "additionalProperties": False,
    }


def _parse_narrative(value: dict, provider: str) -> Narrative:
    try:
        summary = str(value["summary"]).strip()
        reason = str(value["plain_language_reason"]).strip()
        questions = tuple(str(item).strip() for item in value.get("questions_to_verify", [])[:3] if str(item).strip())
    except (KeyError, TypeError) as exc:
        raise ProviderError("The model returned an incomplete narrative.") from exc
    if not summary or not reason:
        raise ProviderError("The model returned an empty narrative.")
    return Narrative(summary[:700], reason[:1_200], questions, provider)


class TemplateProvider(NarrativeProvider):
    """Deterministic provider that keeps the app fully functional offline."""

    name = "template"

    def generate(self, case: CaseInput, indicators: list[Indicator], score: ScoreBreakdown) -> Narrative:
        labels = [item.label.lower() for item in indicators[:4]]
        if score.risk_level == RiskLevel.LOW:
            summary = "No strong scam pattern was detected, but the sender should still be verified if the contact was unexpected."
            reason = "The description does not contain the high-risk combinations Aegis checks for. Absence of a match is not proof that a message is safe."
        else:
            joined = ", ".join(labels) if labels else "multiple warning signs"
            summary = f"This contact is {score.risk_level.value} risk. Pause before acting and verify the story independently."
            reason = f"Aegis detected {joined}. These signals are more concerning when they appear together."
        questions = (
            "Can you contact the person or organization using a number you already trust?",
            "Did the contact pressure you to act before speaking with someone else?",
            "Were you asked to pay or share information in an unusual way?",
        )
        return Narrative(summary, reason, questions, self.name)


class OpenAIResponsesProvider(NarrativeProvider):
    """OpenAI Responses API adapter using strict structured output."""

    name = "openai-responses"

    def __init__(self, api_key: str, model: str, base_url: str, timeout: float = 35.0):
        if not api_key:
            raise ProviderError("OPENAI_API_KEY is required when AEGIS_PROVIDER=openai.")
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def generate(self, case: CaseInput, indicators: list[Indicator], score: ScoreBreakdown) -> Narrative:
        payload = {
            "model": self.model,
            "input": [
                {"role": "system", "content": "You write calm, accessible scam-safety explanations. The supplied policy score is authoritative."},
                {"role": "user", "content": _provider_prompt(case, indicators, score)},
            ],
            "text": {"format": {"type": "json_schema", "name": "aegis_narrative", "strict": True, "schema": _narrative_schema()}},
        }
        response = _post_json(
            f"{self.base_url}/responses", payload,
            {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}, self.timeout,
        )
        text = _responses_output_text(response)
        try:
            return _parse_narrative(json.loads(text), f"{self.name}:{self.model}")
        except json.JSONDecodeError as exc:
            raise ProviderError("The Responses API did not return valid JSON output.") from exc


class VLLMProvider(NarrativeProvider):
    """OpenAI-compatible local vLLM adapter."""

    name = "vllm-local"

    def __init__(self, api_key: str, model: str, base_url: str, timeout: float = 60.0):
        self.api_key = api_key or "local"
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def generate(self, case: CaseInput, indicators: list[Indicator], score: ScoreBreakdown) -> Narrative:
        schema = json.dumps(_narrative_schema())
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": f"Return only JSON matching this schema: {schema}"},
                {"role": "user", "content": _provider_prompt(case, indicators, score)},
            ],
            "temperature": 0.1,
            "response_format": {"type": "json_object"},
        }
        response = _post_json(
            f"{self.base_url}/chat/completions", payload,
            {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}, self.timeout,
        )
        try:
            text = response["choices"][0]["message"]["content"]
            return _parse_narrative(json.loads(text), f"{self.name}:{self.model}")
        except (KeyError, IndexError, TypeError, json.JSONDecodeError) as exc:
            raise ProviderError("The local model did not return the expected JSON narrative.") from exc


def _post_json(url: str, payload: dict, headers: dict[str, str], timeout: float) -> dict:
    request = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:500]
        raise ProviderError(f"Model endpoint returned HTTP {exc.code}: {detail}") from exc
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise ProviderError(f"Model endpoint request failed: {exc}") from exc


def _responses_output_text(response: dict) -> str:
    for item in response.get("output", []):
        if item.get("type") != "message":
            continue
        for content in item.get("content", []):
            if content.get("type") == "output_text":
                return str(content.get("text", ""))
    raise ProviderError("The Responses API response contained no output text.")


def build_provider(settings: Settings) -> NarrativeProvider:
    if settings.provider == "template":
        return TemplateProvider()
    if settings.provider == "openai":
        return OpenAIResponsesProvider(settings.openai_api_key, settings.openai_model, settings.openai_base_url)
    if settings.provider == "vllm":
        return VLLMProvider(settings.vllm_api_key, settings.vllm_model, settings.vllm_base_url)
    raise ProviderError(f"Unknown AEGIS_PROVIDER: {settings.provider}")
