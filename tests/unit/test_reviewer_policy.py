import unittest

from app.reviewer_policy import authorize_action


class TestReviewerPolicy(unittest.TestCase):

    def test_missing_identity_rejected(self):

        result = authorize_action(
            {},
            "soil:approve",
            "PC-GOA-001",
        )

        self.assertFalse(result["allowed"])

    def test_reviewer_cannot_approve(self):

        identity = {
            "uid": "test-user",
            "role": "soil_reviewer",
            "property_ids": ["PC-GOA-001"],
        }

        result = authorize_action(
            identity,
            "soil:approve",
            "PC-GOA-001",
        )

        self.assertFalse(result["allowed"])

    def test_wrong_property_rejected(self):

        identity = {
            "uid": "test-user",
            "role": "soil_approver",
            "property_ids": ["OTHER-PROPERTY"],
        }

        result = authorize_action(
            identity,
            "soil:approve",
            "PC-GOA-001",
        )

        self.assertFalse(result["allowed"])


if __name__ == "__main__":
    unittest.main()