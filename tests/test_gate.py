import random
import unittest

from pakka.gate.normalize import normalize
from pakka.gate.rules import check, has_fee

L1 = ("QuickKart Staffing Services (registered agency), hiring for an e-commerce warehouse. Packing job, "
      "₹16,000 mahina. Joining ke time uniform aur ID card ka ₹1,500 jama karna hoga, 3 mahine baad wapas.")
L3 = ("Demo Electricals, Bahraich. Wiring helper. ₹9,500 mahina, ₹500 katega dopahar ke khane ka. "
      "Haath mein ₹9,000, cash, har mahine 1 tareekh. Koi fees nahi.")


class Normalise(unittest.TestCase):
    def test_numbers(self):
        for raw in ("१५००", "pandrah sau", "dedh hazaar", "1.5k", "15OO", "1,500"):
            self.assertIn("1500", normalize(raw), raw)

    def test_indian_grouping(self):
        self.assertIn("150000", normalize("1,50,000"))


class Gate(unittest.TestCase):
    def test_scam_listing_blocked(self):
        self.assertTrue(has_fee(L1))
        self.assertEqual(check(L1)[0].amount, 1500)

    def test_honest_listing_passes(self):
        self.assertEqual(check(L3), [])

    def test_negation_passes(self):
        for text in ("Koi fees nahi.", "No registration fee.", "Koi charge nahi lagega", "Zero charges",
                     "₹0 charge", "Kuch bhi nahi dena hoga", "Training free, stipend ₹3,000",
                     "₹14,000 salary, uniform free"):
            self.assertFalse(has_fee(text), text)

    def test_threat_is_not_negation(self):
        self.assertTrue(has_fee("fees nahi to job nahi, 500 jama karo"))

    def test_deduction_is_not_fee(self):
        for text in ("Room ka ₹1000 katega salary se", "PF katauti 12 percent", "Advance ₹2000 milega"):
            self.assertFalse(has_fee(text), text)

    def test_job_titles_are_not_fees(self):
        self.assertFalse(has_fee("Security guard chahiye, salary 12000, 8 ghante duty"))
        self.assertFalse(has_fee("Medical shop helper, 9000 mahina"))

    def test_refundable_deposit_blocks(self):
        self.assertTrue(has_fee("Refundable deposit ₹1000, baad mein wapas"))

    def test_payee_handle_blocks(self):
        self.assertTrue(has_fee("Joining ke liye hire@ybl par bhej do"))

    def test_devanagari_and_number_words(self):
        self.assertTrue(has_fee("यूनिफॉर्म के लिए १५०० जमा करें"))
        self.assertTrue(has_fee("uniform ke liye pandrah sau dena hoga"))

    def test_known_scam_phrasings(self):
        for text in ("Registration fee 499 only", "Courier charges ₹499 pay karo",
                     "security amount 3500 transfer karna hoga", "uniform ka ₹1,500, joining pe wapas mil jayega",
                     "Medical test ke 800 rupaye bharna padega"):
            self.assertTrue(has_fee(text), text)


class WorkerNeverPays(unittest.TestCase):
    """Generated development set. It only covers phrasings we wrote, so it is not proof."""

    def test_generated_fee_requests(self):
        rng = random.Random(42)
        nouns = ["registration", "uniform", "kit", "medical", "training", "verification", "security", "courier"]
        asks = ["{n} ka ₹{a} jama karna hoga", "{n} fees {a} dena padega", "pehle {n} ke liye {a} bhejo",
                "{n} charge Rs {a} pay karo", "joining se pehle {a} rupaye jama karo"]
        filler = ["Packing job 15000 salary.", "Ghar ke paas kaam.", "Turant bharti.", "Hindi aani chahiye.", ""]
        for _ in range(2000):
            amount = rng.choice([199, 499, 800, 1000, 1500, 3500])
            sentence = rng.choice(asks).format(n=rng.choice(nouns), a=amount)
            text = f"{rng.choice(filler)} {sentence}. {rng.choice(filler)}"
            self.assertTrue(has_fee(text), text)


if __name__ == "__main__":
    unittest.main()
