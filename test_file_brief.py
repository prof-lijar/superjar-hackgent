import tempfile
import unittest
from pathlib import Path

from file_brief import FileBriefModel, SourceFolder, replay


class FileBriefTest(unittest.TestCase):
    def test_fresh_files_drive_the_real_graph(self):
        rows = list(replay(SourceFolder("examples/fresh-brief"), FileBriefModel()))
        self.assertEqual([r["decision"] for r in rows],
                         ["new", "duplicate", "corrected", "stale-or-inactive",
                          "unverified-receipt", "still-open"])
        self.assertEqual(rows[0]["card"]["missing"], ["consent-plan"])
        self.assertEqual(rows[2]["card"]["missing"], ["anonymization-note"])
        self.assertIn("brief-v2.txt:2", rows[2]["reads"])
        self.assertFalse(rows[3]["approved"])

    def test_symlink_cannot_escape_the_source_folder(self):
        with tempfile.TemporaryDirectory() as d:
            source = Path(d) / "input"
            source.mkdir()
            outside = Path(d) / "outside.txt"
            outside.write_text("not a source")
            (source / "brief-v1.txt").symlink_to(outside)
            with self.assertRaisesRegex(ValueError, "selected folder"):
                SourceFolder(source).documents(1)
