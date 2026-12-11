import contextlib
import copy
import io
import json
import pathlib
import random
import tempfile
import unittest

from pakka.compare.compare import Result
from pakka.khata import ledger, merkle, receipt
from pakka.lock.mock_partner import MockPartner
from pakka.placement.machine import Platform

CLEAN = Result((), (), False, False)


def worked_platform(days=4):
    p = Platform(MockPartner())
    p.post("L", "emp", "Wiring helper, 9000 mahina. Koi fees nahi.", 350)
    p.call_completed("L", CLEAN)
    p.apply("L", "ravi", 22)
    p.block("L")
    p.share_consent("L", "ravi")
    for day in range(1, days + 1):
        p.day_worked("L", "ravi", day, True)
    return p


class Merkle(unittest.TestCase):
    def test_every_leaf_of_every_size_verifies(self):
        for size in range(1, 41):
            leaves = [merkle.leaf(bytes([i])) for i in range(size)]
            top = merkle.root(leaves)
            for i in range(size):
                self.assertTrue(merkle.verify(leaves[i], i, size, merkle.path(i, leaves), top), (size, i))

    def test_wrong_leaf_index_size_or_proof_fails(self):
        leaves = [merkle.leaf(bytes([i])) for i in range(9)]
        top, proof = merkle.root(leaves), merkle.path(4, leaves)
        self.assertFalse(merkle.verify(leaves[5], 4, 9, proof, top))
        self.assertFalse(merkle.verify(leaves[4], 3, 9, proof, top))
        # The size is bound by the published (size, root) pair, so a proof for 9 leaves fails under the root of 10.
        bigger = leaves + [merkle.leaf(b"extra")]
        self.assertFalse(merkle.verify(leaves[4], 4, 10, proof, merkle.root(bigger)))
        self.assertFalse(merkle.verify(leaves[4], 4, 9, proof[:-1], top))
        self.assertFalse(merkle.verify(leaves[4], 4, 9, proof + [proof[0]], top))
        self.assertFalse(merkle.verify(leaves[4], 9, 9, proof, top))

    def test_leaf_and_node_hashes_are_separated(self):
        a, b = merkle.leaf(b"a"), merkle.leaf(b"b")
        self.assertNotEqual(merkle.node(a, b), merkle.leaf(a + b))

    def test_root_changes_when_any_row_changes_or_is_dropped(self):
        p = worked_platform()
        before = merkle.ledger_root(p.book)
        self.assertNotEqual(merkle.ledger_root(p.book, len(p.book.rows) - 1), before)
        p.book.rows[2]["hash"] = "0" * 64
        self.assertNotEqual(merkle.ledger_root(p.book), before)


class Receipt(unittest.TestCase):
    def setUp(self):
        self.p = worked_platform()
        self.days = [i for i, r in enumerate(self.p.book.rows) if r["entry"]["event"] == "day"]
        self.size = len(self.p.book.rows)
        self.root = merkle.ledger_root(self.p.book).hex()
        self.rec = receipt.build(self.p.book, self.days, sizes=[self.size])

    def test_digest_matches_the_ledger(self):
        rng = random.Random(3)
        for _ in range(200):
            entry = {"n": rng.randrange(10 ** 6), "t": "नमस्ते ₹", "x": [rng.random() < 0.5, None]}
            prev = "%064x" % rng.getrandbits(256)
            self.assertEqual(receipt._digest(entry, prev), ledger._digest(entry, prev))

    def test_receipt_verifies_against_a_published_anchor(self):
        result = receipt.check(self.rec, {(self.size, self.root)})
        self.assertEqual(result["problems"], [])
        self.assertEqual(receipt.verdict(result), "VERIFIED")

    def test_without_an_anchor_it_never_claims_a_pass(self):
        result = receipt.check(self.rec)
        self.assertEqual(result["problems"], [])
        self.assertEqual(receipt.verdict(result), "CONSISTENT, NOT ANCHORED")

    def test_a_forged_whole_ledger_is_not_anchored(self):
        forged = worked_platform(days=5)
        rec = receipt.build(forged.book, self.days, sizes=[len(forged.book.rows)])
        self.assertEqual(receipt.check(rec, {(self.size, self.root)})["anchored"], 0)

    def test_editing_an_entry_fails(self):
        bad = copy.deepcopy(self.rec)
        bad["rows"][0]["entry"]["paid"] = 9999
        self.assertEqual(receipt.verdict(receipt.check(bad, {(self.size, self.root)})), "FAILED")

    def test_wrong_proof_root_index_or_duplicates_fail(self):
        for change in (lambda r: r["rows"][0].update(root="0" * 64),
                       lambda r: r["rows"][0]["proof"].reverse(),
                       lambda r: r["rows"][0].update(index=r["rows"][0]["index"] + 1),
                       lambda r: r["rows"][0]["proof"].append("00" * 32),
                       lambda r: r["rows"].append(copy.deepcopy(r["rows"][0]))):
            bad = copy.deepcopy(self.rec)
            change(bad)
            self.assertEqual(receipt.verdict(receipt.check(bad, {(self.size, self.root)})), "FAILED")

    def test_garbage_never_crashes(self):
        for junk in (None, [], {}, {"format": receipt.FORMAT}, {"format": receipt.FORMAT, "rows": [1]},
                     {"format": receipt.FORMAT, "rows": [{}]},
                     {"format": receipt.FORMAT, "rows": [{"index": "a", "size": 1}]},
                     {"format": receipt.FORMAT, "rows": [{"index": 0, "size": 1, "entry": 5, "prev": 7,
                                                           "hash": "x", "proof": "zz", "root": 3}]}):
            self.assertEqual(receipt.verdict(receipt.check(junk)), "FAILED" if junk != {"format": receipt.FORMAT}
                             else "FAILED")

    def test_old_receipt_still_checks_under_the_earlier_anchor(self):
        early = max(self.days)
        rec = receipt.build(self.p.book, self.days, sizes=[early + 1])
        early_root = merkle.ledger_root(self.p.book, early + 1).hex()
        self.p.day_worked("L", "ravi", 5, True)
        self.assertEqual(receipt.verdict(receipt.check(rec, {(early + 1, early_root)})), "VERIFIED")

    def test_command_line_exit_codes(self):
        with tempfile.TemporaryDirectory() as folder, contextlib.redirect_stdout(io.StringIO()):
            folder = pathlib.Path(folder)
            (folder / "r.json").write_text(json.dumps(self.rec), encoding="utf-8")
            (folder / "a.txt").write_text(f"3 {self.size} {self.root}\n7 2 {'0' * 64}\n1 abc\n", encoding="utf-8")
            self.assertEqual(receipt.main([str(folder / "r.json"), str(folder / "a.txt")]), 0)
            self.assertEqual(receipt.main([str(folder / "r.json")]), 2)
            self.rec["rows"][0]["entry"]["day"] = 99
            (folder / "r.json").write_text(json.dumps(self.rec), encoding="utf-8")
            self.assertEqual(receipt.main([str(folder / "r.json"), str(folder / "a.txt")]), 1)


if __name__ == "__main__":
    unittest.main()
