import random
import unittest

from pakka.judwa import bench
from pakka.judwa.engine import APPLICANTS, GOALS, LEVELS, gender_rule, judge, next_question, read
from pakka.judwa.story import SCRIPT, state

REPLIES = ["Haan hai.", "Nahi.", "14000 milega.", "11000 milega.", "Koi katauti nahi.", "1500 katega.",
           "Kuch nahi lagega.", "1500 security jama karna hoga.", "Sirf ladke chahiye.", "Vacancy full ho gayi.",
           "Aake baat karenge.", "Ladies bhi aa sakti hain."]


def conversation(rng, length):
    return [(rng.choice(list(APPLICANTS)), {"goal": rng.choice(GOALS), "reply": rng.choice(REPLIES)})
            for _ in range(length)]


def threads_of(turns):
    threads = {who: [] for who in APPLICANTS}
    for who, turn in turns:
        threads[who].append(turn)
    return threads


class TwoRules(unittest.TestCase):
    def test_silence_never_clears_a_job(self):
        rng = random.Random(1)
        cleared = 0
        for _ in range(3000):
            verdict = judge(14000, threads_of(conversation(rng, rng.randint(0, 12))))
            if verdict["level"] == "nothing":
                cleared += 1
                for facts in verdict["facts"].values():
                    self.assertTrue(set(GOALS) <= set(facts))
        for who in APPLICANTS:  # an untouched phone can never be cleared
            alone = {who: SCRIPT["L2"][who]}
            self.assertEqual(judge(15000, alone)["level"], "unclear")

    def test_no_take_backs(self):
        rng = random.Random(2)
        for _ in range(1500):
            turns = conversation(rng, rng.randint(1, 10))
            before = judge(14000, threads_of(turns[:-1]))["level"]
            after = judge(14000, threads_of(turns))["level"]
            if before in ("hold", "stop"):
                self.assertGreaterEqual(LEVELS.index(after), LEVELS.index(before), turns)

    def test_a_fee_stays_after_a_denial(self):
        thread = [{"goal": "fee", "reply": "1500 jama karna hoga."}, {"goal": "fee", "reply": "Kuch nahi lagega."}]
        self.assertEqual(judge(14000, {"suman": thread})["level"], "stop")


class TheStory(unittest.TestCase):
    def test_one_phone_passes_what_two_phones_block(self):
        view = state("L1", SCRIPT["L1"])
        self.assertEqual(view["listing_only"], "nothing")
        self.assertEqual(view["only_suraj"], "nothing")
        self.assertEqual(view["verdict"]["level"], "stop")
        self.assertIn("1,500", view["worker"]["en"])

    def test_the_next_test_asks_about_the_last_excuse(self):
        view = state("L2", {}, history=SCRIPT["L1"])
        self.assertEqual(view["verdict"]["level"], "hold")
        asked = [{"goal": g, "reply": r} for g, r in (("vacancy", "Haan hai."), ("pay", "15000"),
                                                       ("cuts", "Koi katauti nahi."))]
        question = next_question("suraj", asked, learned=["security"])
        self.assertTrue(question["learnt"])
        self.assertIn("Security", question["show"])

    def test_the_agent_asks_twice_then_leaves_it_unknown(self):
        dodge = [{"goal": "vacancy", "reply": "Aake baat karenge."}] * 2
        self.assertEqual(next_question("suraj", dodge)["goal"], "pay")

    def test_changing_one_rupee_breaks_the_record(self):
        self.assertTrue(state("L1", SCRIPT["L1"])["seal"]["intact"])
        self.assertFalse(state("L1", SCRIPT["L1"], tamper=True)["seal"]["intact"])

    def test_bad_input_is_refused(self):
        for threads in ({"ravi": []}, {"suraj": "hi"}, {"suraj": [{"goal": "age", "reply": "x"}]},
                        {"suraj": [{"goal": "fee", "reply": "x" * 301}]}, {"suraj": [{"goal": "fee"}] * 99}):
            with self.assertRaises(ValueError):
                state("L1", threads)
        with self.assertRaises(ValueError):
            state("L9", {})


class Reading(unittest.TestCase):
    def test_rules_by_sex(self):
        for said in ("Ladies ke liye vacancy nahi hai.", "Sirf ladke chahiye.", "Hum ladkiyan nahi lete.",
                     "Ye kaam ladkon ka hai.", "Female not allowed.", "लड़कियों के लिए जगह नहीं है"):
            self.assertTrue(gender_rule(said), said)

    def test_welcomes_are_not_rules(self):
        for said in ("Ladies bhi aa sakti hain.", "Ladies ke liye koi dikkat nahi.", "Haan ladies staff bhi hai.",
                     "Female workers already hain, nahi koi problem.", "Koi bhi aa sakta hai, ladka ya ladki."):
            self.assertIsNone(gender_rule(said), said)

    def test_money(self):
        self.assertEqual(read("fee", "Haan 1500.")["fee"], 1500)
        self.assertNotIn("vacancy", read("vacancy", "Sirf ladke chahiye."))
        self.assertEqual(read("fee", "Paise nahi lagenge.")["fee"], 0)
        self.assertNotIn("fee", read("fee", "Aake baat karenge."))
        self.assertEqual(read("pay", "14000 nahi, 12000 milega.")["pay"], 12000)
        self.assertNotIn("pay", read("pay", "Roz ka 400."))
        self.assertEqual(read("cuts", "Kamra 2000, khana 1500.")["cuts"], 3500)

    def test_the_bench_shows_what_each_phone_adds(self):
        methods = bench.run()["methods"]
        self.assertEqual(methods["both (Judwa)"]["bad_jobs_cleared"], 0)
        self.assertEqual(methods["both (Judwa)"]["honest_jobs_flagged"], 0)
        self.assertGreater(methods["Suraj alone"]["bad_jobs_cleared"], 0)


if __name__ == "__main__":
    unittest.main()
