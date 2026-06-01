import unittest

from vibe_kit.action_miner import extract_actions


class ActionMinerTests(unittest.TestCase):
    def test_extracts_tasks_risks_and_decisions(self):
        text = """
        Decision: ship the waitlist first.
        Samuel will write docs by Friday.
        Risk: Stripe setup could delay launch.
        Waiting on Ana for the final copy.
        """

        report = extract_actions(text)

        self.assertEqual(len(report.decisions), 1)
        self.assertGreaterEqual(len(report.tasks), 2)
        self.assertEqual(report.tasks[0].owner, "Samuel")
        self.assertEqual(report.tasks[0].due.lower(), "friday")
        self.assertEqual(len(report.risks), 1)
        self.assertEqual(len(report.waiting), 1)


if __name__ == "__main__":
    unittest.main()
