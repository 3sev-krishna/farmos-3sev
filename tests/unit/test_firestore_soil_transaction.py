import unittest

from app.firestore_soil_transaction import (
    preview_transaction,
    COLLECTIONS,
)


class TestFirestoreSoilTransaction(unittest.TestCase):

    def test_preview_does_not_write(self):

        result = preview_transaction()

        self.assertEqual(
            result["status"],
            "preview_only",
        )

        self.assertFalse(
            result["database_updated"],
        )

        self.assertTrue(
            result["demonstration"],
        )

    def test_isolated_collections(self):

        protected_collections = {
            "properties",
            "soil_reports",
            "soil_approvals",
            "soil_audit_events",
        }

        for collection in COLLECTIONS.values():

            self.assertNotIn(
                collection,
                protected_collections,
            )

            self.assertTrue(
                collection.startswith("farmos_txn_demo_")
            )


if __name__ == "__main__":
    unittest.main()