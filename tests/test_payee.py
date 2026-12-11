import unittest

from pakka.gate.payee import PayeeBook


def kinds(book, text):
    return sorted((p.kind, p.hint) for p in book.extract(text))


class Extract(unittest.TestCase):
    def setUp(self):
        self.book = PayeeBook(key=b"k" * 32)

    def test_upi_id_is_a_payee_but_an_email_is_not(self):
        self.assertEqual(kinds(self.book, "Pay to hire.now@ybl today"), [("vpa", "hi***@ybl")])
        self.assertEqual(kinds(self.book, "Send CV to hr@gmail.com or hr.jobs@tatamotors.com"), [])

    def test_phone_numbers_in_any_format_are_one_token(self):
        forms = ("paytm 9876543210", "paytm +91 98765 43210", "paytm 98765-43210", "paytm 09876543210",
                 "paytm +919876543210")
        tokens = {tuple(p.token for p in self.book.extract(f)) for f in forms}
        self.assertEqual(len(tokens), 1)
        self.assertEqual(len(next(iter(tokens))), 1)

    def test_phone_outside_a_payment_sentence_is_only_contact(self):
        got = kinds(self.book, "Wiring helper chahiye. Sampark karein 9876543210. Koi fees nahi")
        self.assertEqual(got, [("contact", "…3210")])

    def test_phone_in_a_payment_sentence_is_a_payee(self):
        got = kinds(self.book, "Joining ke liye 500 bhejo 9876543210 par")
        self.assertEqual(got, [("phone", "…3210")])

    def test_account_and_ifsc(self):
        got = kinds(self.book, "A/c no 123456789012 IFSC SBIN0001234 mein jama karo")
        self.assertEqual(got, [("account", "…9012"), ("ifsc", "SBIN…")])

    def test_numbers_that_are_not_phones_are_ignored(self):
        self.assertEqual(kinds(self.book, "Salary 12000 se 15000, 5 saal ka anubhav, pincode 226001"), [])

    def test_script_and_case_tricks_still_normalise(self):
        self.assertEqual(kinds(self.book, "PAYTM ९८७६५४३२१० पर भेजो"), [("phone", "…3210")])


class Memory(unittest.TestCase):
    def setUp(self):
        self.book = PayeeBook(key=b"k" * 32)
        self.book.observe("s1", "QuickKart", "Uniform ka 1500 jama karo, pay hire@ybl", blocked=True)
        self.book.observe("s2", "QuickKart", "Registration 500 bhejo 9876543210 par paytm, call 9000011111", blocked=True)

    def test_same_payee_under_a_new_name_and_new_words_is_linked(self):
        look = self.book.lookup("Quick Kart HR. Token amount ke liye hire@ybl")
        self.assertTrue(look.hold)
        self.assertEqual(look.scam_linked, ("hi***@ybl",))
        self.assertEqual(look.employers, ("QuickKart",))
        self.assertIn("blocked listing", look.reason())

    def test_different_language_same_phone_payee(self):
        self.assertTrue(self.book.lookup("जॉइनिंग के लिए 9876543210 पर paytm करें").hold)

    def test_shared_contact_number_is_held_for_a_person(self):
        look = self.book.lookup("Dhaba helper chahiye. Call 9000011111")
        self.assertEqual((look.scam_linked, look.shared_contact), ((), ("…1111",)))
        self.assertTrue(look.hold)

    def test_unrelated_listing_is_not_held(self):
        self.assertFalse(self.book.lookup("Wiring helper, call 9111122222. Koi fees nahi.").hold)
        self.assertFalse(self.book.lookup("Salary 9000, hr@gmail.com").hold)

    def test_a_listing_does_not_match_itself(self):
        self.assertFalse(self.book.lookup("Uniform ka 1500 jama karo, pay hire@ybl", listing_id="s1").hold)

    def test_one_report_is_not_enough_two_are(self):
        text = "Training ke liye 800 bhejo zeta@okaxis"
        self.book.observe("r1", "Acme", text, blocked=False)
        self.book.report("r1", "worker-a", text)
        self.book.report("r1", "worker-a", text)
        self.assertFalse(self.book.lookup("Naya kaam, zeta@okaxis", listing_id="other").hold)
        self.book.report("r1", "worker-b", text)
        look = self.book.lookup("Naya kaam, zeta@okaxis", listing_id="other")
        self.assertEqual(look.reported, ("ze***@okaxis",))

    def test_reports_on_a_contact_number_do_not_flag_it(self):
        text = "Helper chahiye, sampark 9222233333"
        self.book.observe("c1", "Honest", text, blocked=False)
        for who in ("a", "b", "c"):
            self.book.report("c1", who, text)
        self.assertFalse(self.book.lookup("Ek aur kaam, 9222233333").hold)

    def test_nothing_readable_is_stored(self):
        stored = repr(self.book.seen)
        for secret in ("9876543210", "9000011111", "hire@ybl", "hire"):
            self.assertNotIn(secret, stored)

    def test_tokens_depend_on_the_key(self):
        other = PayeeBook(key=b"z" * 32)
        a = self.book.extract("pay hire@ybl")[0].token
        self.assertNotEqual(a, other.extract("pay hire@ybl")[0].token)


if __name__ == "__main__":
    unittest.main()
