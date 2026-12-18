"""Exercise the actual CLI in separate processes to verify restart behavior."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class RestartTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.db = Path(self.temp.name) / "state.sqlite3"

    def run_events(self, *events, extra=(), ok=True):
        p = subprocess.run(
            [sys.executable, "hackgent_replay.py", "--events", "-", "--state-db",
             str(self.db), *extra],
            input="".join(json.dumps(dict(case_id="demo-call", **e)) + "\n" for e in events),
            capture_output=True, text=True, timeout=30, check=False,
        )
        if ok:
            self.assertEqual(p.returncode, 0, p.stderr)
            return [json.loads(line) for line in p.stdout.splitlines()]
        self.assertNotEqual(p.returncode, 0)
        return p.stderr

    def test_duplicate_and_stale_approval_after_restart(self):
        first = self.run_events({"kind": "notice", "revision": 1})[0]
        rows = self.run_events({"kind": "notice", "revision": 1},
                               {"kind": "notice", "revision": 2})
        self.assertEqual([r["decision"] for r in rows], ["duplicate", "corrected"])
        stale = self.run_events({"kind": "approval", "token": first["approval_token"]})[0]
        self.assertFalse(stale["approved"])
        self.assertEqual(stale["decision"], "stale-or-inactive")

    def test_verified_receipt_and_silent_reminder_after_restart(self):
        self.run_events({"kind": "notice", "revision": 2})
        receipt = self.run_events({"kind": "receipt", "revision": 2, "receipt_id": "receipt-01"})[0]
        self.assertTrue(receipt["closed"])
        self.assertFalse(self.run_events({"kind": "reminder"})[0]["visible"])

    def test_wrong_profile_does_not_overwrite_existing_state(self):
        self.run_events({"kind": "notice", "revision": 1})
        self.assertIn("different language or model", self.run_events(
            {"kind": "notice", "revision": 2}, extra=("--language", "en"), ok=False))
        self.assertEqual(self.run_events({"kind": "notice", "revision": 1})[0]["decision"],
                         "duplicate")
