import unittest

from pakka.app.service import ERRORS, Service


def answer_call(app, listing, said):
    app.start_call(listing)
    while not app.calls[listing].done:
        call = app.calls[listing]
        if call.prompt().startswith("You said"):
            app.call_reply(listing, key="1")
        else:
            app.call_reply(listing, text=said.get(call.current.field, "nahi"))


LUDHIANA = {"in_hand": "12000 haath mein", "cuts": "PF aur canteen", "pre_wage_payment": "nahi",
            "festival_leave_days": "chhutti nahi", "room_charge": "1000", "pay_day": "7", "hours": "10",
            "position_open": "haan"}


def job(app, listing):
    return next(j for j in app.employer_view()["jobs"] if j["id"] == listing)


class Journey(unittest.TestCase):
    def test_whole_spine_through_the_screens(self):
        app = Service()
        answer_call(app, "ludhiana", LUDHIANA)
        self.assertEqual(job(app, "ludhiana")["label"], "Blocked")
        app.match_listing("ludhiana")
        self.assertEqual(job(app, "ludhiana")["label"], "Checked")
        app.interested("ludhiana")
        app.lock("ludhiana")
        app.accept("ludhiana")
        self.assertEqual(job(app, "ludhiana")["label"], "Locked")
        with self.assertRaises(ERRORS):
            app.work_day("ludhiana", True, False)
        app.fare("ludhiana")
        app.work_day("ludhiana", True, False)
        app.worker_pay_answer("ludhiana", "less")
        self.assertIsNone(job(app, "ludhiana")["pay_result"])
        app.employer_pay_entry("ludhiana", 11000, True)
        self.assertEqual(job(app, "ludhiana")["pay_result"], "SHORT")
        self.assertEqual(job(app, "ludhiana")["label"], "On hold")
        # Every rupee on the board names who sent it, the payday transfer included.
        self.assertEqual({f["from"] for f in app.board_view()["flows"]}, {job(app, "ludhiana")["employer"]})
        app.cause("ludhiana", 2, "uniform")
        app.start_call("knitwear")
        self.assertIn("uniform", app.calls["knitwear"].questions[-1].en)
        sheet = app.sheet("ludhiana")["text"]
        self.assertIn("bank shows ₹11000", sheet)
        self.assertIn("Still due, from the records above: ₹538", sheet)
        self.assertTrue(app.desk_view()["held"])
        app.review("ludhiana", False)
        self.assertNotEqual(job(app, "ludhiana")["label"], "On hold")
        self.assertTrue(app.board_view()["ledger"]["intact"])

    def test_workers_never_see_blocked_listings(self):
        names = [j["employer"] for j in Service().worker_view()["jobs"]]
        self.assertNotIn("QuickKart Staffing", names)

    def test_fee_listing_cannot_be_called_or_reviewed(self):
        app = Service()
        for action in (lambda: app.start_call("quickkart"), lambda: app.review("quickkart", False),
                       lambda: app.interested("quickkart")):
            with self.assertRaises(ERRORS):
                action()

    def test_post_screens_the_text(self):
        app = Service()
        listing = app.post("Test Dhaba", "Helper", "dhaba", "bahraich", 8000, 5, False,
                           "Helper chahiye. Registration fees 500 bhejo.", True)
        self.assertEqual(job(app, listing)["label"], "Blocked")


if __name__ == "__main__":
    unittest.main()
