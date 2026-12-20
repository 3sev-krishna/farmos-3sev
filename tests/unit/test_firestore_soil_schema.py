import unittest

from app.firestore_soil_schema import (
    create_soil_report_schema,
    create_approval_schema,
    create_audit_event_schema,
    validate_schema_relationships,
)


class TestFirestoreSoilSchema(unittest.TestCase):

    def setUp(self):

        self.report = create_soil_report_schema(
            "TEST-REPORT-001",
            "PC-GOA-001",
        )

        self.approval = create_approval_schema(
            "TEST-APPROVAL-001",
            "TEST-REPORT-001",
            "PC-GOA-001",
        )

        self.audit = create_audit_event_schema(
            "TEST-EVENT-001",
            "PC-GOA-001",
            "TEST-REPORT-001",
        )

    def test_twelve_parameters(self):

        self.assertEqual(
            len(self.report["measurements"]),
            12
        )

    def test_unknown_measurements(self):

        for measurement in self.report["measurements"].values():

            self.assertIsNone(
                measurement["value"]
            )

            self.assertFalse(
                measurement["verified"]
            )

    def test_unverified_report(self):

        self.assertFalse(
            self.report["verification"]["laboratory_verified"]
        )

        self.assertEqual(
            self.report["integration"]["status"],
            "not_integrated"
        )

    def test_approval_pending(self):

        self.assertEqual(
            self.approval["status"],
            "pending"
        )

        self.assertIsNone(
            self.approval["approver_uid"]
        )

    def test_valid_relationships(self):

        result = validate_schema_relationships(
            self.report,
            self.approval,
            self.audit,
        )

        self.assertEqual(
            result["status"],
            "valid"
        )

    def test_invalid_relationships(self):

        self.approval["property_id"] = "OTHER-PROPERTY"

        result = validate_schema_relationships(
            self.report,
            self.approval,
            self.audit,
        )

        self.assertEqual(
            result["status"],
            "invalid"
        )


if __name__ == "__main__":
    unittest.main()