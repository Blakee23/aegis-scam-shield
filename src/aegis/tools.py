"""Deterministic tools used by the Aegis orchestration loop."""

from dataclasses import dataclass
import re

from .domain import CaseInput, Indicator, RiskLevel, ScoreBreakdown


@dataclass(frozen=True)
class IndicatorRule:
    code: str
    label: str
    category: str
    weight: int
    patterns: tuple[str, ...]
    explanation: str


RULES: tuple[IndicatorRule, ...] = (
    IndicatorRule("payment_gift_card", "Gift card payment", "payment", 30,
        (r"\bgift\s*cards?\b", r"\b(?:apple|google play|steam|target) cards?\b"),
        "Legitimate organizations do not demand payment by gift card."),
    IndicatorRule("payment_crypto", "Cryptocurrency payment", "payment", 27,
        (r"\bbitcoin\s*atm\b", r"\b(?:bitcoin|crypto|cryptocurrency)\b"),
        "Unexpected demands for cryptocurrency are a high-risk payment pattern."),
    IndicatorRule("payment_transfer", "Hard-to-reverse transfer", "payment", 25,
        (r"\bwire transfer\b", r"\b(?:western union|moneygram|zelle|cash app|venmo)\b", r"\bsend cash\b"),
        "Scammers favor payment methods that are fast and difficult to reverse."),
    IndicatorRule("move_money", "Move money to protect it", "payment", 34,
        (r"\bmove (?:all |your )?money\b.{0,40}\bprotect\b", r"\bsafe account\b", r"\bsecure account\b.{0,40}\btransfer\b"),
        "A request to move money for protection is a hallmark of an imposter scam."),
    IndicatorRule("remote_access", "Remote device access", "access", 32,
        (r"\bremote access\b", r"\b(?:anydesk|teamviewer|screenconnect|ultraviewer)\b", r"\bshare (?:your )?screen\b", r"\binstall (?:this |the )?(?:app|software)\b"),
        "Remote-access requests can let a stranger control the device and accounts."),
    IndicatorRule("sensitive_information", "Sensitive information request", "identity", 26,
        (r"\b(?:password|passcode|pin number|verification code|one[- ]time code)\b", r"\b(?:social security|ssn|bank account|routing number|credit card number)\b"),
        "Unexpected requests for credentials or financial identity data are unsafe."),
    IndicatorRule("threat", "Threat or frightening consequence", "pressure", 24,
        (r"\b(?:arrest|warrant|jail|lawsuit|deport|police are coming)\b", r"\b(?:benefits|account|social security) (?:will be |is )?(?:suspended|closed|frozen)\b"),
        "Threats are used to stop people from slowing down and checking the story."),
    IndicatorRule("secrecy", "Demand for secrecy", "pressure", 18,
        (r"\b(?:do not|don't) tell\b", r"\bkeep (?:this|it) (?:a )?secret\b", r"\bstay on the (?:phone|line)\b"),
        "Isolation prevents a trusted person from challenging the scammer's story."),
    IndicatorRule("urgency", "Artificial urgency", "pressure", 13,
        (r"\b(?:urgent|immediately|right now|act now|today only)\b", r"\bwithin \d+ (?:minutes?|hours?)\b", r"\bbefore it(?:'s| is) too late\b"),
        "Urgency reduces the time available to verify a request independently."),
    IndicatorRule("family_imposter", "Family emergency impersonation", "impersonation", 18,
        (r"\b(?:grandson|granddaughter|grandchild|nephew|niece)\b", r"\b(?:your son|your daughter|family member)\b.{0,50}\b(?:emergency|jail|hospital|accident)\b"),
        "Emergency family stories are commonly used to trigger fast payment."),
    IndicatorRule("authority_imposter", "Authority or business impersonation", "impersonation", 12,
        (r"\b(?:irs|fbi|social security administration|medicare|police department)\b", r"\b(?:bank|amazon|microsoft|apple) (?:security|support|fraud|representative|agent)\b"),
        "A claimed identity must be verified through a separately sourced channel."),
    IndicatorRule("prize_refund", "Unexpected prize or refund", "lure", 18,
        (r"\b(?:you(?:'ve| have)? won|winner|lottery|sweepstakes|prize)\b", r"\bunexpected refund\b", r"\bclaim your (?:money|reward|prize)\b"),
        "Unexpected rewards are often used to justify fees or collect information."),
    IndicatorRule("romance_investment", "Relationship-based investment request", "lure", 26,
        (r"\b(?:online boyfriend|online girlfriend|romantic partner)\b", r"\b(?:dating app|new online friend)\b.{0,80}\b(?:invest|money|crypto)\b"),
        "A new relationship combined with money or investing is a high-risk pattern."),
    IndicatorRule("suspicious_link", "Unsolicited link", "delivery", 14,
        (r"https?://", r"\bwww\.", r"\b(?:bit\.ly|tinyurl\.com|t\.co)/"),
        "Links in unexpected messages may lead to credential theft or malware."),
)


