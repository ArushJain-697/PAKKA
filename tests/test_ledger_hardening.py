import pathlib
import tempfile
import unittest

from pakka.khata import anchor, complaint, ledger
from pakka.khata.ledger import Khata


def book_with(*entries):
    book = Khata()
    for entry in entries:
        book.add(entry)
    return book


def day(listing, worker, number, paid, disputed=False):
    return {"event": "day", "listing": listing, "worker": worker, "day": number, "paid": paid,
            "disputed": disputed}


class Canonical(unittest.TestCase):
    def test_what_is_stored_is_what_was_hashed(self):
        book = Khata()
        shared = ["a"]
        book.add({"event": "x", "items": shared})
        shared.append("b")
        self.assertIsNone(book.verify())

    def test_rows_that_cannot_round_trip_are_refused(self):
        book = Khata()
        for bad in ({"x": float("nan")}, {"x": float("inf")}, {"x": 1.5}, {1: "a"}, {"x": object()},
                    {"x": {"y": {2, 3}}}, {"x": "\ud800"}):
            with self.assertRaises(ValueError, msg=repr(bad)):
                book.add(bad)
        self.assertEqual(book.rows, [])

    def test_tuples_become_lists(self):
        book = Khata()
        book.add({"event": "x", "pair": (1, 2)})
        self.assertEqual(book.rows[0]["entry"]["pair"], [1, 2])
        self.assertIsNone(book.verify())

    def test_break_in_the_first_row_is_zero_not_nothing(self):
        book = book_with({"event": "a"}, {"event": "b"})
        book.rows[0]["entry"]["event"] = "z"
        self.assertEqual(book.verify(), 0)
        self.assertIsNotNone(book.verify())

    def test_damaged_row_shapes_report_a_break_not_a_crash(self):
        book = book_with({"event": "a"})
        book.rows[0]["entry"] = {1: "a"}
        self.assertEqual(book.verify(), 0)
        book.rows[0] = {"nothing": 1}
        self.assertEqual(book.verify(), 0)


class Payday(unittest.TestCase):
    def test_typed_amounts_must_be_whole_rupees(self):
        for bad in (-1, 1.5, True, "100", float("nan")):
            with self.assertRaises(ValueError, msg=repr(bad)):
                ledger.payday(1000, "full", upi_credit=bad)
        with self.assertRaises(ValueError):
            ledger.payday(0, "full")

    def test_cash_with_no_record_is_unknown_not_fine(self):
        self.assertEqual(ledger.payday(1000, None), ledger.UNKNOWN)
        self.assertEqual(ledger.payday(1000, "full"), ledger.UNKNOWN)

    def test_employer_entry_alone_cannot_make_it_full(self):
        self.assertEqual(ledger.payday(1000, "less", employer_entry=1000), ledger.DISPUTED)
        self.assertEqual(ledger.payday(1000, "less", employer_entry=400), ledger.SHORT)

    def test_bank_record_against_worker_answer(self):
        self.assertEqual(ledger.payday(1000, "full", upi_credit=1000), ledger.FULL)
        self.assertEqual(ledger.payday(1000, "less", upi_credit=1000), ledger.DISPUTED)
        self.assertEqual(ledger.payday(1000, "full", upi_credit=0), ledger.UNPAID)
        self.assertEqual(ledger.payday(1000, "full", upi_credit=999), ledger.SHORT)


