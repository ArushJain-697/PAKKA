import unittest

from pakka.demo import scenario as s


class Spine(unittest.TestCase):
    def test_identity_and_money_disagree(self):
        l1, l3 = s.split_screen()
        self.assertTrue(l1["identity_pass"] and l1["pakka"] == "Blocked")
        self.assertTrue(not l3["identity_pass"] and l3["pakka"] != "Blocked")

    def test_judge_call(self):
        r = s.supervisor_call(12000, 1000, 0, False, True)
        self.assertEqual(r["tier"], "Blocked")
        self.assertEqual(len(r["contradictions"]), 2)
        self.assertEqual(r["after_edit"], "Checked")
        self.assertEqual(r["card"]["keep"], 5615)

    def test_unconfirmed_readback_stays_unchecked(self):
        r = s.supervisor_call(14000, 0, 10, False, False)
        self.assertEqual(r["tier"], "Unchecked")

    def test_home_card(self):
        self.assertEqual(s.home_card()["keep"], 7160)

    def test_story(self):
        story = s.Story()
        for step in ("block", "day1", "payday", "cause", "next_call"):
            story.run(step)
        state = story.state()
        self.assertEqual([(f["from"], f["to"], f["amount"]) for f in state["flows"]],
                         [("Demo Electricals", "Ravi", 350)])
        self.assertEqual(state["tiers"]["Demo Electricals"], "Locked")
        self.assertEqual(state["tiers"]["Ludhiana factory"], "On hold")
        self.assertIn("uniform", state["questions"][0])
        self.assertEqual(story.run("revoke")["tiers"]["Demo Electricals"], "Blocked")
        self.assertTrue(state["ledger"]["intact"])

    def test_steps_need_order(self):
        with self.assertRaises(ValueError):
            s.Story().run("day1")


if __name__ == "__main__":
    unittest.main()