def _combined_text(case: CaseInput) -> str:
    return "\n".join((case.description, case.claimed_identity, case.requested_action)).lower()


def _evidence(text: str, match: re.Match[str], radius: int = 42) -> str:
    start = max(0, match.start() - radius)
    end = min(len(text), match.end() + radius)
    excerpt = re.sub(r"\s+", " ", text[start:end]).strip()
    return ("…" if start else "") + excerpt + ("…" if end < len(text) else "")


def extract_indicators(case: CaseInput) -> list[Indicator]:
    """Extract evidence-backed risk indicators from intake text."""
    text = _combined_text(case)
    indicators: list[Indicator] = []
    for rule in RULES:
        found = next((match for pattern in rule.patterns if (match := re.search(pattern, text, re.I | re.S))), None)
        if found:
            indicators.append(Indicator(rule.code, rule.label, rule.category, rule.weight,
                _evidence(text, found), rule.explanation))
    detailed_exposure = (
        case.clicked_link_or_installed_software
        or case.shared_credentials_or_codes
        or case.sent_money
    )
    if case.caller_still_connected:
        indicators.append(Indicator(
            "contact_active", "Contact is still active", "active_event", 8,
            "The intake indicates the caller or sender may still be connected.",
            "Ending the interaction creates time to verify the story without pressure.",
        ))
    if case.clicked_link_or_installed_software:
        indicators.append(Indicator(
            "device_exposure", "Link opened or software installed", "exposure", 38,
            "The intake indicates that a link was opened or software may have been installed.",
            "The device or accounts may be exposed and should be checked promptly.",
        ))
    if case.shared_credentials_or_codes:
        indicators.append(Indicator(
            "credential_exposure", "Credentials or verification code shared", "exposure", 40,
            "The intake indicates that a password, code, or sensitive account detail may have been shared.",
            "Credentials can be used quickly, so affected accounts need prompt protection.",
        ))
    if case.sent_money:
        indicators.append(Indicator(
            "financial_exposure", "Money already sent", "exposure", 44,
            "The intake indicates that money may already have been sent.",
            "Immediate contact with the payment provider may improve the chance of recovery.",
        ))
    if case.money_or_information_shared and not detailed_exposure:
        indicators.append(Indicator(
            "exposure_occurred", "Money or information already shared", "exposure", 38,
            "The intake indicates that money or sensitive information may already have been shared.",
            "Possible loss or account exposure makes timely human response more important.",
        ))
    return indicators


