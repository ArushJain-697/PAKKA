import random
import unittest

from pakka.compare.compare import Result
from pakka.lock.mock_partner import MockPartner, PartnerError
from pakka.placement.machine import Platform, Refused
from pakka.tier import engine as t

CLEAN = Result((), (), False, False)
HONEST = "Wiring helper, 9000 mahina. Koi fees nahi."


def locked(interstate=False, wage=350, seats=1):
    p = Platform(MockPartner())
    p.post("L", "demo", HONEST, wage, interstate=interstate, fare=600 if interstate else 0, seats=seats)
    p.call_completed("L", CLEAN)
    p.apply("L", "ravi", 22)
    p.block("L")
    p.share_consent("L", "ravi")
    return p


class Flow(unittest.TestCase):
    def test_path_to_pakka_and_pay(self):
        p = locked()
        self.assertEqual(p.tier("L"), t.PAKKA)
        for day in range(1, 8):
            p.day_worked("L", "ravi", day, checked_in=day != 3)
        self.assertEqual(sum(x["amount"] for x in p.partner.transfers), 6 * 350)
        self.assertTrue(all(x["to"] == "ravi" for x in p.partner.transfers))
        self.assertIsNone(p.book.verify())

    def test_share_needs_lock(self):
        p = Platform(MockPartner())
        p.post("L", "demo", HONEST, 350)
        p.call_completed("L", CLEAN)
        p.apply("L", "ravi", 22)
        with self.assertRaises(Refused):
            p.share_consent("L", "ravi")

    def test_fee_listing_never_called(self):
        p = Platform(MockPartner())
        tier = p.post("S", "scam", "joining ke time 1500 jama karna hoga", 350)
        self.assertEqual(tier, t.BAND)
        self.assertEqual(p.outbox, [])
        with self.assertRaises(Refused):
            p.call_completed("S", CLEAN)

    def test_safety_answer_holds_all_listings(self):
        p = locked()
        p.post("L2", "demo", HONEST, 350)
        p.checkin("L", "ravi", 1, documents_taken=True, family="maa")
        self.assertEqual({p.tier("L"), p.tier("L2")}, {t.RUKA})
        self.assertIn("family_sms", [j.kind for j in p.outbox])

    def test_reports_and_sweep(self):
        p = locked(seats=3)
        for w in ("a", "b"):
            p.apply("L", w, 30)
        p.report_fee("L", "a")
        self.assertEqual(p.tier("L"), t.RUKA)
        p.report_fee("L", "a")
        self.assertEqual(p.tier("L"), t.RUKA)
        p.report_fee("L", "b")
        self.assertEqual(p.tier("L"), t.BAND)
        self.assertIn("ravi", [j.to for j in p.outbox if j.kind == "warning"])

    def test_revoke_after_fare(self):
        p = locked(interstate=True)
        p.pay_fare("L", "ravi", 600)
        p.block_revoked_by_employer("L")
        self.assertFalse(p.morning_of_travel("L", "ravi"))
        self.assertEqual(p.tier("L"), t.BAND)
        self.assertEqual(p.partner.transfers[0]["amount"], 600)

    def test_new_interstate_employer_cap(self):
        p = Platform(MockPartner())
        p.post("L", "far", HONEST, 300, interstate=True, seats=3, fare=100)
        p.call_completed("L", CLEAN)
        for w in ("a", "b", "c"):
            p.apply("L", w, 20)
        p.block("L")
        for w in ("a", "b", "c"):
            p.share_consent("L", w)
        p.pay_fare("L", "a", 100)
        p.pay_fare("L", "b", 100)
        with self.assertRaises(Refused):
            p.pay_fare("L", "c", 100)

    def test_minor_refused_away_from_home(self):
        p = Platform(MockPartner())
        p.post("L", "far", HONEST, 350, interstate=True)
        with self.assertRaises(Refused):
            p.apply("L", "kid", 17)

    def test_unchecked_expires(self):
        p = Platform(MockPartner())
        p.post("L", "demo", HONEST, 350)
        p.advance_days(8)
        self.assertEqual(p.tier("L"), "EXPIRED")
        self.assertFalse(p.visible_to_workers("L"))


