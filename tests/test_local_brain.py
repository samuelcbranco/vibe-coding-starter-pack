import tempfile
import unittest
from pathlib import Path

from vibe_kit.local_brain import search


class LocalBrainTests(unittest.TestCase):
    def test_search_returns_ranked_results(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "launch.md").write_text("pricing launch waitlist payment", encoding="utf-8")
            (root / "notes.txt").write_text("gardening notes", encoding="utf-8")

            results = search(root, "pricing launch")

            self.assertEqual(results[0].path, "launch.md")
            self.assertGreater(results[0].score, 0)


if __name__ == "__main__":
    unittest.main()
