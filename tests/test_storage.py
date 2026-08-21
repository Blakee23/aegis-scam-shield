import tempfile
from pathlib import Path
import unittest

from aegis.agent import AegisAgent
from aegis.domain import CaseInput
from aegis.storage import AssessmentStore


class StorageTests(unittest.TestCase):
    def test_assessment_and_review_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            store = AssessmentStore(Path(directory) / "test.db")
            assessment = AegisAgent().analyze(CaseInput.from_mapping({"description": "An IRS caller threatened arrest and demanded gift cards immediately."}))
            store.save(assessment)
            self.assertEqual(store.get(assessment.assessment_id)["assessment_id"], assessment.assessment_id)
            reviewed = store.add_review(assessment.assessment_id, {"reviewer": "Community advocate", "decision": "confirmed_scam", "notes": "Verified independently"})
            self.assertEqual(reviewed["review"]["decision"], "confirmed_scam")

    def test_sensitive_values_are_redacted_before_persistence(self):
        with tempfile.TemporaryDirectory() as directory:
            store = AssessmentStore(Path(directory) / "test.db")
            assessment = AegisAgent().analyze(CaseInput.from_mapping({
                "description": "The caller asked for my SSN 123-45-6789 and card 4111 1111 1111 1111.",
                "shared_credentials_or_codes": True,
            }))
            saved = store.save(assessment)
            stored_payload = str(saved)
            self.assertNotIn("123-45-6789", stored_payload)
            self.assertNotIn("4111 1111 1111 1111", stored_payload)
            self.assertIn("[REDACTED SSN]", stored_payload)
            self.assertIn("[REDACTED CARD NUMBER]", stored_payload)


if __name__ == "__main__": unittest.main()
