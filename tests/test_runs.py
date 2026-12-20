import concurrent.futures
import pathlib
import tempfile
import unittest
import uuid

from pakka.app.runs import MissingRun, Runs, StaleRun
from pakka.app.service import ERRORS


class SavedRuns(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.path = pathlib.Path(self.folder.name) / "runs.sqlite3"
        self.store = Runs(self.path)
        self.id = str(uuid.uuid4())
        self.state = None

    def command(self, action, **args):
        return dict(id=self.id, command_id=str(uuid.uuid4()), revision=self.state["revision"] if self.state else 0,
                    action=action, **args)

    def do(self, action, **args):
        self.state = self.store.command(self.command(action, **args))
        return self.state

    def post(self, pay=13000, message="Helper. No fees.", place="bahraich", room=False):
        return self.do("post", employer="Test Workshop", title="Packing helper", trade="factory", place=place,
                       in_hand=pay, leave_days=0, room_free=room, text=message, consent_record=True)

    def check(self, pay=13000, fee="no", room="0"):
        self.do("start_call")
        answers = {"in_hand": str(pay), "cuts": "none", "pre_wage_payment": fee, "pay_day": "7th, bank transfer",
                   "hours": "8 hours, Sunday off", "festival_leave_days": "0", "position_open": "yes",
                   "room_charge": room, "yearly_fare": "yes"}
        while not self.state["job"]["call"]["done"]:
            call = self.state["job"]["call"]
            if call["readback"]:
                self.do("call_key", key="1")
            else:
                self.do("call_text", text=answers[call["field"]])

    def work(self):
        for action in ("interested", "lock", "accept"):
            self.do(action)
        if "fare" in self.state["actions"]:
            self.do("fare")
        return self.do("work_day")

    def test_runs_start_without_fixture_jobs_and_survive_new_store(self):
        self.post(pay=16900)
        self.do("start_call")
        self.do("call_text", text="16900")
        restored = Runs(self.path).read(self.id)
        self.assertEqual(restored, self.state)
        self.assertEqual(restored["job"]["listed_pay"], 16900)
        self.assertTrue(restored["job"]["call"]["readback"])
        self.assertEqual(len(restored["record"]["entries"]), 1)

    def test_complete_custom_job_amounts_come_from_inputs(self):
        self.post(16900)
        self.check(16900)
        self.assertEqual(self.state["job"]["label"], "Checked")
        self.work()
        self.assertEqual(self.state["money"]["daily"], 650)
        self.assertEqual(self.state["money"]["wages_paid"], 650)
        self.assertEqual(self.state["job"]["block_needed"], 4500)
        self.do("employer_pay", amount=16250, by_upi=True)
        self.assertIsNone(self.state["money"]["salary_paid"])
        self.assertIsNone(self.state["job"]["pay_result"])
        self.assertEqual(len(self.state["record"]["payments"]), 1)
        self.do("worker_pay", answer="full")
        self.assertEqual(self.state["job"]["pay_result"], "FULL")
        self.assertEqual(self.state["money"]["shortfall"], 0)
        self.assertIn("16900", self.state["record"]["sheet"]["text"])
        self.assertEqual(Runs(self.path).read(self.id), self.state)

    def test_short_pay_holds_job_and_saves_followup_question(self):
        self.post()
        self.check()
        self.work()
        self.do("worker_pay", answer="less")
        self.assertIsNone(self.state["job"]["pay_result"])
        self.do("employer_pay", amount=11500, by_upi=True)
        self.assertEqual(self.state["money"]["shortfall"], 1000)
        self.assertEqual(self.state["job"]["label"], "On hold")
        self.assertEqual(self.state["job"]["pay_result"], "SHORT")
        self.do("cause", answer=2, item="uniform")
        self.assertIn("uniform", self.state["record"]["questions"][0])
        self.assertEqual(Runs(self.path).read(self.id), self.state)

    def test_a_fee_blocks_all_next_actions(self):
        self.post(message="Registration fee 500 bhejo.")
        self.assertEqual(self.state["job"]["label"], "Blocked")
        self.assertEqual(self.state["actions"], [])
        for action in ("start_call", "interested", "lock", "accept", "work_day", "review"):
            with self.assertRaises(ERRORS):
                self.do(action)
        self.assertEqual(self.store.read(self.id)["revision"], 1)

    def test_admitted_fee_cannot_be_rewritten_away(self):
        self.post()
        self.check(fee="yes, joining fee 500")
        self.assertEqual(self.state["job"]["label"], "Blocked")
        self.assertNotIn("match_listing", self.state["actions"])
        with self.assertRaises(ERRORS):
            self.do("match_listing")

    def test_changed_pay_blocks_until_the_offer_is_corrected(self):
        self.post(15000)
        self.check(13000)
        self.assertEqual(self.state["job"]["label"], "Blocked")
        with self.assertRaises(ERRORS):
            self.do("lock")
        self.do("match_listing")
        self.assertEqual(self.state["job"]["promised_pay"], 13000)
        self.assertEqual(self.state["job"]["label"], "Checked")

    def test_interstate_fare_precedes_work_and_is_not_a_wage(self):
        self.post(place="ludhiana", room=True)
        self.check()
        for action in ("interested", "lock", "accept"):
            self.do(action)
        with self.assertRaises(ERRORS):
            self.do("work_day")
        self.do("fare")
        self.do("work_day")
        self.assertEqual(self.state["money"]["wages_paid"], 500)
        self.assertEqual(self.state["job"]["fare_paid"], 600)

    def test_cash_is_not_treated_as_a_verified_transfer(self):
        self.post()
        self.check()
        self.work()
        self.do("employer_pay", amount=12500, by_upi=False)
        self.do("worker_pay", answer="full")
        self.assertEqual(self.state["job"]["pay_result"], "UNKNOWN")
        self.assertIsNone(self.state["money"]["shortfall"])
        self.assertEqual(self.state["money"]["salary_paid"], 0)

    def test_retry_and_concurrent_requests_record_a_day_only_once(self):
        self.post()
        self.check()
        self.work()
        command = self.command("work_day")
        with concurrent.futures.ThreadPoolExecutor(2) as pool:
            results = list(pool.map(self.store.command, [command, command]))
        self.assertEqual(results[0], results[1])
        self.assertEqual(len(results[0]["job"]["days"]), 2)
        self.assertEqual(results[0]["money"]["wages_paid"], 1000)
        self.assertEqual(len(results[0]["record"]["payments"]), 2)
        changed = {**command, "action": "employer_pay", "amount": 1000, "by_upi": True}
        with self.assertRaises(ValueError):
            self.store.command(changed)

    def test_stale_or_refused_actions_do_not_commit(self):
        self.post()
        stale = self.command("start_call")
        self.do("start_call")
        with self.assertRaises(StaleRun):
            self.store.command(stale)
        with self.assertRaises(ERRORS):
            self.do("lock")
        self.assertEqual(self.store.read(self.id), self.state)

    def test_retrying_salary_does_not_create_a_second_transfer(self):
        self.post()
        self.check()
        self.work()
        command = self.command("employer_pay", amount=12500, by_upi=True)
        self.state = self.store.command(command)
        self.assertEqual(self.store.command(command), self.state)
        self.do("worker_pay", answer="full")
        payments = self.state["record"]["payments"]
        self.assertEqual([p["amount"] for p in payments if p["kind"] == "salary"], [12500])

    def test_runs_are_independent(self):
        first = self.post(13000)
        self.id, self.state = str(uuid.uuid4()), None
        second = self.post(9000)
        self.assertNotEqual(first["id"], second["id"])
        self.assertEqual(self.store.read(first["id"])["job"]["listed_pay"], 13000)
        self.assertEqual(self.store.read(second["id"])["job"]["listed_pay"], 9000)

    def test_bad_and_unknown_identifiers_fail_cleanly(self):
        for value in (None, [], "../../file", "x" * 36):
            with self.assertRaises(ValueError):
                self.store.read(value)
        with self.assertRaises(MissingRun):
            self.store.read(str(uuid.uuid4()))


if __name__ == "__main__":
    unittest.main()
