"""Order and safety tests that vary inputs rather than matching a fixed output."""
import unittest

from hackgent_replay import approval_token, verify_receipt
from replay_events import ReplayEngine


class EventTests(unittest.TestCase):
    def setUp(self):
        self.reads = []

        def draft(rev, lang):
            self.reads.append(rev)
            return {"deadline": str(rev), "missing": [], "language": lang}, ["source"]

        self.engine = ReplayEngine(draft, approval_token, verify_receipt)

    def apply(self, kind, case_id="demo-call", **fields):
        return self.engine.apply({"kind": kind, "case_id": case_id, **fields})

    def test_older_notice_and_duplicate_do_not_trigger_reads(self):
        self.apply("notice", revision=2)
        self.assertEqual(self.apply("notice", revision=1)["decision"], "older-revision")
        self.assertFalse(self.apply("notice", revision=2)["visible"])
        self.assertEqual(self.reads, [2])

    def test_approval_is_revision_bound_and_idempotent(self):
        one = self.apply("notice", revision=1)
        two = self.apply("notice", revision=2)
        self.assertFalse(self.apply("approval", token=one["approval_token"])["approved"])
        self.assertTrue(self.apply("approval", token=two["approval_token"])["approved"])
        self.assertFalse(self.apply("approval", token=two["approval_token"])["approved"])

    def test_receipt_does_not_close_wrong_project_or_revision(self):
        self.apply("notice", revision=2)
        self.apply("notice", case_id="another", revision=2)
        self.assertFalse(self.apply("receipt", case_id="another", revision=2,
                                    receipt_id="receipt-01")["closed"])
        self.assertFalse(self.apply("receipt", revision=1, receipt_id="receipt-01")["closed"])
        self.assertTrue(self.apply("receipt", revision=2, receipt_id="receipt-01")["closed"])
        self.assertFalse(self.apply("reminder")["visible"])
        self.assertTrue(self.apply("reminder", case_id="another")["visible"])

    def test_missing_evidence_blocks_current_approval(self):
        self.engine.prepare = lambda rev, lang: ({"deadline": str(rev), "missing": ["receipt"]}, [])
        row = self.apply("notice", revision=1)
        result = self.apply("approval", token=row["approval_token"])
        self.assertEqual(result["decision"], "missing-evidence")
        self.assertEqual(result["outbox_count"], 0)

    def test_approval_cannot_cross_case_boundaries(self):
        one = self.apply("notice", revision=1)
        two = self.apply("notice", case_id="another", revision=1)
        self.assertNotEqual(one["approval_token"], two["approval_token"])
        self.assertFalse(self.apply("approval", case_id="another",
                                    token=one["approval_token"])["approved"])
