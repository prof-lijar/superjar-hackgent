"""Build a source-only replay bundle with stable timestamps."""
from pathlib import Path
from zipfile import ZipFile, ZipInfo

files = ["PLAN.md", "AGENTS.md", "README.md", "requirements.txt", "package.py",
         "submission/demo.md", "evidence/demo.jsonl", "evidence/deep.jsonl"]
with ZipFile("JarSignal.zip", "w") as archive:
    for pattern in files + ["founder_marketing/*.py", "tests/test_*.py"]:
        for path in sorted(Path(".").glob(pattern)):
            archive.writestr(ZipInfo(path.as_posix()), path.read_bytes())
