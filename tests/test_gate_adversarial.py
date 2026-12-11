import json
import pathlib
import time
import unittest

from pakka.gate.normalize import normalize
from pakka.gate.rules import MAX_CHARS, check, has_fee

DATA = pathlib.Path(__file__).parent / "data" / "gate_adversarial_dev.json"
DATA2 = pathlib.Path(__file__).parent / "data" / "gate_adversarial_dev2.json"
DATA3 = pathlib.Path(__file__).parent / "data" / "gate_adversarial_dev3.json"
DATA4 = pathlib.Path(__file__).parent / "data" / "gate_adversarial_dev4.json"


class DevCorpus(unittest.TestCase):
    """Four red-team corpora (100, 160, 160 and 160 texts). Each was used to build the rules once its first-run result
    was recorded, so they only guard against regressions. First runs worth remembering: on the third corpus, machine-
    generated with the rules in view, the gate missed 60 of 80 and blocked 24 of 80 honest texts. On the fourth,
    machine-generated without sight of them, it missed 13 of 80 and blocked 5 of 80.
    The other half of the first corpus lives in eval/heldout and is never read when fixing rules."""

    @classmethod
    def setUpClass(cls):
        cls.rows = sum((json.loads(path.read_text(encoding="utf-8")) for path in (DATA, DATA2, DATA3, DATA4)), [])

    def test_every_scam_in_the_dev_half_is_blocked(self):
        missed = [r["text"] for r in self.rows if r["scam"] and not has_fee(r["text"])]
        self.assertEqual(missed, [])

    def test_no_honest_listing_in_the_dev_half_is_blocked(self):
        blocked = [r["text"] for r in self.rows if not r["scam"] and has_fee(r["text"])]
        self.assertEqual(blocked, [])


class Robustness(unittest.TestCase):
    def test_huge_digit_runs_do_not_crash_or_stall(self):
        for text in ("9" * 400 + "k", "9" * 400 + " hazaar", "1" * 10000, "1." + "1" * 5000 + "k",
                     "fee " + "9" * 3000, ("1," * 3000)):
            start = time.perf_counter()
            check(text)
            normalize(text)
            self.assertLess(time.perf_counter() - start, 1.0)

    def test_text_that_is_too_long_to_read_is_held(self):
        self.assertEqual([f.rule_id for f in check("a " * MAX_CHARS)], ["F5_TOO_LONG"])

    def test_non_text_is_refused_not_passed(self):
        for bad in (None, 5, b"fee 500", ["fee"]):
            with self.assertRaises(ValueError):
                check(bad)

    def test_odd_characters_do_not_raise(self):
        for text in ("\x00fee 500\x00", "퟿" * 10, "𝕣𝕖𝕘𝕚𝕤𝕥𝕣𝕒𝕥𝕚𝕠𝕟 fee 499", "fee ​​ 500 jama karo", "ﷺ" * 50):
            check(text)


