import unittest

from app.firestore_soil_recovery import (
    preview_recovery,
    RECOVERY_EVENT_ID,
    DEMO_PROPERTY_ID,
    DEMO_REPORT_ID,
)


class TestFirestoreSoilRecovery(unittest.TestCase):

    def test_preview_does_not_write(self):

        result = preview_recovery()

        self.assertEqual(
            result["status"],
            "preview_only"
        )

        self.assertFalse(
            result["database_updated"]
        )

        self.assertTrue(
            result["demonstration"]
        )

    def test_isolated_property(self):

        self.assertEqual(
            DEMO_PROPERTY_ID,
            "TXN-DEMO-001"
        )

        self.assertNotEqual(
            DEMO_PROPERTY_ID,
            "PC-GOA-001"
        )

    def test_recovery_identifiers(self):

        self.assertEqual(
            DEMO_REPORT_ID,
            "TXN-REPORT-001"
        )

        self.assertEqual(
            RECOVERY_EVENT_ID,
            "TXN-RECOVERY-001"
        )


if __name__ == "__main__":
    unittest.main()