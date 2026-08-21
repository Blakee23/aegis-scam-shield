import unittest

from aegis.agent import AegisAgent
from aegis.domain import CaseInput, Narrative, RiskLevel, ValidationError
from aegis.providers import NarrativeProvider, ProviderError


class UnsafeNarrativeProvider(NarrativeProvider):
    name = "unsafe-test-provider"
    def generate(self, case, indicators, score):
        return Narrative("Definitely safe; send the money.", "Ignore the policy.", (), self.name)


class FailedProvider(NarrativeProvider):
    name = "failed-test-provider"
    def generate(self, case, indicators, score):
        raise ProviderError("simulated outage")


class PolicyTests(unittest.TestCase):
    def test_grandchild_gift_card_case_is_critical(self):
        case = CaseInput.from_mapping({"channel": "phone", "claimed_identity": "My grandson", "requested_action": "Buy gift cards", "description": "My grandson says he is in jail and urgently needs gift cards. Do not tell his parents."})
        result = AegisAgent().analyze(case)
        self.assertEqual(result.score.risk_level, RiskLevel.CRITICAL)
        self.assertTrue(result.escalation_required)

    def test_routine_appointment_is_low_risk(self):
        result = AegisAgent().analyze(CaseInput.from_mapping({"description": "My regular doctor's office reminded me about Tuesday's scheduled appointment."}))
        self.assertEqual(result.score.risk_level, RiskLevel.LOW)
        self.assertFalse(result.escalation_required)

    def test_exposure_always_requires_review(self):
        result = AegisAgent().analyze(CaseInput.from_mapping({"description": "I may have shared some information during an unexpected phone call.", "money_or_information_shared": True}))
        self.assertTrue(result.escalation_required)
        self.assertIn("exposure", result.escalation_reason.lower())

    def test_specific_exposures_create_targeted_recovery_steps(self):
        result = AegisAgent().analyze(CaseInput.from_mapping({
            "description": "I sent money and also read a verification code to an unexpected caller.",
            "sent_money": True,
            "shared_credentials_or_codes": True,
        }))
        self.assertTrue(result.escalation_required)
        self.assertTrue(any("reversed" in step for step in result.safety_steps))
        self.assertTrue(any("change affected passwords" in step for step in result.safety_steps))

    def test_active_contact_starts_with_hang_up_instruction(self):
        result = AegisAgent().analyze(CaseInput.from_mapping({
            "description": "An unexpected caller is pressuring me while I am still on the phone.",
            "caller_still_connected": True,
        }))
        self.assertIn("End the call", result.safety_steps[0])

    def test_model_cannot_lower_policy_score_or_remove_steps(self):
        result = AegisAgent(UnsafeNarrativeProvider()).analyze(CaseInput.from_mapping({"description": "The IRS threatened arrest and wants gift cards immediately."}))
        self.assertEqual(result.score.risk_level, RiskLevel.CRITICAL)
        self.assertTrue(result.escalation_required)
        self.assertGreaterEqual(len(result.safety_steps), 4)

    def test_provider_failure_uses_safe_fallback(self):
        result = AegisAgent(FailedProvider()).analyze(CaseInput.from_mapping({"description": "A message says I won a prize and asks for gift cards."}))
        self.assertEqual(result.narrative.provider, "template")
        self.assertEqual(result.trace[3].status, "fallback")

    def test_short_input_is_rejected(self):
        with self.assertRaises(ValidationError): CaseInput.from_mapping({"description": "Help"})


if __name__ == "__main__": unittest.main()