class RandomSequences(unittest.TestCase):
    """Thousands of random event orders; the invariants must hold after every step."""

    def test_invariants(self):
        self.reached = {"PAKKA": 0, "fare": 0, "day": 0, "BAND": 0, "RUKA": 0}
        for seed in range(1500):
            rng = random.Random(seed)
            partner = MockPartner()
            p = Platform(partner)
            fee = rng.random() < 0.2
            text = "registration fees 499 bhejo" if fee else HONEST
            interstate = rng.random() < 0.5
            wage = rng.choice([300, 350, 900])
            p.post("L", "emp", text, wage, interstate=interstate, consent_record=rng.random() < 0.9,
                   seats=rng.choice([1, 1, 2]) if wage < 900 else 1, fare=rng.choice([0, 500]))
            workers = ["a", "b", "c", "d"]
            results = [CLEAN, Result(("pay",), (), False, False), Result((), ("in_hand",), False, False)]
            actions = [
                lambda: p.call_completed("L", rng.choice(results) if rng.random() < 0.3 else CLEAN),
                lambda: p.apply("L", rng.choice(workers), rng.choice([17, 25])),
                lambda: p.block("L"),
                lambda: p.share_consent("L", rng.choice(workers)),
                lambda: p.pay_fare("L", rng.choice(workers), 500),
                lambda: p.day_worked("L", rng.choice(workers), rng.randint(1, 9), rng.random() < 0.8,
                                     rng.random() < 0.1),
                lambda: p.report_fee("L", rng.choice(workers)),
                lambda: p.block_revoked_by_employer("L"),
                lambda: p.second_voter("L", rng.random() < 0.5),
                lambda: p.advance_days(rng.randint(0, 3)),
                lambda: p.checkin("L", rng.choice(workers), 7, pay_matches=rng.random() < 0.5),
                lambda: p.resolve_day("L", rng.choice(workers), rng.randint(1, 9), rng.random() < 0.5),
            ]
            weights = [4, 6, 4, 6, 5, 6, 0.2, 0.2, 0.2, 1, 0.4, 1]
            for step in range(40):
                try:
                    rng.choices(actions, weights)[0]()
                except (Refused, PartnerError, ValueError):
                    pass
                with self.subTest(seed=seed, step=step):
                    self.check(p, partner, fee)
                tier = p.tier("L")
                if tier in self.reached:
                    self.reached[tier] += 1
            for row in p.book.rows:
                if row["entry"]["event"] in self.reached:
                    self.reached[row["entry"]["event"]] += 1
        # guard against a vacuous run
        for name, count in self.reached.items():
            self.assertGreater(count, 100, f"{name} reached only {count} times")

    def check(self, p, partner, fee):
        lst = p.listings["L"]
        tier = p.tier("L")
        # money only ever leaves the employer, towards a worker
        self.assertTrue(all(x["from"].startswith("payer:") and x["to"] in "abcd" for x in partner.transfers))
        if fee or (lst.compare and lst.compare.pre_wage_payment):
            self.assertEqual(tier, t.BAND)
        if tier == t.PAKKA:
            mandate = p.mandate("L")
            covered, _ = p.coverage("L")
            self.assertTrue(covered and mandate.alive(partner.today))
            # a lock that is called Locked still pays everything owed to the workers who accepted
            self.assertGreaterEqual(mandate.remaining, p.outstanding("L"))
            self.assertTrue(lst.call_done and not lst.compare.contradictions and not lst.compare.unclear)
            self.assertFalse(lst.reports or lst.mismatch or lst.second_voter_flag or lst.block_revoked)
        for placement in lst.placements.values():
            if placement.state == "TRAVELLING":
                self.assertGreater(placement.fare_paid, 0)
        if lst.reports:
            self.assertIn(tier, (t.RUKA, t.BAND))
        mandate = p.mandate("L")
        if mandate:
            self.assertLessEqual(mandate.debited, mandate.amount)
            self.assertLessEqual(mandate.amount, 10_000)
        for placement in lst.placements.values():
            self.assertLessEqual(placement.days_paid, 6)
            self.assertLessEqual(placement.fare_paid, lst.fare)
        self.assertIsNone(p.book.verify())


if __name__ == "__main__":
    unittest.main()
