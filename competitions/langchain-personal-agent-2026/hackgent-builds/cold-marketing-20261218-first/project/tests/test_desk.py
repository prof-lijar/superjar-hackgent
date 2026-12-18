import tempfile
import unittest
from pathlib import Path
from founder_marketing import Desk, Event, SOURCE
from founder_marketing.__main__ import replay


class Decisions(unittest.TestCase):
    def setUp(self):
        self.desk = Desk()
        self.event = Event("campus", 1)
        self.row = self.desk.notice("a", self.event, 1)
        directory = tempfile.TemporaryDirectory(dir=".")
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name)

    def approve(self):
        return self.desk.approve("a", self.row["id"], self.path)["action"]

    def test_export_once(self):
        self.assertEqual(self.approve(), "local_copy")
        self.assertEqual(next(self.path.iterdir()).read_text(), self.row["copy"])
        self.assertIn(SOURCE, self.row["copy"])
        self.assertEqual(self.approve(), "blocked")
        self.assertEqual(self.desk.notice("b", self.event, 2)["reason"], "duplicate")

    def test_reinstatement(self):
        self.desk.notice("a", Event("campus", 1, False), 2)
        self.desk.notice("a", self.event, 3)
        self.assertEqual(self.approve(), "blocked")
        self.assertFalse(list(self.path.iterdir()))

    def test_expiration(self):
        self.desk.day = 8
        self.assertEqual(self.approve(), "blocked")

    def test_switch(self):
        self.desk.profile = "teacher"
        self.assertEqual(self.approve(), "blocked")
        self.assertIn("분수", self.desk.notice("b", Event("lesson", 1), 1)["copy"])

    def test_redaction(self):
        self.assertNotIn("synthetic-private", str(replay().trace))

    def test_unknown(self):
        self.assertEqual(self.desk.notice("b", Event("unknown", 1), 1)["reason"], "unverified")

    def test_mismatched_tool(self):
        with self.assertRaises(ValueError):
            Desk(inspect=lambda read: {}).notice("a", self.event, 1)

    def test_replay(self):
        rows = replay().trace
        self.assertEqual([r["reason"] for r in rows if r["action"] == "quiet"],
                         ["duplicate", "private", "unverified", "audience_mismatch",
                          "private", "outside_window"])
