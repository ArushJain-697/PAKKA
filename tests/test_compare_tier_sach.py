import itertools
import unittest
from dataclasses import replace

from pakka.compare.compare import Evidence, Listing, compare
from pakka.sach.card import Costs, rank, sach_card
from pakka.tier import engine as t

TRANSCRIPT = ("₹12,000 haath mein, PF aur canteen katke. Room free hai, bijli-paani ka ₹1,000. "
              "Pehle teen mahine chhutti nahi.")


def answers(keypress=True, span="₹12,000 haath mein"):
    return {
        "in_hand": Evidence(12000, span, keypress),
        "pre_wage_payment": Evidence(False, "PF aur canteen katke", keypress),
        "festival_leave_days": Evidence(0, "chhutti nahi", keypress),
        "room_charge": Evidence(1000),
    }


class Compare(unittest.TestCase):
    def test_two_contradictions(self):
        r = compare(Listing(14000, room_free=True), answers(), TRANSCRIPT)
        self.assertEqual(len(r.contradictions), 2)
        self.assertEqual(r.unclear, ())

    def test_extraction_needs_evidence(self):
        for bad in (answers(keypress=False), answers(span="not in transcript")):
            r = compare(Listing(12000), bad, TRANSCRIPT)
            self.assertIn("in_hand", r.unclear)
            self.assertLessEqual(t.RANK[t.tier(t.Facts(call_done=True, compare=r, block_live=True,
                                                       share_consent=True))], t.RANK[t.KACHCHA])


def clean_compare():
    return compare(Listing(12000), {**answers(), "room_charge": Evidence(0)}, TRANSCRIPT)


class Tier(unittest.TestCase):
    def setUp(self):
        self.good = t.Facts(call_done=True, compare=clean_compare(), block_live=True, share_consent=True)

    def test_pakka_needs_live_block(self):
        self.assertEqual(t.tier(self.good), t.PAKKA)
        self.assertEqual(t.tier(replace(self.good, block_live=False)), t.JAANCHA)

    def test_revoked_block_is_blocked(self):
        self.assertEqual(t.tier(replace(self.good, block_live=False, block_revoked=True)), t.BAND)

    def test_one_report_holds_two_block(self):
        self.assertEqual(t.tier(replace(self.good, open_reports=1)), t.RUKA)
        self.assertEqual(t.tier(replace(self.good, open_reports=2)), t.BAND)

    def test_second_voter_only_lowers(self):
        flags = ["gate_fee", "call_done", "block_live", "block_revoked", "share_consent", "safety_alert"]
        for values in itertools.product([False, True], repeat=len(flags)):
            f = t.Facts(compare=clean_compare(), **dict(zip(flags, values)))
            self.assertLessEqual(t.RANK[t.tier(replace(f, second_voter_flag=True))], t.RANK[t.tier(f)])

    def test_worker_never_pays_beats_everything(self):
        self.assertEqual(t.tier(replace(self.good, gate_fee=True)), t.BAND)


LUDHIANA = Costs(room=1000, food=3500, local_travel=900, phone=400, trips_home_per_year=3, round_trip_fare=2340)
BAHRAICH = Costs(food=1000, local_travel=500, phone=340)


class Sach(unittest.TestCase):
    def test_worked_example(self):
        l2 = sach_card(12000, LUDHIANA, festivals=[("Chhath", 5, 6)], leave_days=0)
        l3 = sach_card(9000, BAHRAICH, festivals=[("Chhath", 5, 6)], leave_days=10)
        self.assertEqual((l2.keep, l3.keep), (5615, 7160))
        self.assertEqual(l3.keep - l2.keep, 1545)
        self.assertTrue(any("Chhath" in w for w in l2.warnings))
        self.assertFalse(any("Chhath" in w for w in l3.warnings))
        self.assertEqual(rank([("L2", l2, False), ("L3", l3, True)]), ["L3", "L2"])

    def test_negative_keep_is_shown(self):
        self.assertLess(sach_card(1000, LUDHIANA).keep, 0)


if __name__ == "__main__":
    unittest.main()
