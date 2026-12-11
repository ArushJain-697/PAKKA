"""Attacks found by the call and compare red team, kept as regression tests."""
import unittest

from pakka.call.extract import clean_no, extract, parse_cuts
from pakka.call.questions import plan
from pakka.call.session import Call
from pakka.compare.compare import Evidence, Listing, compare, tolerance
from pakka.promise import causes

TRADE = "electrical"


def run(listing, said, interstate=False, room=False):
    call = Call(plan(TRADE, causes.QuestionBank(), interstate=interstate, room_offered=room), consent_record=True)
    while not call.done:
        if call.awaiting_readback:
            call.keypress("1")
        else:
            call.answer(said.get(call.current.field, "theek"))
    return call, call.result(listing)


GOOD = {"in_hand": "9000 haath mein", "pre_wage_payment": "nahi", "festival_leave_days": "10 din",
        "position_open": "haan"}


class FeeAnywhereInTheCall(unittest.TestCase):
    def test_a_fee_in_any_answer_is_an_admission(self):
        for field, text in (("cuts", "uniform ka 1500 joining pe jama karna hoga"),
                            ("hours", "8 ghante. joining pe 2000 security jama karna hoga"),
                            ("pay_day", "5 tareekh, 5000 deposit pehle bhejo")):
            call, result = run(Listing(9000), {**GOOD, field: text})
            self.assertTrue(result.pre_wage_payment, field)

    def test_an_honest_call_has_no_admission(self):
        call, result = run(Listing(9000), {**GOOD, "cuts": "khane ka 500 katega", "hours": "8 ghante, Sunday off"})
        self.assertFalse(result.pre_wage_payment)

    def test_only_a_bare_no_is_a_no(self):
        for text in ("pata nahi", "nahi, bas 2000 ki id banwani padegi", "nahi, bas pehle mahine ka kiraya aap bharoge",
                     "nahi, room ka advance 2000 rupaye hai", "No. But 500 rupees processing is required",
                     "nahi, 2k lagega", "nahi. haan 500 lagega"):
            self.assertFalse(clean_no(text), text)
            call, result = run(Listing(9000), {**GOOD, "pre_wage_payment": text})
            checked = "pre_wage_payment" not in result.unclear and not result.pre_wage_payment
            self.assertFalse(checked, text)
        for text in ("nahi", "ji nahi", "ji nahi sir", "koi fees nahi", "kuch nahi dena hoga", "No"):
            self.assertTrue(clean_no(text), text)
            call, result = run(Listing(9000), {**GOOD, "pre_wage_payment": text})
            self.assertEqual(result.unclear, ())
            self.assertFalse(result.pre_wage_payment, text)


class HiddenDeductions(unittest.TestCase):
    def test_gross_figures_with_cuts_are_not_take_home(self):
        for text in ("salary 12000 hai, PF kat ke haath mein 10800", "12000 salary hai, 3000 katega",
                     "12000 milega, 3000 katega", "12000 salary hai, 40 percent katega", "12000 nahi milega",
                     "12000 per day"):
            self.assertFalse(extract("money", text)[1], text)

    def test_plain_take_home_still_works(self):
        for text, value in (("9000 haath mein, 500 katega khane ka", 9000), ("12500 haath mein", 12500),
                            ("solah hazaar paanch sau haath mein", 16500)):
            self.assertEqual(extract("money", text), (value, True), text)

    def test_cuts_are_parsed_and_can_exceed_half(self):
        cuts = parse_cuts("PF 3000, room 5000, uniform 2000, advance 4000 katega")
        self.assertEqual(sum(cuts.values()), 14000)
        self.assertEqual(parse_cuts("PF 3000, room 5000, kul 8000 katega"), {"total": 8000})
        self.assertEqual(parse_cuts("kuch nahi katega"), {})
        call, result = run(Listing(9000), {**GOOD, "in_hand": "9000 haath mein",
                                           "cuts": "PF 3000, room 5000, uniform 2000, advance 4000 katega"})
        self.assertTrue(result.cuts_over_half)

    def test_unparseable_cuts_do_not_crash_compare(self):
        answers = {"cuts": Evidence("text, not a dict")}
        compare(Listing(9000), answers, "")


