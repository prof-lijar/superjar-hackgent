"""Replay contract: execute the Deep Agents tool path without credentials."""
import unittest

from hackgent_replay import FixtureModel, approval_token, replay, verify_receipt


class ReplayTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = {r["case"]: r for r in replay(FixtureModel())}

    def test_cited_missing_evidence(self):
        row = self.rows["new"]
        self.assertEqual(row["reads"], ["brief-v1", "attachment-inventory"])
        self.assertEqual(row["card"]["missing"], ["payment-receipt"])

    def test_duplicate_stays_quiet(self):
        self.assertFalse(self.rows["duplicate"]["visible"])

    def test_corrected_deadline_and_receipt_policy(self):
        row = self.rows["correction"]
        self.assertNotEqual(row["previous_deadline"], row["card"]["deadline"])
        self.assertTrue(row["card"]["redacted_receipt"])
        self.assertTrue(row["invalidated"])

    def test_stale_approval_blocks_and_binds_exact_payload(self):
        row = self.rows["stale-approval"]
        self.assertFalse(row["approved"])
        self.assertEqual(row["outbox_count"], 0)
        self.assertNotEqual(approval_token(1, {"reply": "A"}), approval_token(1, {"reply": "B"}))

    def test_verified_receipt_closes_only_current_revision(self):
        row = self.rows["receipt-and-old-reminder"]
        self.assertFalse(row["closed_without_receipt"])
        self.assertTrue(row["closed"])
        self.assertFalse(row["visible"])
        self.assertFalse(verify_receipt("demo-call", "receipt-01", 1, 2))

    def test_language_does_not_change_facts(self):
        en = self.rows["language"]["card"]
        ko = self.rows["new"]["card"]
        for key in ("deadline", "missing", "sources"):
            self.assertEqual(en[key], ko[key])
        self.assertEqual(en["language"], "en")
        self.assertNotEqual(en["reply"], ko["reply"])


if __name__ == "__main__":
    unittest.main()
