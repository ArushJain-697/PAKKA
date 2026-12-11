"""Attacks found by the money and call red teams, kept as regression tests."""
import unittest

from pakka.app.service import ERRORS, FARE, Service
from pakka.compare.compare import Result
from pakka.lock.mock_partner import Employer, MockPartner, PartnerError
from pakka.placement.machine import COOLING_OFF_DAYS, Platform, Refused, name_key
from pakka.tier import engine as t

CLEAN = Result((), (), False, False)
FEE_CALL = Result((), (), True, False)
HONEST = "Wiring helper, 9000 mahina. Koi fees nahi."


def listing(p, lid="L", employer="demo", wage=350, seats=1, fare=0, interstate=False, workers=("ravi",)):
    p.post(lid, employer, HONEST, wage, interstate=interstate, seats=seats, fare=fare)
    p.call_completed(lid, CLEAN, promised_pay=9000)
    for w in workers:
        p.apply(lid, w, 30)


def locked(p, lid="L", employer="demo", **kw):
    listing(p, lid, employer, **kw)
    p.block(lid)
    for w in kw.get("workers", ("ravi",)):
        p.share_consent(lid, w)


class FeeAdmission(unittest.TestCase):
    def test_a_fee_said_on_one_call_survives_a_clean_second_call(self):
        p = Platform(MockPartner())
        p.post("L", "demo", HONEST, 350)
        p.call_completed("L", FEE_CALL)
        self.assertEqual(p.tier("L"), t.BAND)
        p.call_completed("L", CLEAN)
        self.assertEqual(p.tier("L"), t.BAND)

    def test_service_refuses_to_call_again_and_to_rewrite_around_it(self):
        app = Service()
        app.start_call("knitwear")
        while not app.calls["knitwear"].done:
            call = app.calls["knitwear"]
            if call.awaiting_readback:
                app.call_reply("knitwear", key="1")
            else:
                app.call_reply("knitwear", text="haan, 500 dena padega" if call.current.field == "pre_wage_payment"
                               else "12500 haath mein" if call.current.field == "in_hand" else "theek")
        self.assertEqual(app.platform.tier("knitwear"), t.BAND)
        for action in (lambda: app.start_call("knitwear"), lambda: app.match_listing("knitwear")):
            with self.assertRaises(ERRORS):
                action()

    def test_only_a_person_can_clear_a_misheard_fee(self):
        p = Platform(MockPartner())
        p.post("L", "demo", HONEST, 350)
        p.call_completed("L", FEE_CALL)
        p.review("L", False)
        self.assertEqual(p.tier("L"), t.KACHCHA)
        p.call_completed("L", CLEAN)
        self.assertEqual(p.tier("L"), t.JAANCHA)


class OneLockPerListing(unittest.TestCase):
    def test_same_name_listings_do_not_share_a_lock(self):
        p = Platform(MockPartner())
        locked(p, "L", "Demo Electricals")
        listing(p, "M", "demo electricals")  # same name, typed differently, no lock of its own
        with self.assertRaises(Refused):
            p.share_consent("M", "ravi")
        for day in range(1, 7):
            p.day_worked("L", "ravi", day, True)
        self.assertEqual(p.tier("M"), t.JAANCHA)
        self.assertEqual(p.mandate("M"), None)

    def test_a_squatter_cannot_drain_or_block_the_real_employers_lock(self):
        p = Platform(MockPartner())
        locked(p, "real", "Real Co")
        locked(p, "squat", "REAL CO.", workers=("mallory",))
        before = p.mandate("real").remaining
        for day in range(1, 7):
            p.day_worked("squat", "mallory", day, True)
        self.assertEqual(p.mandate("real").remaining, before)
        self.assertEqual(p.tier("real"), t.PAKKA)

    def test_names_that_differ_only_in_case_and_punctuation_are_one_record(self):
        p = Platform(MockPartner())
        self.assertIs(p.employer_record("Acme Ltd"), p.employer_record("ACME  ltd."))
        self.assertEqual(name_key("Acme Ltd."), name_key(" acme ltd"))


