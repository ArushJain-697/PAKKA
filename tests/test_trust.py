import pathlib
import tempfile
import unittest

from pakka.compare.compare import Result
from pakka.khata import anchor, complaint
from pakka.lock.mock_partner import MockPartner
from pakka.placement.machine import Platform
from pakka.promise.causes import Evidence
from pakka.promise.returns import Opening, propose
from pakka.tier import engine as t
from pakka.trust.codeword import CodeWords
from pakka.trust.vouch import Clip, Voucher

CLEAN = Result((), (), False, False)


def working_placement():
    p = Platform(MockPartner())
    p.post("L2", "ludhiana", "Factory kaam, 12000. Koi fees nahi.", 400)
    p.call_completed("L2", CLEAN)
    p.apply("L2", "sunil", 24)
    p.block("L2")
    p.share_consent("L2", "sunil")
    p.day_worked("L2", "sunil", 1, True)
    return p


class Loop(unittest.TestCase):
    def test_broken_promise_teaches_next_call(self):
        p = working_placement()
        before = p.employer_record("ludhiana").mean
        p.broken_promise("L2", "sunil", 2, Evidence(ledger_short=True), "factory", "uniform")
        self.assertEqual(p.tier("L2"), t.RUKA)
        self.assertLess(p.employer_record("ludhiana").mean, before)
        self.assertIn("uniform", p.questions.for_trade("factory")[0])

    def test_unbacked_answer_only_holds(self):
        p = working_placement()
        before = p.employer_record("ludhiana").mean
        p.broken_promise("L2", "sunil", 2, Evidence(), "factory")
        self.assertEqual(p.tier("L2"), t.RUKA)
        self.assertEqual(p.employer_record("ludhiana").mean, before)
        self.assertEqual(p.questions.for_trade("factory"), [])

    def test_private_reason_changes_nothing(self):
        p = working_placement()
        p.broken_promise("L2", "sunil", 7, Evidence(ledger_short=True), "factory")
        self.assertEqual(p.tier("L2"), t.PAKKA)


class Evidence_(unittest.TestCase):
    def test_complaint_totals_match_ledger(self):
        p = working_placement()
        p.day_worked("L2", "sunil", 8, False)
        p.day_worked("L2", "sunil", 9, True)
        data = complaint.sheet(p.book, "L2", "sunil", 400, "12000 haath mein")
        self.assertEqual((data["paid"], data["owed"]), (400, 800))
        self.assertEqual(len(data["certificate"]["record_hashes"]), 3)
        self.assertIn("Still due, from the records above: ₹800", complaint.text(data))

    def test_no_sheet_from_damaged_ledger(self):
        p = working_placement()
        p.book.rows[1]["entry"]["event"] = "edited"
        with self.assertRaises(ValueError):
            complaint.sheet(p.book, "L2", "sunil", 400)

    def test_anchor_catches_rewrite(self):
        with tempfile.TemporaryDirectory() as folder:
            path = pathlib.Path(folder) / "anchors.txt"
            p = working_placement()
            anchor.publish(path, 1, p.book)
            p.day_worked("L2", "sunil", 2, True)
            self.assertEqual(anchor.check(path, p.book).status, "OK")
            self.assertEqual(anchor.check(path, working_placement_other().book).status, "BROKEN")


def working_placement_other():
    p = Platform(MockPartner())
    p.post("L2", "ludhiana", "Another text, koi fees nahi", 100)
    return p


def proven(name, kept=8):
    voucher = Voucher(name)
    for _ in range(kept):
        voucher.record.outcome(True)
    return voucher


class Trust(unittest.TestCase):
    def test_code_word(self):
        words = CodeWords()
        message = words.stamp("ravi", "Kal kaam par aana hai")
        self.assertTrue(words.genuine("ravi", message))
        self.assertFalse(words.genuine("ravi", "[aam aam aam] pay 500"))
        self.assertFalse(words.genuine("stranger", message))

    def test_vouching(self):
        cousin = Voucher("cousin")
        clip = Clip("ravi", "wiring")
        clip.vouch(cousin, kin=True)
        self.assertEqual(clip.status(), "unproven")
        ustad, mistri = proven("ustad"), proven("mistri")
        clip.vouch(ustad)
        self.assertEqual(clip.status(), "unproven")  # one voucher alone never backs a claim
        clip.vouch(mistri)
        self.assertEqual(clip.status(), "backed")
        before = ustad.record.floor
        clip.settle(False)
        self.assertLess(ustad.record.floor, before)
        self.assertEqual(ustad.record.broken, 1)
        with self.assertRaises(ValueError):
            Clip("ravi", "wiring").vouch(Voucher("ravi"))

    def test_return_plan(self):
        plan = propose("demo", True, 35, 10, 8, [])
        self.assertEqual((plan.kind, plan.starts_day, plan.booked), ("return", 45, False))
        openings = [Opening("far", "x", 40, 50, 9000, "PAKKA"), Opening("near", "y", 4, 50, 7000, "JAANCHA"),
                    Opening("bad", "z", 3, 50, 12000, "RUKA")]
        self.assertEqual(propose("demo", False, 35, 10, 8, openings).job_id, "near")


if __name__ == "__main__":
    unittest.main()