class Anchors(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.path = pathlib.Path(self.folder.name) / "anchors.txt"
        self.addCleanup(self.folder.cleanup)

    def grown(self, rows):
        return book_with(*[{"event": "e", "n": i} for i in range(rows)])

    def test_empty_or_missing_log_is_never_a_pass(self):
        book = self.grown(3)
        self.assertEqual(anchor.check(self.path, book).status, "UNANCHORED")
        self.path.write_text("")
        report = anchor.check(self.path, book)
        self.assertEqual(report.status, "UNANCHORED")
        self.assertFalse(report.ok)

    def test_published_roots_verify_and_later_rows_are_fine(self):
        book = self.grown(3)
        anchor.publish(self.path, 1, book)
        book.add({"event": "e", "n": 3})
        anchor.publish(self.path, 2, book)
        book.add({"event": "e", "n": 4})
        report = anchor.check(self.path, book)
        self.assertTrue(report.ok)
        self.assertEqual(report.latest_size, 4)

    def test_rewrite_of_published_history_is_caught(self):
        book = self.grown(4)
        anchor.publish(self.path, 1, book)
        book.rows[1]["entry"]["n"] = 99
        self.assertEqual(anchor.check(self.path, book).status, "BROKEN")

    def test_full_rewrite_with_a_valid_chain_is_caught(self):
        real = self.grown(4)
        anchor.publish(self.path, 1, real)
        forged = book_with(*[{"event": "e", "n": i * 2} for i in range(4)])
        report = anchor.check(self.path, forged)
        self.assertEqual(report.status, "BROKEN")
        self.assertTrue(any("no longer match" in p for p in report.problems))

    def test_truncation_is_caught(self):
        book = self.grown(5)
        anchor.publish(self.path, 1, book)
        del book.rows[3:]
        self.assertEqual(anchor.check(self.path, book).status, "BROKEN")

    def test_malformed_and_backwards_lines_are_problems(self):
        book = self.grown(2)
        for text in ("garbage\n", "1 2 xyz\n", "1 2 " + "0" * 63 + "\n", "1 2 " + "A" * 64 + "\n",
                     "5 3 " + "0" * 64 + "\n2 4 " + "0" * 64 + "\n"):
            self.path.write_text(text)
            self.assertEqual(anchor.check(self.path, book).status, "BROKEN", msg=text)

    def test_one_log_cannot_publish_two_roots_for_the_same_size(self):
        book = self.grown(2)
        log = anchor.AnchorLog(self.path)
        self.assertTrue(log.publish(1, book))
        self.assertFalse(log.publish(2, book))
        book.rows[0]["entry"]["n"] = 7
        book.rows[0]["hash"] = "0" * 64
        with self.assertRaises(ValueError):
            log.publish(3, book)

    def test_three_field_lines_match_the_receipt_verifier(self):
        from pakka.khata import receipt
        book = self.grown(3)
        anchor.publish(self.path, 1, book)
        anchors = receipt.parse_anchors(self.path.read_text())
        self.assertEqual(len(anchors), 1)


class Sheet(unittest.TestCase):
    def test_replayed_day_counts_once(self):
        book = book_with(day("L", "w", 1, 0), day("L", "w", 1, 0), day("L", "w", 1, 0))
        data = complaint.sheet(book, "L", "w", 400)
        self.assertEqual(data["owed"], 400)
        self.assertEqual(len(data["days"]), 1)

    def test_disputed_day_is_not_billed(self):
        book = book_with(day("L", "w", 1, 0, True), day("L", "w", 2, 0))
        data = complaint.sheet(book, "L", "w", 400)
        self.assertEqual((data["owed"], data["if_upheld"]), (400, 400))
        self.assertIn("due only if a person upholds", complaint.text(data))

    def test_other_workers_days_are_not_mixed_in(self):
        book = book_with(day("L", "w", 1, 400), day("L", "x", 1, 0))
        self.assertEqual(complaint.sheet(book, "L", "w", 400)["owed"], 0)

    def test_negative_or_fractional_amounts_are_refused(self):
        for paid in (-5, 1.5):
            book = Khata()
            book.rows.append({"entry": day("L", "w", 1, paid), "prev": ledger.GENESIS, "hash": "x"})
            with self.assertRaises(ValueError):
                complaint.sheet(book, "L", "w", 400)
        book = book_with({"event": "day", "listing": "L", "worker": "w", "day": 1, "paid": -5, "disputed": False})
        with self.assertRaises(ValueError):
            complaint.sheet(book, "L", "w", 400)

    def test_incomplete_record_is_a_clear_error(self):
        book = book_with({"event": "day", "listing": "L", "worker": "w", "day": 1})
        with self.assertRaises(ValueError):
            complaint.sheet(book, "L", "w", 400)

    def test_lock_wages_count_toward_a_short_payday(self):
        book = book_with(day("L", "w", 1, 400),
                         {"event": "payday", "listing": "L", "worker": "w", "promised": 10000,
                          "credited": 9000, "result": "SHORT"})
        data = complaint.sheet(book, "L", "w", 400)
        self.assertEqual(data["owed"], 600)

    def test_short_with_no_bank_record_is_a_claim_not_a_total(self):
        book = book_with({"event": "payday", "listing": "L", "worker": "w", "promised": 10000,
                          "credited": None, "result": "SHORT", "employer_entry": 4000})
        data = complaint.sheet(book, "L", "w", 400)
        self.assertIsNone(data["owed"])
        self.assertEqual(data["claimed"], 6000)
        text = complaint.text(data)
        self.assertIn("not a verified figure", text)
        self.assertNotIn("Still due, from the records", text)

    def test_unknown_result_gives_no_amount(self):
        book = book_with({"event": "payday", "listing": "L", "worker": "w", "promised": 10000,
                          "credited": None, "result": "UNKNOWN"})
        text = complaint.text(complaint.sheet(book, "L", "w", 400))
        self.assertIn("not known from these records", text)

    def test_sheet_refuses_a_ledger_that_fails_its_anchors(self):
        with tempfile.TemporaryDirectory() as folder:
            path = pathlib.Path(folder) / "a.txt"
            book = book_with(day("L", "w", 1, 0), day("L", "w", 2, 0))
            anchor.publish(path, 1, book)
            forged = book_with(day("L", "w", 1, 400), day("L", "w", 2, 400))
            with self.assertRaises(ValueError):
                complaint.sheet(forged, "L", "w", 400, anchors=anchor.AnchorLog(path))
            data = complaint.sheet(book, "L", "w", 400, anchors=anchor.AnchorLog(path))
            self.assertIn("anchored: the first 2", data["anchor"])

    def test_sheet_carries_a_receipt_that_verifies(self):
        from pakka.khata import receipt
        book = book_with(day("L", "w", 1, 0), day("L", "w", 2, 0))
        data = complaint.sheet(book, "L", "w", 400)
        self.assertTrue(receipt.check(data["receipt"], [])["rows"])


if __name__ == "__main__":
    unittest.main()
