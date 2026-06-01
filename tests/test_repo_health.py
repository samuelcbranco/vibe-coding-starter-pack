import tempfile
import unittest
from pathlib import Path

from vibe_kit.repo_health import analyze


class RepoHealthTests(unittest.TestCase):
    def test_scores_repo_with_core_files(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "README.md").write_text("Install\nUsage\nTest\n", encoding="utf-8")
            (root / "LICENSE").write_text("MIT", encoding="utf-8")
            (root / "pyproject.toml").write_text("[project]\nname='x'\n", encoding="utf-8")
            tests = root / "tests"
            tests.mkdir()
            (tests / "test_app.py").write_text("def test_ok(): pass\n", encoding="utf-8")

            report = analyze(root)

            self.assertGreaterEqual(report.score, 90)
            self.assertTrue(report.summary["has_readme"])
            self.assertTrue(report.summary["has_license"])


if __name__ == "__main__":
    unittest.main()
