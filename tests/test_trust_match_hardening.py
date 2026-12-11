"""Attacks found by the ledger and threat red teams on matching, trust and records."""
import collections
import itertools
import math
import random
import unittest

from pakka.match.allocate import MAX_SHORTLIST, allocate
from pakka.match.ghost import Behaviour, risk
from pakka.placement.machine import Platform
from pakka.promise import causes
from pakka.promise.records import Record
from pakka.trust.codeword import WORD_COUNT, CodeWords
from pakka.trust.vouch import MAX_WEIGHT, AnchorRegistry, Clip, Voucher
from pakka.lock.mock_partner import MockPartner
from pakka.compare.compare import Result

CLEAN = Result((), (), False, False)


def feasible(pairs, seats, shortlist):
    unique = sorted({(w, j) for w, j, _ in pairs})
    for size in range(len(unique) + 1):
        for subset in itertools.combinations(unique, size):
            by_worker = collections.Counter(w for w, _ in subset)
            by_job = collections.Counter(j for _, j in subset)
            if all(c <= shortlist for c in by_worker.values()) and all(c <= seats.get(j, 0) for j, c in by_job.items()):
                yield subset


class Allocation(unittest.TestCase):
    def test_matches_a_brute_force_optimum_on_small_markets(self):
        rng = random.Random(11)
        for _ in range(250):
            workers = [f"w{i}" for i in range(rng.randint(1, 4))]
            jobs = [f"j{i}" for i in range(rng.randint(1, 3))]
            pairs = [(w, j, rng.choice([-5, 0, 1, 3, 7.5])) for w in workers for j in jobs if rng.random() < 0.7]
            if pairs and rng.random() < 0.3:
                pairs.append(pairs[0])  # a repeated pair
            seats = {j: rng.randint(0, 2) for j in jobs}
            shortlist = rng.choice([1, 2, 3])
            out = allocate(pairs, seats, shortlist)
            self.assertEqual(len(out), len(set(out)))
            self.assertTrue(all(c <= seats.get(j, 0) for j, c in collections.Counter(j for _, j in out).items()))
            self.assertTrue(all(c <= shortlist for c in collections.Counter(w for w, _ in out).values()))
            options = list(feasible(pairs, seats, shortlist))
            if not options:
                continue
            ordered = sorted({w for w, _, _ in pairs})
            def counts(subset):
                got = collections.Counter(w for w, _ in subset)
                return tuple(sorted(got.get(w, 0) for w in ordered))
            self.assertEqual(len(out), max(len(o) for o in options))     # as many options as the seats allow
            self.assertEqual(counts(out), max(counts(o) for o in options))  # and the most even split of them

    def test_a_tie_is_not_always_won_by_the_first_name(self):
        pairs = [(w, "j", 1.0) for w in "abcde"]
        winners = {allocate(pairs, {"j": 1}, 1, seed=str(s))[0][0] for s in range(60)}
        self.assertGreater(len(winners), 2)
        self.assertEqual(allocate(pairs, {"j": 1}, 1), allocate(pairs[::-1], {"j": 1}, 1))  # not order-dependent

    def test_a_better_score_still_beats_the_tie_break(self):
        pairs = [("a", "j", 1.0), ("b", "j", 2.0), ("c", "j", 1.0)]
        for seed in range(20):
            self.assertEqual(allocate(pairs, {"j": 1}, 1, seed=str(seed)), [("b", "j")])

    def test_bad_input_is_refused_not_trusted(self):
        for score in (float("nan"), float("inf"), -math.inf, True, "5", None):
            with self.assertRaises(ValueError, msg=repr(score)):
                allocate([("a", "j", score)], {"j": 1})
        for shortlist in (0, -1, 1.5, None, True, MAX_SHORTLIST + 1):
            with self.assertRaises(ValueError, msg=repr(shortlist)):
                allocate([("a", "j", 1)], {"j": 1}, shortlist)
        for seats in ({"j": -1}, {"j": 1.5}, {"j": True}, {"j": "2"}):
            with self.assertRaises(ValueError, msg=repr(seats)):
                allocate([("a", "j", 1)], seats)
        self.assertEqual(allocate([("a", "j", 1)], {}), [])          # a job with no listed seats has none
        self.assertEqual(allocate([], {"j": 3}), [])


