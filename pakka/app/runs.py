"""Saved, isolated demo runs. Replay is safe only with the simulated payment partner."""
import json
import pathlib
import sqlite3
import uuid
from contextlib import contextmanager

from .service import Service, WORKER, WORKING_DAYS
from ..lock.mock_partner import Worker
from ..placement.machine import Refused
from ..tier import engine as t

MAX_DEMO_PAY = 40000  # Six days plus travel must fit the simulated ₹10,000 reserve.


class MissingRun(ValueError):
    pass


class StaleRun(ValueError):
    pass


def identifier(value):
    if not isinstance(value, str) or len(value) != 36:
        raise ValueError("invalid saved-run identifier")
    return str(uuid.UUID(value))


def text(data, key, limit=300):
    value = data.get(key)
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError(f"{key.replace('_', ' ')} is needed (up to {limit} characters)")
    return value.strip()


def number(data, key, low, high):
    value = data.get(key)
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"{key.replace('_', ' ')} must be a whole number from {low} to {high}")
    return value


def available(app):
    if not app.info:
        return ["post"]
    job = app.employer_view()["jobs"][0]
    call = app.calls.get(job["id"])
    state = app.platform.listings[job["id"]]
    if job["pay_result"]:
        return [] if job["cause_done"] or job["pay_result"] == "FULL" else ["cause"]
    if job["fee"] or state.fee_admitted:
        return []
    if call and not call.done:
        return ["call_key"] if call.awaiting_readback else ["call_text"]
    if job["contradictions"]:
        return ["match_listing", "start_call"]
    if not job["checked"] or job["unclear"]:
        return ["start_call"]
    if job["tier"] in (t.BAND, t.RUKA):
        return []
    if not job["applied"]:
        return ["interested"]
    if not job["locked"]:
        return ["lock"]
    if not job["accepted"]:
        return ["accept"]
    if job["interstate"] and not job["fare_paid"]:
        return ["fare"]
    actions = []
    if not job["employer_filed"] and not job["worker_filed"]:
        if len(app._my_days(job["id"])) < WORKING_DAYS:
            actions.append("work_day")
    if job["working"]:
        if not job["employer_filed"]:
            actions.append("employer_pay")
        if not job["worker_filed"]:
            actions.append("worker_pay")
    return actions


def apply(app, data):
    action = data.get("action")
    if not isinstance(action, str) or action not in available(app):
        raise Refused("that action is not available for this job yet; refresh to see its current state")
    if action == "post":
        return app.post(text(data, "employer", 40), text(data, "title", 40), text(data, "trade", 20),
                        text(data, "place", 20), number(data, "in_hand", 1000, MAX_DEMO_PAY),
                        number(data, "leave_days", 0, 60), data.get("room_free") is True,
                        text(data, "text"), data.get("consent_record") is True)
    listing = next(iter(app.info))
    if action == "call_text":
        return app.call_reply(listing, text=text(data, "text"))
    if action == "call_key":
        key = text(data, "key", 1)
        if key not in ("1", "2"):
            raise ValueError("confirm the answer or say it again")
        return app.call_reply(listing, key=key)
    if action == "work_day":
        return app.work_day(listing, True, False)
    if action == "employer_pay":
        return app.employer_pay_entry(listing, number(data, "amount", 0, 200000), data.get("by_upi") is True)
    if action == "worker_pay":
        return app.worker_pay_answer(listing, text(data, "answer", 10))
    if action == "cause":
        return app.cause(listing, number(data, "answer", 1, 7), str(data.get("item", ""))[:30])
    return getattr(app, action)(listing)