class Evasions(unittest.TestCase):
    def test_invisible_and_combining_characters_do_not_hide_a_word(self):
        for text in ("regis️tration fee Rs 499", "regis⠀tration fee Rs 499", "regiśtration fee Rs 499",
                     "regisㅤtration fee Rs 499", "R.e.g.i.s.t.r.a.t.i.o.n fee Rs 499", "regis.tration fee 499",
                     "regıstration fee Rs 499"):
            self.assertTrue(has_fee(text), text)

    def test_phone_numbers_and_dates_are_not_amounts(self):
        for text in ("Apna CV bhejo, call 9876543210", "Walk-in 15 January, joining ke liye call 9876543210",
                     "Interview 12/01/2026 subah 10 baje"):
            self.assertFalse(has_fee(text), text)

    def test_negation_only_cancels_the_word_next_to_it(self):
        self.assertTrue(has_fee("Free training aur uniform charges 500 jama karo"))
        self.assertTrue(has_fee("Koi fees nahi lekin security deposit 2000 dena hoga"))
        self.assertFalse(has_fee("Koi registration fee ya security deposit nahi lagta"))
        self.assertTrue(has_fee("Deposit 1000, no refund"))
        self.assertTrue(has_fee("Deposit 1000 wapas nahi milega"))

    def test_recruiter_fee_taken_from_first_salary_is_still_a_fee(self):
        self.assertTrue(has_fee("Placement fee 3000 pehli salary se katega"))
        self.assertFalse(has_fee("Khane ka 500 katega salary se"))

    def test_payee_forms(self):
        for text in ("Pay at ramesh.hr@okbizaxis", "jobs.desk@pnb", "hire @ ybl", "PhonePe: 9876543210",
                     "A/C 50100234567890 HDFC", "Payment personal account mein hoga"):
            self.assertTrue(has_fee(text), text)
        for text in ("Apply: careers@hdfcbank.com", "Send resume to recruitment@airtel.com",
                     "Documents: Aadhaar, PAN, bank account number aur IFSC code laana"):
            self.assertFalse(has_fee(text), text)

    def test_number_words_and_scripts(self):
        self.assertEqual(normalize("solah hazaar paanch sau"), "16500")
        self.assertTrue(has_fee("pehle do hazaar bhej do"))
        self.assertTrue(has_fee("ज्वाइनिंग से पहले 500 रुपये भेज दीजिए"))
        self.assertTrue(has_fee("पंजीकरण के लिए ५०० रुपये ट्रांसफर करें"))

    def test_unreadable_script_with_an_amount_is_held(self):
        self.assertEqual([f.rule_id for f in check("ಅರ್ಜಿ ಕೊಡಬೇಕು 500 ರೂ")][:1], ["F4_UNREADABLE_SCRIPT"])
        self.assertFalse(has_fee("ಸಂಬಳ 15000 ತಿಂಗಳಿಗೆ"))


class AskWithAPaymentCue(unittest.TestCase):
    """An amount that is not pay, beside a way to hand it over, is the ask even with no fee word."""

    def test_amounts_beside_a_payment_app_cash_a_person_or_aap_ka(self):
        for text in ("Warehouse helper 15000. Bag set 899 only, scan the scanner pic and drop the screenshot here.",
                     "Guard job 14000. Uniform together 3200, account 5010 0123 4567 89 HDFC, reply with the UTR.",
                     "Driver 28000. Car allotment ke liye bas 5k aaj shaam tak Rajesh bhai ko pahuncha dena.",
                     "Mall housekeeping 15500. Supervisor Anil ko 3000 hath me cash, receipt nahi milegi.",
                     "Delivery 800 per day. Ticket 18,000 aap ka, Andheri office me Friday ko cash.",
                     "Hotel helper 15000. Id card ku 1200 ruba GPay pannunga, number 98840 55120.",
                     "Mill job 15000. Seat hold karne ko 5k abhi, wo tumhari pehli salary me adjust ho jayega."):
            self.assertTrue(has_fee(text), text)

    def test_a_task_scam_that_pays_back_more_than_it_takes(self):
        self.assertTrue(has_fee("Videos like karo, 500 roz kamao. Level 2 unlock karne ke liye 1000 add karo, 1300 wapas milega."))

    def test_amounts_in_words_in_other_scripts_are_read(self):
        for text in ("தேவை. சம்பளம் மாதம் ₹14000. சீருடைக்காக ஆயிரத்து ஐநூறு ரூபாய் கூகுள் பே",
                     "కావాలి. జీతం 17000. సెక్యూరిటీ కోసం రెండు వేలు రూపాయలు ఫోన్ పే చేయండి",
                     "સુરત. પગાર 18000. ગણવેશ માટે બે હજાર પાંચસો રૂપિયા ગૂગલ પે કરી દેજો"):
            self.assertTrue(has_fee(text), text)

    def test_grouped_phone_and_account_numbers_are_payees(self):
        for text in ("Paytm wallet 9731 022 411", "Account 5010 0123 4567 89 HDFC", "Pay to 9876 543 210"):
            self.assertTrue(has_fee(text), text)
        self.assertFalse(has_fee("Walk-in interview. Call HR on 98450 12345. Salary 16000."))


