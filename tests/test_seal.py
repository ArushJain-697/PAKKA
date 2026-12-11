import unittest

from pakka.promise import seal as s

PROMISE = {"listing": "L", "employer": "Demo", "title": "Wiring helper", "in_hand": 9000, "room_charge": None,
           "leave_days": 10, "fee": False, "daily_wage": 350, "block": 2100}


class Seal(unittest.TestCase):
    def test_same_promise_same_seal_regardless_of_key_order(self):
        a = s.seal(PROMISE)
        b = s.seal(dict(reversed(list(PROMISE.items()))))
        self.assertEqual((a.digest, a.code), (b.digest, b.code))

    def test_any_changed_field_changes_the_seal(self):
        base = s.seal(PROMISE)
        for key, value in (("in_hand", 8999), ("leave_days", 9), ("fee", True), ("room_charge", 0),
                           ("employer", "Demo "), ("daily_wage", 351)):
            self.assertNotEqual(s.seal({**PROMISE, key: value}).digest, base.digest, key)

    def test_code_shape_and_matching(self):
        sealed = s.seal(PROMISE)
        self.assertRegex(sealed.code, r"^[A-Z2-7]{4}-[A-Z2-7]{4}-[A-Z2-7]{4}$")
        self.assertTrue(s.code_matches(sealed.code.lower().replace("-", " "), PROMISE))
        self.assertFalse(s.code_matches(sealed.code, {**PROMISE, "in_hand": 7000}))

    def test_differences_name_what_moved(self):
        sealed = s.seal(PROMISE)
        self.assertTrue(sealed.matches(PROMISE))
        moved = sealed.differences({**PROMISE, "in_hand": 7000, "room_charge": 1000})
        self.assertEqual(moved, [("Pay in hand", 9000, 7000), ("Room charge", None, 1000)])

    def test_missing_field_counts_as_a_difference(self):
        trimmed = {k: v for k, v in PROMISE.items() if k != "leave_days"}
        self.assertEqual(s.seal(PROMISE).differences(trimmed), [("Festival leave days", 10, None)])

    def test_seal_is_read_only_and_rejects_floats_and_objects(self):
        sealed = s.seal(PROMISE)
        with self.assertRaises(Exception):
            sealed.digest = "x"
        sealed.as_dict()["in_hand"] = 1
        self.assertEqual(sealed.get("in_hand"), 9000)
        for bad in (1.5, [1], {"a": 1}, object()):
            with self.assertRaises(ValueError):
                s.seal({"in_hand": bad})

    def test_bool_is_not_confused_with_a_number(self):
        self.assertNotEqual(s.seal({"fee": False}).digest, s.seal({"fee": 0}).digest)


if __name__ == "__main__":
    unittest.main()