class PayAndTolerance(unittest.TestCase):
    def test_tolerance_is_small_and_one_sided(self):
        self.assertEqual(tolerance(9000), 100)
        self.assertEqual(tolerance(100000), 1000)
        def said(figure):
            return {"in_hand": Evidence(figure, f"{figure} haath mein", True, True)}
        spans = "9000 haath mein 9500 haath mein 8700 haath mein 8850 haath mein 8900 haath mein"
        self.assertEqual(compare(Listing(9000), said(8900), spans).contradictions, ())
        self.assertTrue(compare(Listing(9000), said(8700), spans).contradictions)
        self.assertTrue(compare(Listing(14000), said(13580), "13580 haath mein").contradictions)
        # an employer who says more than listed is not flagged for it
        self.assertEqual(compare(Listing(9000), said(9500), spans).contradictions, ())

    def test_a_thousand_listed_seven_hundred_said_is_a_cut(self):
        ev = {"in_hand": Evidence(700, "700 haath mein", True, True)}
        self.assertTrue(compare(Listing(1000), ev, "700 haath mein").contradictions)


class RoomLeaveAndPosition(unittest.TestCase):
    def test_a_free_room_claim_needs_an_answer(self):
        call, result = run(Listing(9000, room_free=True), GOOD)
        self.assertIn("room_charge", result.unclear)
        call, result = run(Listing(9000, room_free=True), {**GOOD, "room_charge": "nahi"}, room=True)
        self.assertEqual(result.unclear, ())
        call, result = run(Listing(9000, room_free=True), {**GOOD, "room_charge": "800 rupaye"}, room=True)
        self.assertTrue(any("room listed as free" in c for c in result.contradictions))

    def test_less_festival_leave_than_listed_is_a_contradiction(self):
        call, result = run(Listing(9000, leave_days=10), {**GOOD, "festival_leave_days": "koi chhutti nahi milegi"})
        self.assertTrue(any("festival leave" in c for c in result.contradictions))
        call, result = run(Listing(9000, leave_days=10), GOOD)
        self.assertEqual(result.contradictions, ())

    def test_position_filled_is_a_contradiction(self):
        call, result = run(Listing(9000), {**GOOD, "position_open": "nahi, bhar chuki hai"})
        self.assertTrue(any("not open" in c for c in result.contradictions))

    def test_a_yes_to_a_learned_question_is_a_red_flag(self):
        bank = causes.QuestionBank()
        bank.learn(TRADE, "Kya uniform ka paisa lete hain?")
        call = Call(plan(TRADE, bank), consent_record=True)
        said = {**GOOD, "learned_1": "haan"}
        while not call.done:
            if call.awaiting_readback:
                call.keypress("1")
            else:
                call.answer(said.get(call.current.field, "theek"))
        self.assertTrue(any("learned_1" in c for c in call.result(Listing(9000)).contradictions))


class Robustness(unittest.TestCase):
    def test_a_non_text_answer_does_not_poison_the_transcript(self):
        call = Call(plan(TRADE, causes.QuestionBank()), consent_record=True)
        before = list(call.turns)
        for bad in (None, 5, b"x", ["a"]):
            with self.assertRaises(ValueError):
                call.answer(bad)
        self.assertEqual(call.turns, before)

    def test_ji_is_not_yes_and_fractions_of_a_day_are_unclear(self):
        self.assertEqual(extract("yesno", "ji nahi"), (False, True))
        self.assertFalse(extract("days", "1.5 din")[1])
        self.assertFalse(extract("days", "0.5 din")[1])
        self.assertEqual(extract("days", "10 din"), (10, True))


if __name__ == "__main__":
    unittest.main()