class LockCoversEverySeatAndTheFare(unittest.TestCase):
    def test_the_fare_does_not_eat_the_wages(self):
        p = Platform(MockPartner())
        locked(p, wage=350, fare=600, interstate=True)
        self.assertEqual(p.mandate("L").amount, 6 * 350 + 600)
        p.pay_fare("L", "ravi", 600)
        self.assertEqual(p.tier("L"), t.PAKKA)
        for day in range(1, 7):
            p.day_worked("L", "ravi", day, True)
        self.assertEqual(sum(x["amount"] for x in p.partner.transfers), 6 * 350 + 600)
        self.assertFalse(p.listings["L"].mismatch)
        self.assertEqual(p.tier("L"), t.PAKKA)  # fully paid is still a kept promise, not a lapsed lock

    def test_a_lock_sized_for_one_worker_cannot_be_sold_to_four(self):
        p = Platform(MockPartner())
        listing(p, wage=1000, seats=1, workers=("a", "b", "c", "d"))
        p.block("L")
        p.share_consent("L", "a")
        for w in ("b", "c", "d"):
            with self.assertRaises(Refused):
                p.share_consent("L", w)

    def test_two_seats_are_both_paid_in_full(self):
        p = Platform(MockPartner())
        locked(p, wage=300, seats=2, workers=("a", "b"))
        self.assertEqual(p.mandate("L").amount, 2 * 6 * 300)
        for w in ("a", "b"):
            for day in range(1, 7):
                p.day_worked("L", w, day, True)
        self.assertEqual(p.mandate("L").remaining, 0)
        self.assertFalse(p.listings["L"].mismatch)

    def test_seats_that_do_not_fit_the_limit_are_refused_at_posting(self):
        with self.assertRaises(Refused):
            Platform(MockPartner()).post("L", "x", HONEST, 900, seats=2)

    def test_a_cut_lock_is_not_called_locked(self):
        p = Platform(MockPartner())
        locked(p)
        p.partner.user_modify(Employer(p.listings["L"].mandate_key), 500)
        self.assertEqual(p.tier("L"), t.BAND)


class TermsFreeze(unittest.TestCase):
    def test_no_call_or_edit_after_a_worker_accepted(self):
        p = Platform(MockPartner())
        locked(p)
        with self.assertRaises(Refused):
            p.call_completed("L", CLEAN, daily_wage=100)
        with self.assertRaises(Refused):
            p.edit("L", "Wiring helper, 4000 mahina")
        self.assertEqual(p.listings["L"].daily_wage, 350)

    def test_the_accepted_wage_is_what_is_paid(self):
        p = Platform(MockPartner())
        locked(p, wage=350)
        p.listings["L"].daily_wage = 100  # even if something upstream tried
        p.day_worked("L", "ravi", 1, True)
        self.assertEqual(p.partner.transfers[-1]["amount"], 350)

    def test_service_refuses_a_re_call_after_accept_and_pays_the_sealed_promise(self):
        app = Service()
        app.interested("electricals")
        app.lock("electricals")
        app.accept("electricals")
        for action in (lambda: app.start_call("electricals"), lambda: app.match_listing("electricals")):
            with self.assertRaises(ERRORS):
                action()
        seal = app.platform.listings["electricals"].seal
        self.assertEqual(seal.get("in_hand"), 9000)
        self.assertTrue(seal.code)
        self.assertIn("seal", [r["entry"]["event"] for r in app.platform.book.rows])


class Days(unittest.TestCase):
    def test_a_day_must_be_a_real_new_whole_day(self):
        p = Platform(MockPartner())
        locked(p)
        for bad in (0, -1, 1.0, True, "1", None):
            with self.assertRaises(Refused, msg=repr(bad)):
                p.day_worked("L", "ravi", bad, True)
        p.day_worked("L", "ravi", 1, True)
        with self.assertRaises(Refused):
            p.day_worked("L", "ravi", 1, True)
        self.assertEqual(len(p.partner.transfers), 1)

    def test_a_disputed_day_is_decided_by_a_person_and_stays_covered_until_then(self):
        p = Platform(MockPartner())
        locked(p)
        p.day_worked("L", "ravi", 1, True, disputed=True)
        self.assertEqual(p.partner.transfers, [])
        self.assertEqual(p.outstanding("L"), 6 * 350)
        self.assertEqual(p.tier("L"), t.PAKKA)
        p.resolve_day("L", "ravi", 1, True)
        self.assertEqual(p.partner.transfers[-1]["amount"], 350)
        with self.assertRaises(Refused):
            p.resolve_day("L", "ravi", 1, True)
        p.day_worked("L", "ravi", 2, True, disputed=True)
        p.resolve_day("L", "ravi", 2, False)
        self.assertEqual(p.outstanding("L"), 4 * 350)
        self.assertIsNone(p.book.verify())


