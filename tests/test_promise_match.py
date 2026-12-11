import unittest

from pakka.match.allocate import allocate
from pakka.match.ghost import Behaviour, risk
from pakka.match.rank import Job, Seeker, allowed
from pakka.promise import causes
from pakka.promise.records import Record


class Causes(unittest.TestCase):
    def test_one_answer_never_lowers_standing(self):
        for answer in range(1, 8):
            self.assertFalse(causes.route(answer, causes.Evidence(), "factory").lower_record)

    def test_backed_deduction_teaches_a_question(self):
        r = causes.route(2, causes.Evidence(ledger_short=True), "factory", "uniform")
        self.assertTrue(r.lower_record)
        bank = causes.QuestionBank()
        bank.learn("factory", r.new_question)
        bank.learn("factory", r.new_question)
        self.assertEqual(len(bank.for_trade("factory")), 1)
        self.assertIn("uniform", bank.for_trade("factory")[0])
        self.assertEqual(bank.for_trade("dhaba"), [])

    def test_festival_is_not_failure(self):
        r = causes.route(4, causes.Evidence(ledger_short=True), "factory")
        self.assertEqual(r.actions, ("plan_return",))
        self.assertFalse(r.lower_record)


class Records(unittest.TestCase):
    def test_few_outcomes_rank_lower(self):
        few, many = Record.new(), Record.new()
        for _ in range(2):
            few.outcome(True)
        for _ in range(20):
            many.outcome(True)
        self.assertLess(few.floor, many.floor)

    def test_old_outcomes_fade_to_prior(self):
        r = Record.new()
        for _ in range(10):
            r.outcome(True)
        high = r.mean
        r.week_passes(104)
        self.assertLess(r.mean, high)
        self.assertAlmostEqual(r.mean, 0.5, delta=0.02)

    def test_money_prior(self):
        self.assertGreater(Record.new(money_blocked=True).mean, Record.new().mean)


class Matching(unittest.TestCase):
    def test_everyone_gets_one_first(self):
        pairs = [(w, j, s) for w in "abc" for j, s in (("top", 9000), ("mid", 7000), ("low", 5000))]
        result = allocate(pairs, {"top": 1, "mid": 1, "low": 1}, shortlist=3)
        self.assertEqual(len({w for w, _ in result}), 3)
        self.assertEqual(len({j for _, j in result}), 3)

    def test_seats_capped(self):
        pairs = [(w, "j", 1.0) for w in "abcd"]
        self.assertEqual(len(allocate(pairs, {"j": 2})), 2)

    def test_hard_filters(self):
        young = Seeker("s", 10, False, 17)
        factory = Job("f", 2, False, True, "PAKKA", 1, False, True, 5000)
        self.assertFalse(allowed(young, factory))

    def test_new_employer_penalty_capped(self):
        slow = dict(missed_agent_calls=3, applicants_waiting=9, reposts_without_hire=3,
                    pay_over_district_median=2.0, urgent_but_no_block=True)
        self.assertEqual(risk(Behaviour(**slow)), 0.5)
        self.assertGreater(risk(Behaviour(**slow, finished_jobs=4)), 0.5)


if __name__ == "__main__":
    unittest.main()