def score_risk(indicators: list[Indicator]) -> ScoreBreakdown:
    """Apply a versioned, deterministic risk policy."""
    codes = {item.code for item in indicators}
    base = sum(item.weight for item in indicators)
    bonus = 0
    reasons: list[str] = []
    payment_codes = {"payment_gift_card", "payment_crypto", "payment_transfer", "move_money"}
    if "urgency" in codes and codes.intersection(payment_codes):
        bonus += 10; reasons.append("Urgency combined with an unusual payment request")
    if "threat" in codes and codes.intersection(payment_codes):
        bonus += 16; reasons.append("A threat combined with a hard-to-reverse payment request")
    if "prize_refund" in codes and codes.intersection(payment_codes):
        bonus += 22; reasons.append("A prize or refund conditioned on an unusual payment")
    if "authority_imposter" in codes and "threat" in codes:
        bonus += 10; reasons.append("Claimed authority combined with a threat")
    if "family_imposter" in codes and codes.intersection(payment_codes):
        bonus += 8; reasons.append("Family emergency combined with payment pressure")
    if "remote_access" in codes and "sensitive_information" in codes:
        bonus += 10; reasons.append("Device access combined with credential exposure")
    if "secrecy" in codes and len(codes) >= 3:
        bonus += 6; reasons.append("Isolation attempt combined with multiple warning signs")
    total = min(100, base + bonus)
    level = RiskLevel.CRITICAL if total >= 70 else RiskLevel.HIGH if total >= 42 else RiskLevel.GUARDED if total >= 14 else RiskLevel.LOW
    confidence = min(0.98, 0.62 + 0.055 * len(indicators)) if indicators else 0.64
    return ScoreBreakdown(base, bonus, total, level, round(confidence, 2), tuple(reasons))


def build_safety_plan(case: CaseInput, indicators: list[Indicator], score: ScoreBreakdown) -> tuple[list[str], bool, str]:
    """Build non-negotiable safety steps before any model writes a narrative."""
    codes = {item.code for item in indicators}
    if score.risk_level == RiskLevel.LOW:
        steps = [
            "If anything feels unusual, pause before replying or taking action.",
            "Verify the sender through a phone number, website, or person you already trust.",
            "Do not share passwords, verification codes, or financial information by message.",
        ]
    else:
        steps = [
            "Pause now. Do not pay, click a link, call the supplied number, or share more information.",
            "Verify the story independently using contact information from a statement, card, or official website.",
            "Tell a trusted person or community staff member what happened before taking another step.",
        ]
    if "contact_active" in codes:
        steps.insert(0, "End the call or conversation now. You do not need to explain, argue, or stay connected.")
    if "remote_access" in codes:
        steps.append("End any remote-control session and get help from a trusted technician using a separate device if possible.")
    if "device_exposure" in codes:
        steps.append("Disconnect the affected device from the internet, then ask a trusted technician to check it before using it for banking or passwords.")
    if "credential_exposure" in codes:
        steps.append("Using a different trusted device, change affected passwords and tell the account provider that a code or credential was shared.")
    if "financial_exposure" in codes:
        steps.append("Call the bank, card issuer, gift-card company, or transfer service now using a known-good number; report fraud and ask whether the payment can be reversed.")
    if "sensitive_information" in codes or codes.intersection({"exposure_occurred", "credential_exposure"}):
        steps.append("Contact the relevant bank or account provider through a known-good channel and secure affected accounts.")
    exposure_codes = {"exposure_occurred", "device_exposure", "credential_exposure", "financial_exposure"}
    if codes.intersection(exposure_codes):
        steps.append("Preserve messages, receipts, phone numbers, and transaction details for the human reviewer.")
    if score.risk_level in {RiskLevel.HIGH, RiskLevel.CRITICAL}:
        steps.append("In the United States, suspected fraud can be reported at ReportFraud.ftc.gov.")
    exposure = codes.intersection(exposure_codes)
    escalation = score.risk_level == RiskLevel.CRITICAL or bool(exposure)
    if "financial_exposure" in codes:
        reason = "Possible financial loss requires immediate provider contact and prompt human follow-up."
    elif "credential_exposure" in codes:
        reason = "Possible account exposure requires prompt account protection and human follow-up."
    elif "device_exposure" in codes:
        reason = "Possible device exposure requires a trusted technical check and human follow-up."
    elif "exposure_occurred" in codes:
        reason = "Possible financial or identity exposure requires prompt human follow-up."
    elif score.risk_level == RiskLevel.CRITICAL:
        reason = "The combined indicators crossed the critical-risk human-review threshold."
    else:
        reason = "Automated human review is not required, but independent verification is still recommended."
    return steps, escalation, reason