class PaydayAndProof(unittest.TestCase):
    def test_paid_as_promised_needs_a_bank_backed_payday_and_happens_once(self):
        p = Platform(MockPartner())
        locked(p)
        p.day_worked("L", "ravi", 1, True)
        with self.assertRaises(Refused):
            p.day30_confirmed("L", "ravi", True)
        self.assertEqual(p.proven_payers, set())
        p.payday("L", "ravi", 9000, "FULL", credited=9000)
        p.day30_confirmed("L", "ravi", True)
        self.assertEqual(len(p.proven_payers), 1)
        with self.assertRaises(Refused):
            p.day30_confirmed("L", "ravi", True)

    def test_a_typed_figure_alone_never_makes_an_employer_proven(self):
        app = Service()
        app.interested("electricals")
        app.lock("electricals")
        app.accept("electricals")
        app.work_day("electricals", True, False)
        app.worker_pay_answer("electricals", "full")
        app.employer_pay_entry("electricals", 9000, False)  # said, in cash: no bank record
        self.assertEqual(app.paydays["electricals"]["result"], "UNKNOWN")
        self.assertEqual(app.platform.proven_payers, set())

    def test_a_upi_payment_is_what_the_partner_saw(self):
        app = Service()
        app.interested("electricals")
        app.lock("electricals")
        app.accept("electricals")
        app.work_day("electricals", True, False)
        app.worker_pay_answer("electricals", "full")
        app.employer_pay_entry("electricals", 9000, True)
        self.assertEqual(app.paydays["electricals"]["result"], "FULL")
        salary = [x for x in app.partner.transfers if x["kind"] == "salary"]
        self.assertEqual([x["amount"] for x in salary], [9000])
        self.assertEqual(len(app.platform.proven_payers), 1)

    def test_nobody_can_file_twice_or_flip_an_answer(self):
        app = Service()
        app.interested("electricals")
        app.lock("electricals")
        app.accept("electricals")
        app.work_day("electricals", True, False)
        app.worker_pay_answer("electricals", "less")
        with self.assertRaises(ERRORS):
            app.worker_pay_answer("electricals", "full")
        app.employer_pay_entry("electricals", 100, True)
        with self.assertRaises(ERRORS):
            app.employer_pay_entry("electricals", 9000, True)

    def test_the_cause_needs_a_settled_payday(self):
        app = Service()
        app.interested("electricals")
        app.lock("electricals")
        app.accept("electricals")
        app.work_day("electricals", True, False)
        with self.assertRaises(ERRORS):
            app.cause("electricals", 1, "x")


class Standing(unittest.TestCase):
    def test_only_someone_who_applied_can_report(self):
        p = Platform(MockPartner())
        listing(p)
        with self.assertRaises(Refused):
            p.report_fee("L", "stranger")
        p.report_fee("L", "ravi")
        self.assertEqual(p.tier("L"), t.RUKA)

    def test_cancelling_after_a_worker_accepted_earns_a_cooling_off(self):
        p = Platform(MockPartner())
        listing(p, "M", "demo")
        p.block("M", payer="same-upi")
        p.share_consent("M", "ravi")
        p.block_revoked_by_employer("M")
        listing(p, "O", "x")
        with self.assertRaises(Refused):
            p.block("O", payer="same-upi")
        p.block("O", payer="another-upi")  # a different payer account is not penalised
        listing(p, "Q", "y")
        p.advance_days(COOLING_OFF_DAYS)
        p.block("Q", payer="same-upi")

    def test_a_bad_payer_reference_is_refused(self):
        p = Platform(MockPartner())
        listing(p)
        for bad in ("", "a b", "x" * 100, 5, "ab"):
            with self.assertRaises((Refused, ValueError), msg=repr(bad)):
                p.block("L", payer=bad)


