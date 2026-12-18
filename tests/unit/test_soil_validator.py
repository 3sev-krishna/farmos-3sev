import unittest

from app.soil_intelligence import create_soil_report
from app.soil_validator import validate_soil_report_v13


class TestSoilValidator(unittest.TestCase):

    def test_empty_report(self):
        report = create_soil_report("PC-GOA-001")
        result = validate_soil_report_v13(report)

        self.assertEqual(result["status"], "valid")
        self.assertEqual(result["recorded_parameters"], 0)
        self.assertFalse(result["ready_for_human_review"])

    def test_invalid_ph(self):
        report = create_soil_report("PC-GOA-001")

        report["measurements"]["ph"].update({
            "value": 15,
            "unit": None,
            "source": "synthetic_test",
        })

        result = validate_soil_report_v13(report)

        self.assertEqual(result["status"], "invalid")

    def test_invalid_ec_unit(self):
        report = create_soil_report("PC-GOA-001")

        report["measurements"]["ec"].update({
            "value": 1.2,
            "unit": "kg",
            "source": "synthetic_test",
        })

        result = validate_soil_report_v13(report)

        self.assertEqual(result["status"], "invalid")

    def test_review_readiness(self):
        report = create_soil_report(
            "PC-GOA-001",
            "Demo Laboratory",
            "2026-12-18",
            "DEMO-001",
        )

        report["measurements"]["ph"].update({
            "value": 6.2,
            "unit": None,
            "source": "synthetic_test",
        })

        result = validate_soil_report_v13(report)

        self.assertEqual(result["status"], "valid")
        self.assertTrue(result["ready_for_human_review"])
        self.assertFalse(result["laboratory_verified"])


if __name__ == "__main__":
    unittest.main()