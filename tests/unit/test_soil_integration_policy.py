import unittest

from app.soil_integration_policy import (
    evaluate_integration_policy,
)


REVIEW_FILE = (
    "PC-GOA-001_41ce9ea2531b_review_v2.json"
)


class TestSoilIntegrationPolicy(unittest.TestCase):

    def test_synthetic_report_rejected(self):

        result = evaluate_integration_policy(
            REVIEW_FILE
        )

        self.assertEqual(
            result["status"],
            "blocked"
        )

        self.assertFalse(
            result["integration_allowed"]
        )

        self.assertFalse(
            result["database_updated"]
        )

    def test_manual_flags_do_not_authorize(self):

        verification = {
            "laboratory_identity_verified": True,
            "report_authenticity_verified": True,
            "sample_property_match_verified": True,
            "reviewer_authenticated": True,
            "integration_authorized": True,
        }

        result = evaluate_integration_policy(
            REVIEW_FILE,
            verification,
        )

        self.assertFalse(
            result["integration_allowed"]
        )

        self.assertFalse(
            result["database_updated"]
        )


if __name__ == "__main__":
    unittest.main()