class Validation(unittest.TestCase):
    def test_post_rejects_nonsense(self):
        p = Platform(MockPartner())
        for args in (dict(listing_id="", employer="x", text="t", daily_wage=100),
                     dict(listing_id="a", employer="", text="t", daily_wage=100),
                     dict(listing_id="a", employer="x", text=None, daily_wage=100),
                     dict(listing_id="a", employer="x", text="t", daily_wage=0),
                     dict(listing_id="a", employer="x", text="t", daily_wage=-5),
                     dict(listing_id="a", employer="x", text="t", daily_wage=True),
                     dict(listing_id="a", employer="x", text="t", daily_wage=1.5),
                     dict(listing_id="a", employer="x", text="t", daily_wage=100, seats=0),
                     dict(listing_id="a", employer="x", text="t", daily_wage=100, fare=-1)):
            with self.assertRaises((ValueError, Refused), msg=repr(args)):
                p.post(**args)

    def test_partner_refuses_non_integer_money_and_reused_keys(self):
        from pakka.lock.mock_partner import Worker
        partner = MockPartner()
        for bad in (1.5, True, "100", float("nan")):
            with self.assertRaises(PartnerError):
                partner.block(Employer("e"), bad)
        partner.block(Employer("e"), 1000)
        partner.debit(Employer("e"), Worker("w"), 100, "k")
        with self.assertRaises(PartnerError):
            partner.debit(Employer("e"), Worker("w"), 200, "k")
        with self.assertRaises(PartnerError):
            MockPartner().user_revoke(Employer("nobody"))


class ViewsSurviveAnyCallState(unittest.TestCase):
    def test_a_half_finished_second_call_cannot_crash_the_screens(self):
        app = Service()
        app.start_call("electricals")
        app.call_reply("electricals", text="pata nahi kitna")
        app.call_reply("electricals", text="shayad")
        app.worker_view()
        app.employer_view()
        app.board_view()

    def test_the_employer_screen_never_shows_the_workers_reason(self):
        app = Service()
        for job in app.employer_view()["jobs"]:
            self.assertNotIn("advice", job)


class Bounds(unittest.TestCase):
    def test_the_demo_holds_a_bounded_amount(self):
        from pakka.app import service
        app = Service()
        for i in range(service.MAX_LISTINGS - len(app.info)):
            app.post(f"Emp {i}", "Helper", "dhaba", "bahraich", 8000, 5, False, "Helper chahiye.", True)
        with self.assertRaises(ERRORS):
            app.post("One more", "Helper", "dhaba", "bahraich", 8000, 5, False, "Helper chahiye.", True)

    def test_names_cannot_carry_markup_or_control_text(self):
        app = Service()
        for bad in ("<img src=x onerror=1>", "a\nb", "x" * 41, "", "   ", None, 5):
            with self.assertRaises(ERRORS, msg=repr(bad)):
                app.post(bad, "Helper", "dhaba", "bahraich", 8000, 5, False, "Helper chahiye.", True)
            with self.assertRaises(ERRORS, msg=repr(bad)):
                app.post("Fine Co", bad, "dhaba", "bahraich", 8000, 5, False, "Helper chahiye.", True)


class PayeeMemory(unittest.TestCase):
    def test_a_clean_looking_listing_sharing_a_scam_contact_is_held(self):
        p = Platform(MockPartner())
        p.post("A", "scam co", "Registration fees 500 bhejo, call 9876543210", 350)
        self.assertEqual(p.tier("A"), t.BAND)
        p.post("B", "new name", "Helper chahiye 12000 mahina. Call 9876543210 for details", 350)
        self.assertEqual(p.tier("B"), t.RUKA)
        self.assertIn("blocked listing", p.listings["B"].hold_reason)

    def test_the_forward_checker_reports_a_known_payee(self):
        app = Service()
        app.platform.post("Z", "scam", "Joining fees 500 PhonePe 9811122233", 350)
        self.assertTrue(app.screen("Naukri pakki. Paytm 500 first. 9811122233")["fee"])
        self.assertIn("blocked", app.screen("Call me 9811122233 for the job")["known_payee"])
        self.assertEqual(app.screen("Call me 9000011111 for the job")["known_payee"], "")


class Anchors(unittest.TestCase):
    def test_the_demo_publishes_roots_the_sheet_can_be_checked_against(self):
        app = Service()
        app.interested("electricals")
        app.lock("electricals")
        app.accept("electricals")
        app.work_day("electricals", True, False)
        self.assertEqual(app.board_view()["ledger"]["anchored"], "OK")
        text = app.sheet("electricals")["text"]
        self.assertIn("anchored: the first", text)
        self.assertEqual(len(app.anchors_text().splitlines()), len(app.anchors.entries))


if __name__ == "__main__":
    unittest.main()
