import unittest

from app.soil_integration import assess_integration
from app.property_store import get_property


REVIEW_FILE = (
    "PC-GOA-001_41ce9ea2531b_review_v2.json"
)


class TestSoilIntegration(unittest.TestCase):

    def test_synthetic_report_blocked(self):

        result = assess_integration(REVIEW_FILE)

        self.assertEqual(
            result["status"],
            "blocked",
        )

        self.assertFalse(
            result["integration_allowed"]
        )

        self.assertFalse(
            result["database_updated"]
        )

        self.assertTrue(
            any(
                "Synthetic" in reason
                for reason in result["reasons"]
            )
        )

    def test_property_unchanged(self):

        result = get_property("PC-GOA-001")

        self.assertEqual(
            result["status"],
            "success",
        )

        property_data = result["property"]

        self.assertIsNone(
            property_data["soil_laboratory"]["ph"]["value"]
        )


if __name__ == "__main__":
    unittest.main()