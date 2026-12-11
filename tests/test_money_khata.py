import unittest

from pakka.khata import ledger as k
from pakka.lock.mock_partner import Employer, MockPartner, PartnerError, Worker

DEMO, RAVI = Employer("demo-electricals"), Worker("ravi")


class Money(unittest.TestCase):
    def setUp(self):
        self.p = MockPartner()
        self.p.block(DEMO, 2100)

    def test_block_is_not_payment(self):
        self.assertEqual(self.p.transfers, [])

    def test_no_worker_debit_path(self):
        with self.assertRaises(PartnerError):
            self.p.debit(RAVI, DEMO, 350, "x")
        with self.assertRaises(PartnerError):
            self.p.block(RAVI, 100)

    def test_retried_webhook_pays_once(self):
        self.p.debit(DEMO, RAVI, 350, "place1:day1")
        self.p.debit(DEMO, RAVI, 350, "place1:day1")
        self.assertEqual(len(self.p.transfers), 1)

    def test_revoke(self):
        self.p.user_revoke(DEMO)
        self.assertEqual(self.p.block_status(DEMO, 2100), (False, True))
        with self.assertRaises(PartnerError):
            self.p.debit(DEMO, RAVI, 350, "d2")

    def test_modify_down_and_limits(self):
        self.p.user_modify(DEMO, 500)
        self.assertEqual(self.p.block_status(DEMO, 2100), (False, True))
        with self.assertRaises(PartnerError):
            MockPartner().block(Employer("big"), 10_001)


class Ledger(unittest.TestCase):
    def test_tamper_found_at_exact_row(self):
        book = k.Khata()
        for day in range(1, 5):
            book.add({"day": day, "wage": 350})
        anchor = book.head
        self.assertIsNone(book.verify(anchor))
        book.rows[2]["entry"]["wage"] = 100
        self.assertEqual(book.verify(anchor), 2)

    def test_full_rewrite_caught_by_anchor(self):
        book, forged = k.Khata(), k.Khata()
        book.add({"day": 1, "wage": 350})
        forged.add({"day": 1, "wage": 100})
        self.assertEqual(forged.verify(book.head), 1)

    def test_missed_checkin_counts(self):
        self.assertTrue(k.day_counts_as_worked(False, False))

    def test_payday(self):
        self.assertEqual(k.payday(9000, "less", upi_credit=8000), k.SHORT)
        self.assertEqual(k.payday(9000, "full"), k.UNKNOWN)
        self.assertEqual(k.payday(9000, "full", upi_credit=9000), k.FULL)
        self.assertEqual(k.payday(9000, "less", employer_entry=9000), k.DISPUTED)
        self.assertEqual(k.payday(9000, "not_yet"), k.UNPAID)


if __name__ == "__main__":
    unittest.main()
