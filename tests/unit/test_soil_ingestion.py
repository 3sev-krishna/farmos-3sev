import unittest

from app.soil_ingestion import (
    extract_metadata,
    extract_measurements,
)

from app.soil_intelligence import create_soil_report
from app.soil_validator import validate_soil_report_v13


class TestSoilIngestion(unittest.TestCase):

    def setUp(self):
        # Synthetic data for software testing only.
        self.text = """
Laboratory: Demo Soil Testing Laboratory
Report Date: 2026-12-18
Report ID: DEMO-001

Soil pH: 6.2
Electrical Conductivity: 0.42 dS/m
Organic Carbon: 0.80 %
Nitrogen: 250 kg/ha
Phosphorus: 15 kg/ha
Potassium: 180 kg/ha
Zinc: 0.7 mg/kg
"""

    def test_metadata(self):

        result = extract_metadata(self.text)

        self.assertEqual(
            result["report_reference"],
            "DEMO-001",
        )

        self.assertEqual(
            result["report_date"],
            "2026-12-18",
        )

    def test_parameter_extraction(self):

        measurements, warnings = extract_measurements(
            self.text
        )

        self.assertEqual(
            measurements["ph"]["value"],
            6.2,
        )

        self.assertEqual(
            measurements["ec"]["unit"],
            "dS/m",
        )

        self.assertEqual(
            measurements["nitrogen"]["unit"],
            "kg/ha",
        )

        self.assertFalse(
            measurements["ph"]["verified"]
        )

    def test_validator_integration(self):

        measurements, warnings = extract_measurements(
            self.text
        )

        report = create_soil_report(
            "PC-GOA-001",
            "Demo Soil Testing Laboratory",
            "2026-12-18",
            "DEMO-001",
        )

        for key, value in measurements.items():
            report["measurements"][key].update(value)

        result = validate_soil_report_v13(report)

        self.assertEqual(
            result["status"],
            "valid",
        )

        self.assertEqual(
            result["recorded_parameters"],
            7,
        )

        self.assertFalse(
            result["laboratory_verified"]
        )

    def test_duplicate_measurement(self):

        text = """
Soil pH: 6.2
Soil pH: 7.1
"""

        measurements, warnings = extract_measurements(
            text
        )

        self.assertNotIn("ph", measurements)

        self.assertTrue(
            any("Multiple readings" in w for w in warnings)
        )


if __name__ == "__main__":
    unittest.main()