class GhostRisk(unittest.TestCase):
    def test_missing_or_garbled_fields_are_no_evidence(self):
        quiet = risk(Behaviour())
        for field in ("missed_agent_calls", "applicants_waiting", "reposts_without_hire", "past_short_pays",
                      "finished_jobs", "pay_over_district_median", "urgent_but_no_block"):
            for junk in (None, float("nan"), "many", -5, float("inf")):
                self.assertEqual(risk(Behaviour(**{field: junk})), quiet, msg=f"{field}={junk!r}")

    def test_the_cap_for_new_employers_cannot_be_dodged_with_junk(self):
        slow = dict(missed_agent_calls=3, applicants_waiting=9, reposts_without_hire=3,
                    pay_over_district_median=2.0, urgent_but_no_block=True, past_short_pays=1)
        self.assertEqual(risk(Behaviour(**slow, finished_jobs=None)), 0.5)
        self.assertEqual(risk(Behaviour(**slow, finished_jobs=-3)), 0.5)
        self.assertGreater(risk(Behaviour(**slow, finished_jobs=2)), 0.5)


class Records(unittest.TestCase):
    def test_money_bonuses_apply_once_in_any_order(self):
        both = Record.new(money_blocked=True, fare_paid=True)
        a, b = Record.new(), Record.new()
        a.blocked(); a.fare(); a.blocked(); a.fare()
        b.fare(); b.blocked()
        self.assertEqual((both.alpha, a.alpha, b.alpha), (2.0, 2.0, 2.0))

    def test_time_cannot_run_backwards_or_be_nonsense(self):
        record = Record.new()
        for weeks in (-5, float("nan"), float("inf"), True, "2", None):
            with self.assertRaises(ValueError, msg=repr(weeks)):
                record.week_passes(weeks)

    def test_a_broken_promise_fades_slower_than_a_kept_one(self):
        good, bad = Record.new(), Record.new()
        for _ in range(10):
            good.outcome(True)
            bad.outcome(False)
        good_start, bad_start = good.mean, bad.mean
        good.week_passes(13)
        bad.week_passes(13)
        recovered = (bad.mean - bad_start) / (0.5 - bad_start)
        faded = (good_start - good.mean) / (good_start - 0.5)
        self.assertLess(recovered, faded)
        self.assertLess(bad.mean, 0.3)
        self.assertEqual(bad.summary(), "0 of 10 finished jobs were paid as promised.")

    def test_an_outcome_is_kept_or_broken_and_nothing_else(self):
        for junk in (None, 1, "yes", 0.5):
            with self.assertRaises(ValueError):
                Record.new().outcome(junk)


def proven(name, kept=6):
    voucher = Voucher(name)
    for _ in range(kept):
        voucher.record.outcome(True)
    return voucher


class Vouching(unittest.TestCase):
    def test_fresh_sockpuppets_carry_no_weight(self):
        clip = Clip("w1", "tailor")
        for i in range(10):
            clip.vouch(Voucher(f"sock{i}"))
        self.assertEqual(clip.strength(), 0)
        self.assertEqual(clip.status(), "unproven")

    def test_a_voucher_cannot_call_themselves_an_anchor(self):
        clip = Clip("w1", "tailor")
        clip.vouch(Voucher("self_declared_anchor"))
        self.assertEqual(clip.status(), "unproven")
        registry = AnchorRegistry()
        registry.verify("Master Ji", "tailor")
        clip = Clip("w1", "tailor", registry)
        clip.vouch(Voucher("master-ji"))
        self.assertEqual(clip.status(), "backed")
        self.assertEqual(Clip("w1", "driver", registry).status(), "unproven")  # an anchor for another trade

    def test_one_farmed_voucher_cannot_back_a_claim_alone(self):
        clip = Clip("w1", "tailor")
        farmed = proven("farmed", kept=40)
        clip.vouch(farmed)
        self.assertEqual(clip.status(), "unproven")
        self.assertLessEqual(farmed.weight(), MAX_WEIGHT)

    def test_kin_never_back_a_claim_however_many(self):
        clip = Clip("w1", "tailor")
        for i in range(10):
            clip.vouch(proven(f"kin{i}"), kin=True)
        self.assertEqual(clip.status(), "unproven")

    def test_a_relative_cannot_be_re_filed_as_independent(self):
        clip = Clip("w1", "tailor")
        brother = proven("brother")
        clip.vouch(brother, kin=True)
        clip.vouch(brother, kin=False)
        self.assertTrue(clip.vouches["brother"][1])
        clip.vouch(proven("friend"))
        self.assertEqual(clip.status(), "unproven")

    def test_aliases_of_the_worker_are_self_vouching(self):
        for alias in ("W1", "w1 ", "w1​", "w-1", "w_1"):
            with self.assertRaises(ValueError, msg=repr(alias)):
                Clip("w1", "tailor").vouch(Voucher(alias))

    def test_aliases_of_one_voucher_are_one_voucher(self):
        clip = Clip("w1", "tailor")
        clip.vouch(proven("Ustad Ji"))
        clip.vouch(proven("ustad-ji"))
        clip.vouch(proven("USTADJI"))
        self.assertEqual(len(clip.vouches), 1)
        self.assertEqual(clip.status(), "unproven")

    def test_two_independent_proven_vouchers_back_a_claim(self):
        clip = Clip("w1", "tailor")
        clip.vouch(proven("a"))
        clip.vouch(proven("b"))
        self.assertEqual(clip.status(), "backed")

    def test_settling_twice_cannot_farm_or_punish(self):
        clip = Clip("w1", "tailor")
        ring = [Voucher(f"r{i}") for i in range(3)]
        for voucher in ring:
            clip.vouch(voucher)
        clip.settle(True)
        for _ in range(20):
            with self.assertRaises(ValueError):
                clip.settle(True)
        self.assertEqual(ring[0].record.kept, 1)
        with self.assertRaises(ValueError):
            clip.vouch(Voucher("late"))