class HonestListingsThatLookLikeAsks(unittest.TestCase):
    def test_pay_and_commission_and_insurance_the_worker_receives_or_the_company_bears(self):
        for text in ("Pay: Rs 18,000 per month, PF and ESI as per rules. Forklift operator, Chakan.",
                     "Pay will be 16,500 CTC, 12 hours duty, 6 days. Security guards for a bank, Patna.",
                     "Sales advisor. 12,000 fixed plus commission Rs 150 on every policy sold.",
                     "Group insurance: premium of Rs 499 is paid by the company for each employee. Salary 18,000.",
                     "Joining kit (worth Rs 2,500) is given free of cost: 2 uniforms, shoes, helmet and ID card.",
                     "IT support. Company provides laptop 16 GB RAM and a bike allowance. Salary 24,000.",
                     "Sales executive. Weekly incentive amount 2000 on target. Salary 14,000.",
                     "Waiter, Goa. Fixed 14,000 plus share of service charge (around 3,000 a month), food free.",
                     "Walk in at 9 AM, you will get token 230 at the gate. No fee for any round.",
                     "Form 11 will be filled by HR on joining. Form 16 is given every April."):
            self.assertFalse(has_fee(text), text)

    def test_a_customer_refund_or_an_employer_commission_is_not_the_workers_fee(self):
        self.assertFalse(has_fee("Support executive. If an item is damaged, process refund of Rs 450 to the customer."))
        self.assertFalse(has_fee("Placement agency. Employer se 8,000 commission lete hain, worker se ek paisa nahi."))
        self.assertFalse(has_fee("Cashier. Din ke end me cash company ke bank account me deposit karna hoga."))
        self.assertFalse(has_fee("Beware of fake recruiters. If anyone asks you to pay on a UPI id like jobs.help@ybl, it is not us."))
        self.assertFalse(has_fee("Send your CV to careers@sri-balaji-logistics.com or WhatsApp 98450 12345."))

    def test_the_same_words_with_a_worker_paying_are_still_blocked(self):
        for text in ("Joining kit Rs 2,500, pay now.", "Registration fee Rs 450 jama karo.",
                     "Insurance premium of Rs 499 aap ko dena hoga.", "Token amount 500 bhejo UPI par."):
            self.assertTrue(has_fee(text), text)


class FixedAfterTheBlindRound(unittest.TestCase):
    """The fixes for the fourth corpus, checked on other wordings so they are not only tied to those texts."""

    def test_purchases_investments_instalments_and_regional_asks_are_blocked(self):
        for text in ("Sabko pehle 900 ka kit khareedna padega, phir kaam milega.",
                     "You must buy our starter package for Rs 1500 to begin typing work.",
                     "Safety shoes khud kharidne padenge hamare shop se, 1100 ka.",
                     "Invest 5000 and earn 800 daily from home.",
                     "Job confirm. Payment ka screenshot bhejo tabhi joining letter milega.",
                     "Airport job. 50000 advance dena, baaki selection ke baad.",
                     "Dubai visa: give us 60000 now, work starts next month.",
                     "Hame 2500 de do, aapki seat pakki.",
                     "Joining ku munnadi 1500 rupees anuppunga.",
                     "Agey 2000 taka pathaben, tarpor chakri.",
                     "F e e 8 0 0 jama karo",
                     "Pahile 1200 rupaiya bhej dihi, tab naukri."):
            self.assertTrue(has_fee(text), text)

    def test_money_that_belongs_to_the_job_or_a_third_party_is_not_blocked(self):
        for text in ("Purchase executive wanted. Purchase raw material for the plant. Salary 22000.",
                     "Investment advisor. Help clients invest in mutual funds, SIP 500 per month. Salary 18000.",
                     "No investment required. Salary 15000, PF.",
                     "Tankhwah seedha account me aayegi, 14000. Packing staff.",
                     "Wages paid to your bank account on the 7th. Loader, 13500.",
                     "Rent security deposit 5000 paid by the customer. Rider 17000.",
                     "Receptionist. Students' fee Rs 1200 is collected online by the office. Salary 14000.",
                     "Government clerk, 29200 pay level 5 plus DA. No application fee for women.",
                     "Delivery boy: check the payment screenshot from the customer before handing the parcel. 15000.",
                     "Remaining documents are verified after selection. Salary 20000.",
                     "Uniform company degi, kuch kharidna nahi hai. Salary 13000.",
                     "You do not need to buy any kit. We provide uniform and shoes. 15000."):
            self.assertFalse(has_fee(text), text)


if __name__ == "__main__":
    unittest.main()