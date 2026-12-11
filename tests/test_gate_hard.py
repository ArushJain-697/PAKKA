import unittest

from pakka.gate.extras import biased_wording, brand_warning
from pakka.gate.rules import check, has_fee

SCAMS = [
    "रजिस्ट्रेशन के लिए पांच सौ रुपये देने होंगे",
    "ਵਰਦੀ ਲਈ ੧੫੦੦ ਰੁਪਏ ਜਮ੍ਹਾਂ ਕਰਨੇ ਪੈਣਗੇ",
    "r e g i s t r a t i o n fee 499 bhejo",
    "regis​tration fee 499",
    "rеgistrаtion fее 499",
    "uniform ka paisa pehle dena padega",
    "joining se pehle do hazaar google pay karo 9876543210 par",
    "Training ke liye 2500 advance mein lagega",
    "ID card banwane ke 300 lagenge",
    "Pay Rs.1500/- as security before joining",
    "kit charge 999 only, refundable",
    "file charge ke 750 paytm karein",
    "Paytm 500 first then job",
    "aadha paisa pehle do",
    "processing ke naam par 2100",
    "booking amount 1000 lagega",
]

HONEST = [
    "Salary 12000, har mahine bank account mein jama karenge",
    "Company aapki tankhwah 10000 seedha account mein bhejegi",
    "9000 haath mein, 500 katega khane ka",
    "Kiraya hum denge, 800 rupaye joining ke din milega",
    "Uniform company degi, koi paisa nahi dena",
    "Security guard, 14000 salary, uniform free, 12 ghante",
    "Medical store par helper chahiye, 8500 mahina",
    "Data entry kaam, training free milegi, 11000",
    "Driver chahiye, license zaroori, 15000 plus 200 roz kharcha milega",
    "Dhaba helper, 7000 aur khana rehna free",
    "Courier delivery boy, 16000, apni bike zaroori",
    "Registration office mein peon, 9000 mahina",
    "Advance 2000 milega pehle hafte mein",
    "Koi bhi paisa mat dena, hum kabhi paise nahi mangte",
    "Customer se paise jama karne ka kaam, 11000",
    "Loan recovery agent, 14000",
    "10 tareekh ko salary jama hoti hai",
]


class Hardening(unittest.TestCase):
    def test_disguised_scams_caught(self):
        for text in SCAMS:
            with self.subTest(text=text):
                self.assertTrue(has_fee(text))

    def test_honest_listings_pass(self):
        for text in HONEST:
            with self.subTest(text=text):
                self.assertEqual([f.rule_id for f in check(text)], [])


class Extras(unittest.TestCase):
    def test_brand_impersonation_warns(self):
        self.assertTrue(brand_warning("Tata Motors hiring, contact tata.hr.jobs@gmail.com"))
        self.assertFalse(brand_warning("Tata Motors dealer hiring, walk in at the showroom"))

    def test_biased_wording(self):
        self.assertTrue(biased_wording("Only boys required, fair candidates"))
        self.assertTrue(biased_wording("sirf ladke chahiye"))
        self.assertFalse(biased_wording("Wiring helper chahiye"))


if __name__ == "__main__":
    unittest.main()