def view(app, run_id, revision, saved_at):
    job = app.employer_view()["jobs"][0]
    listing = job["id"]
    call = app.calls.get(listing)
    state = app.platform.listings[listing]
    actions = available(app)
    job["days"] = app._my_days(listing)
    if call and not call.done:
        job["call"].update(field=call.current.field, question=call.current.en,
                           answered=len(call.answers), total=len(call.questions))
    if job["pay_result"]:
        phase = "result"
    elif job["working"]:
        phase = "pay"
    elif job["accepted"]:
        phase = "work"
    elif job["checked"] and not job["contradictions"] and not job["unclear"]:
        phase = "agree"
    else:
        phase = "check"
    paid = app._lock_paid(listing)
    salary = app.partner.credited(Worker(WORKER), f"{listing}:{WORKER}:salary")
    mandate = app.platform.mandate(listing)
    complete = bool(job["pay_result"])
    payday = app.paydays.get(listing, {})
    rows = app.platform.book.rows
    return {
        "id": run_id, "revision": revision, "saved_at": saved_at, "phase": phase, "actions": actions,
        "job": job, "worker": WORKER,
        "money": {"daily": state.daily_wage, "days_per_month": WORKING_DAYS, "wages_paid": paid,
                  "remaining_salary": max(0, job["promised_pay"] - paid),
                  "reserved": mandate.remaining if mandate else 0,
                  "salary_paid": salary if complete else None,
                  "employer_entry": payday.get("employer") if complete else None,
                  "by_upi": payday.get("by_upi") if complete else None,
                  "shortfall": max(0, job["promised_pay"] - paid - salary)
                  if complete and payday.get("by_upi") else None},
        "record": {"entries": rows, "intact": app.platform.book.verify() is None,
                   "events": [app._event(r["entry"]) for r in rows if r["entry"]["event"] != "seal"],
                   "payments": [p for p in app.board_view()["flows"] if complete or p["kind"] != "salary"],
                   "questions": app.platform.questions.for_trade(job["trade"]),
                   "sheet": app.sheet(listing) if job["accepted"] else None},
        "simulation": {"payments": True, "calls": "typed answers", "accounts": "no sign-in"},
    }


class Runs:
    def __init__(self, path):
        self.path = pathlib.Path(path)

    @contextmanager
    def connection(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self.path, timeout=10)
        connection.row_factory = sqlite3.Row
        try:
            connection.execute("""CREATE TABLE IF NOT EXISTS commands (
                run_id TEXT NOT NULL, revision INTEGER NOT NULL, command_id TEXT NOT NULL,
                payload TEXT NOT NULL, saved_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
                PRIMARY KEY (run_id, revision), UNIQUE (run_id, command_id))""")
            yield connection
        finally:
            connection.close()

    def _restore(self, connection, run_id):
        rows = connection.execute("SELECT * FROM commands WHERE run_id = ? ORDER BY revision", (run_id,)).fetchall()
        app = Service(seeded=False)
        for row in rows:
            apply(app, json.loads(row["payload"]))
        return app, rows

    def read(self, run_id):
        run_id = identifier(run_id)
        with self.connection() as connection:
            app, rows = self._restore(connection, run_id)
            if not rows:
                raise MissingRun("this saved job was not found on this server")
            return view(app, run_id, len(rows), rows[-1]["saved_at"])

    def command(self, data):
        run_id, command_id = identifier(data.get("id")), identifier(data.get("command_id"))
        revision = number(data, "revision", 0, 256)
        payload = json.dumps({k: v for k, v in data.items() if k not in ("id", "command_id", "revision")},
                             sort_keys=True, ensure_ascii=False)
        with self.connection() as connection, connection:
            connection.execute("BEGIN IMMEDIATE")
            app, rows = self._restore(connection, run_id)
            prior = next((r for r in rows if r["command_id"] == command_id), None)
            if prior:
                if prior["payload"] != payload:
                    raise ValueError("this saved action has different details; refresh before trying again")
                return view(app, run_id, len(rows), rows[-1]["saved_at"])
            if revision != len(rows):
                raise StaleRun("this job changed in another tab; refresh before continuing")
            if len(rows) >= 256:
                raise Refused("this run has reached its saved-action limit; start another job")
            apply(app, json.loads(payload))
            connection.execute("INSERT INTO commands (run_id, revision, command_id, payload) VALUES (?, ?, ?, ?)",
                               (run_id, revision + 1, command_id, payload))
            saved = connection.execute("SELECT saved_at FROM commands WHERE run_id = ? AND revision = ?",
                                       (run_id, revision + 1)).fetchone()[0]
            return view(app, run_id, revision + 1, saved)