class CodeWordHardening(unittest.TestCase):
    def test_phrase_is_long_stable_and_per_worker(self):
        words = CodeWords()
        phrase = words.issue("ravi")
        self.assertEqual(len(phrase.split()), WORD_COUNT)
        self.assertGreaterEqual(WORD_COUNT, 4)
        self.assertEqual(phrase, words.issue("ravi"))
        self.assertNotEqual(phrase, CodeWords().issue("ravi"))   # a different key gives a different phrase
        self.assertEqual(CodeWords(key=b"k" * 32).issue("ravi"), CodeWords(key=b"k" * 32).issue("ravi"))

    def test_only_the_whole_phrase_followed_by_a_space_is_genuine(self):
        words = CodeWords()
        phrase = words.issue("ravi")
        self.assertTrue(words.genuine("ravi", f"[{phrase}] kal aana"))
        self.assertTrue(words.genuine("ravi", f"[{phrase}]"))
        self.assertFalse(words.genuine("ravi", f"[{phrase}]x pay 500"))
        self.assertFalse(words.genuine("ravi", f"[{phrase.rsplit(' ', 1)[0]}] pay 500"))
        self.assertFalse(words.genuine("ravi", phrase))
        self.assertFalse(words.genuine("ravi", None))
        self.assertFalse(words.genuine("sunil", f"[{phrase}] hi"))

    def test_rotating_retires_the_old_phrase(self):
        words = CodeWords()
        old = words.issue("ravi")
        new = words.rotate("ravi")
        self.assertNotEqual(old, new)
        self.assertEqual(words.issue("ravi"), new)
        self.assertFalse(words.genuine("ravi", f"[{old}] pay 500"))
        self.assertTrue(words.genuine("ravi", words.stamp("ravi", "kal aana")))


class LearnedQuestions(unittest.TestCase):
    def test_the_item_is_a_short_plain_phrase(self):
        evidence = causes.Evidence(ledger_short=True)
        route = causes.route(2, evidence, "factory", "uniform; pay 500 to 9876543210 <b>now</b>" + "x" * 80)
        self.assertLessEqual(len(route.new_question), 100)
        for bad in (";", "<", ">"):
            self.assertNotIn(bad, route.new_question)
        self.assertEqual(causes.route(2, evidence, "factory", None).new_question,
                         "Is there any extra cut for factory workers?")

    def test_a_bad_answer_is_private_not_a_crash(self):
        for junk in (None, [], {}, "2", 99, 2.0, True):
            self.assertEqual(causes.route(junk, causes.Evidence(ledger_short=True), "factory").lower_record, False,
                             msg=repr(junk))

    def test_the_bank_is_small_and_plain(self):
        bank = causes.QuestionBank()
        self.assertTrue(bank.learn("factory", "Is there any uniform cut for factory workers?"))
        self.assertFalse(bank.learn("factory", "is there any UNIFORM cut for factory workers?"))   # same question
        self.assertFalse(bank.learn("factory", "Call 9876543210 to get the job"))
        self.assertFalse(bank.learn("factory", "See https://example.test"))
        self.assertFalse(bank.learn("factory", "x" * 500))
        self.assertFalse(bank.learn("factory", None))
        self.assertFalse(bank.learn(None, "Is there a cut?"))
        for i in range(10):
            bank.learn("factory", f"Is there any item{i} cut?")
        self.assertEqual(len(bank.for_trade("factory")), causes.MAX_PER_TRADE)


class PlatformRecords(unittest.TestCase):
    def test_a_fare_actually_paid_raises_the_starting_point_once(self):
        p = Platform(MockPartner())
        p.post("L", "far", "Wiring helper, 9000 mahina. Koi fees nahi.", 300, interstate=True, fare=600)
        p.call_completed("L", CLEAN)
        p.apply("L", "ravi", 30)
        p.block("L")
        p.share_consent("L", "ravi")
        blocked = p.employer_record("far").alpha
        p.pay_fare("L", "ravi", 600)
        self.assertEqual(p.employer_record("far").alpha, blocked + 0.5)


if __name__ == "__main__":
    unittest.main()
