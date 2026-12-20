"""Assisted job checks, human follow-up and worker reports in a separate saved record."""
import base64
import json
import os
import secrets
import sqlite3
import threading
import time
import uuid
from contextlib import contextmanager
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from pakka.call import bolna, outreach
from pakka.call.live import CallMissing, VoiceAccess, VoiceUnavailable, identifier, text
from .runs import StaleRun


STATUSES = {"needs_followup": "Needs follow-up", "checking": "Being checked", "completed": "Review completed"}
REPORT_FIELDS = {"room": "Accommodation", "deductions": "Deductions", "documents": "Original documents", "pay": "Wages"}


def today_in_india():
    return datetime.now(timezone(timedelta(hours=5, minutes=30))).date()


def authorize(code, public=False):
    expected = os.environ.get("PAKKA_DESK_CODE", "").strip()
    if public and not expected:
        raise VoiceAccess("The host must set a helper access code before sharing worker records.")
    if expected and (not isinstance(code, str) or not secrets.compare_digest(expected.encode(), code.encode())):
        raise VoiceAccess("Enter the helper access code. The recruiter demo code does not open worker records.")


def optional(value, label, limit=160):
    return "" if value in (None, "") else text(value, label, limit)


def day(value, label, required=True):
    if not value and not required:
        return ""
    try:
        parsed = date.fromisoformat(value)
        if not 2020 <= parsed.year <= 2100:
            raise ValueError()
        return parsed.isoformat()
    except (ValueError, TypeError):
        raise ValueError(f"Enter a valid {label} date.") from None


class Support:
    def __init__(self, path, calls):
        self.path, self.calls = str(path), calls
        self._locks = [threading.Lock() for _ in range(32)]
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with self.db() as db:
            db.execute("CREATE TABLE IF NOT EXISTS worker_cases (id TEXT PRIMARY KEY, updated REAL NOT NULL, data TEXT NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS worker_messages (call_id TEXT NOT NULL, language TEXT NOT NULL, data TEXT NOT NULL, audio BLOB, PRIMARY KEY(call_id, language))")
            db.execute("CREATE TABLE IF NOT EXISTS worker_commands (case_id TEXT NOT NULL, command_id TEXT NOT NULL, payload TEXT NOT NULL, PRIMARY KEY(case_id, command_id))")
            db.execute("CREATE TABLE IF NOT EXISTS worker_invitations (token TEXT PRIMARY KEY, case_id TEXT NOT NULL UNIQUE)")

    @contextmanager
    def db(self):
        db = sqlite3.connect(self.path, timeout=10)
        try:
            with db:
                yield db
        finally:
            db.close()

    def _get(self, db, case_id):
        row = db.execute("SELECT data FROM worker_cases WHERE id=?", (identifier(case_id),)).fetchone()
        if not row:
            raise CallMissing("This worker record was not found.")
        return json.loads(row[0])

    def _save(self, db, case):
        case["updated"] = time.time()
        case["revision"] += 1
        db.execute("UPDATE worker_cases SET updated=?, data=? WHERE id=?", (case["updated"], json.dumps(case, ensure_ascii=False), case["id"]))

    def _event(self, case, kind, note):
        case["history"].append({"at": time.time(), "kind": kind, "note": note})

    def read(self, case_id):
        with self.db() as db:
            case = self._get(db, case_id)
        case["call_records"] = [self.calls.read(call_id) for call_id in case["calls"]]
        case["status_label"] = STATUSES[case["status"]]
        case["due_tasks"] = [task for task in case["tasks"] if not task["completed"] and task["due"] <= today_in_india().isoformat()]
        return case

    def list(self):
        with self.db() as db:
            rows = db.execute("SELECT data FROM worker_cases ORDER BY updated DESC LIMIT 200").fetchall()
        cases = [json.loads(row[0]) for row in rows]
        return [{key: case[key] for key in ("id", "worker", "helper", "status", "next_action", "due", "updated", "language")}
                | {"status_label": STATUSES[case["status"]],
                   "due_tasks": [task for task in case["tasks"] if not task["completed"] and task["due"] <= today_in_india().isoformat()]}
                for case in cases]

    def create(self, data):
        case_id = identifier(data.get("id"))
        if data.get("consent") is not True:
            raise ValueError("Ask for permission to save this offer and the follow-up notes.")
        if data.get("language") not in outreach.LANGUAGES:
            raise ValueError("Choose the worker's preferred message language.")
        role = data.get("helper_role")
        if role not in ("placement", "csc", "volunteer", "other"):
            raise ValueError("Choose how you are helping the worker.")
        entered = {"worker": text(data.get("worker"), "worker name or alias", 80),
                   "helper": text(data.get("helper"), "helper name", 80), "helper_role": role,
                   "language": data["language"], "home": optional(data.get("home"), "home district"),
                   "destination": optional(data.get("destination"), "job location"),
                   "job": text(data.get("job"), "job offer", 1000),
                   "phone": outreach.phone(data.get("phone", ""), optional=True),
                   "ncs_claimed": data.get("ncs_claimed") is True, "consent": True,
                   "followup_consent": data.get("followup_consent") is True}
        now = time.time()
        case = {"id": case_id, **entered, "created": now, "updated": now, "revision": 0,
                "status": "needs_followup", "next_action": "Check the offer with the recruiter.", "due": "",
                "calls": [], "checks": [], "history": [], "reports": [], "tasks": [], "callbacks": [],
                "joined_on": "", "payday": "", "demo": True, "initial": entered}
        self._event(case, "intake", "Permission recorded by " + entered["helper"] + ".")
        with self.db() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT data FROM worker_cases WHERE id=?", (case_id,)).fetchone()
            if row:
                if json.loads(row[0])["initial"] != entered:
                    raise StaleRun("That saved request contains different details. Open it before making changes.")
            else:
                db.execute("INSERT INTO worker_cases VALUES (?, ?, ?)", (case_id, now, json.dumps(case, ensure_ascii=False)))
        return self.read(case_id)

    def start_call(self, data, public=False):
        case = self.read(data.get("case_id"))
        request = {**data, "job": case["job"]}
        started = self.calls.start(request, public)
        with self.db() as db:
            db.execute("BEGIN IMMEDIATE")
            case = self._get(db, case["id"])
            case["calls"].append(started["id"])
            case["status"] = "needs_followup"
            case["next_action"] = "Read the call review and follow up on unanswered questions."
            self._event(case, "call", "Started a recruiter roleplay. Call: " + started["id"])
            self._save(db, case)
        return started

    def invitation(self, case_id):
        with self.db() as db:
            db.execute("BEGIN IMMEDIATE")
            self._get(db, case_id)
            db.execute("INSERT OR IGNORE INTO worker_invitations VALUES (?, ?)", (str(uuid.uuid4()), case_id))
            token = db.execute("SELECT token FROM worker_invitations WHERE case_id=?", (case_id,)).fetchone()[0]
        return {"token": token}

    def _invited_case(self, token):
        with self.db() as db:
            row = db.execute("SELECT case_id FROM worker_invitations WHERE token=?", (identifier(token),)).fetchone()
            if not row:
                raise CallMissing("This recruiter invitation was not found.")
            return self._get(db, row[0])

    def invited_offer(self, token):
        return {"job": self._invited_case(token)["job"]}

    def start_invited(self, data, public=False):
        case = self._invited_case(data.get("worker_invite"))
        # This invitation grants a roleplay about the offer, never access to worker records.
        return self.start_call({**data, "case_id": case["id"], "previous": None}, public)

    def command(self, data):
        action = data.get("action")
        if action == "create":
            return self.create(data)
        if action == "read":
            return self.read(data.get("id"))
        if action == "list":
            return {"cases": self.list()}
        if action == "invite":
            return self.invitation(identifier(data.get("id")))
        if action in ("message", "audio", "callback", "callback_status"):
            case_id = identifier(data.get("id"))
            lock = self._locks[int(uuid.UUID(case_id)) % len(self._locks)]
            if not lock.acquire(blocking=False):
                raise StaleRun("This record already has a request in progress. Wait, then refresh.")
            try:
                return getattr(self, action)(data)
            finally:
                lock.release()
        command_id = identifier(data.get("command_id"))
        with self.db() as db:
            db.execute("BEGIN IMMEDIATE")
            case = self._get(db, data.get("id"))
            payload = json.dumps(data, sort_keys=True, ensure_ascii=False)
            prior = db.execute("SELECT payload FROM worker_commands WHERE case_id=? AND command_id=?", (case["id"], command_id)).fetchone()
            if prior:
                if prior[0] != payload:
                    raise StaleRun("That action was already saved with different details. Refresh the record.")
                return self.read(case["id"])
            if data.get("revision") != case["revision"]:
                raise StaleRun("Someone updated this record. Refresh before saving your changes.")
            self._apply(case, action, data)
            self._save(db, case)
            db.execute("INSERT INTO worker_commands VALUES (?, ?, ?)", (case["id"], command_id, payload))
        return self.read(case["id"])

    def _apply(self, case, action, data):
        if action == "plan":
            status = data.get("status")
            if status not in STATUSES:
                raise ValueError("Choose a follow-up status.")
            note = text(data.get("note"), "what you checked or will do next", 1200)
            if status == "completed" and (not case["checks"] or data.get("resolved") is not True):
                raise ValueError("Record an independent check and confirm the open questions were addressed before completing the review.")
            case.update(helper=text(data.get("helper"), "person responsible", 80), status=status,
                        next_action=text(data.get("next_action"), "next action or review conclusion", 400),
                        due=day(data.get("due"), "follow-up", required=False))
            self._event(case, "plan", case["helper"] + ": " + note)
        elif action == "check":
            method = data.get("method")
            if method not in ("employer", "written_offer", "ncs", "other"):
                raise ValueError("Choose how you checked the offer.")
            record = {"at": time.time(), "method": method, "by": text(data.get("by"), "checked by", 80),
                      "note": text(data.get("note"), "what was checked and what remains open", 1200),
                      "reference": optional(data.get("reference"), "reference", 300)}
            case["checks"].append(record)
            self._event(case, "check", "Independent check recorded by " + record["by"] + ".")
        elif action == "schedule":
            if data.get("followup_consent") is not True:
                raise ValueError("Ask the worker's permission before arranging follow-up.")
            joined, payday = day(data.get("joined_on"), "joining"), day(data.get("payday"), "first payday")
            if payday < joined:
                raise ValueError("First payday must be on or after joining.")
            case.update(joined_on=joined, payday=payday, followup_consent=True)
            completed = {task["kind"]: task["completed"] for task in case["tasks"]}
            case["tasks"] = [{"kind": "joining", "due": (date.fromisoformat(joined) + timedelta(days=3)).isoformat(),
                              "completed": completed.get("joining", False)},
                             {"kind": "payday", "due": payday, "completed": completed.get("payday", False)}]
            self._event(case, "schedule", "Joining and first-payday follow-ups scheduled for the helper; no calls sent.")
        elif action == "report":
            if data.get("consent") is not True:
                raise ValueError("Confirm the worker agrees to save these answers.")
            stage = data.get("stage")
            if stage not in ("joining", "payday"):
                raise ValueError("Choose joining or first payday.")
            observed = day(data.get("observed_on"), "conversation")
            if observed > today_in_india().isoformat():
                raise ValueError("A worker conversation cannot be dated in the future.")
            if case["joined_on"] and observed < case["joined_on"]:
                raise ValueError("A post-joining conversation cannot be dated before joining.")
            answers, concerns = {}, []
            for field, label in REPORT_FIELDS.items():
                value = data.get(field, {})
                if not isinstance(value, dict) or value.get("status") not in ("as_promised", "concern", "unknown"):
                    raise ValueError("Choose an answer for " + label.lower() + ".")
                quote = optional(value.get("quote"), label.lower() + " answer", 600)
                if value["status"] != "unknown" and not quote:
                    raise ValueError("Keep the worker's actual words about " + label.lower() + ".")
                answers[field] = {"status": value["status"], "quote": quote}
                if value["status"] == "concern":
                    concerns.append(label)
            report = {"id": str(uuid.uuid4()), "at": time.time(), "observed_on": observed, "stage": stage,
                      "by": text(data.get("by"), "recorded by", 80), "answers": answers,
                      "source": "Worker report recorded by helper; not independently verified"}
            case["reports"].append(report)
            for task in case["tasks"]:
                if task["kind"] == stage:
                    task["completed"] = True
            if concerns or any(answer["status"] == "unknown" for answer in answers.values()):
                case["status"] = "needs_followup"
                case["next_action"] = "Follow up on the worker's report: " + (", ".join(concerns) if concerns else "unanswered questions") + "."
            self._event(case, "worker_report", "Saved a " + stage + " conversation recorded by " + report["by"] + ".")
        elif action == "contact":
            number = outreach.phone(data.get("phone", ""), optional=True)
            if data.get("consent") is not True:
                raise ValueError("Ask permission before saving a callback number.")
            case["phone"] = number
            case["followup_consent"] = data.get("followup_consent") is True
            self._event(case, "contact", "Callback details and follow-up permission updated.")
        else:
            raise ValueError("Unknown worker-record action.")

    def _message_record(self, data):
        case = self.read(data.get("id"))
        call_id = data.get("call_id") or (case["calls"][-1] if case["calls"] else None)
        if call_id not in case["calls"]:
            raise ValueError("Complete a recruiter call from this worker record first.")
        call = next(call for call in case["call_records"] if call["id"] == call_id)
        return case, call

    def message(self, data):
        case, call = self._message_record(data)
        language = case["language"]
        with self.db() as db:
            row = db.execute("SELECT data FROM worker_messages WHERE call_id=? AND language=?", (call["id"], language)).fetchone()
        if row:
            return json.loads(row[0])
        parts = outreach.worker_message(call)
        message = {"call_id": call["id"], "language": language, "original": "\n\n".join(parts),
                   "text": outreach.translate(parts, language), "created": time.time(),
                   "notice": "Machine translation of the call review. Check the wording with someone who speaks this language."}
        with self.db() as db:
            db.execute("INSERT OR IGNORE INTO worker_messages VALUES (?, ?, ?, NULL)",
                       (call["id"], language, json.dumps(message, ensure_ascii=False)))
        return message

    def audio(self, data):
        message = self.message(data)
        with self.db() as db:
            row = db.execute("SELECT audio FROM worker_messages WHERE call_id=? AND language=?", (message["call_id"], message["language"])).fetchone()
        audio = row[0]
        if audio is None:
            audio = outreach.speech(message["text"], message["language"])
            with self.db() as db:
                db.execute("UPDATE worker_messages SET audio=? WHERE call_id=? AND language=?", (audio, message["call_id"], message["language"]))
        return {**message, "audio": base64.b64encode(audio).decode(), "mime": "audio/mpeg"}

    def callback(self, data):
        case, call = self._message_record(data)
        if not case["followup_consent"] or data.get("consent") is not True or data.get("checked_message") is not True:
            raise ValueError("Confirm the recipient requested this callback and you checked the message before dialling.")
        outreach.phone(case["phone"])
        if data.get("phone") != case["phone"] or data.get("call_id") != call["id"]:
            raise StaleRun("The phone number or selected message changed. Refresh and confirm them before dialling.")
        if not outreach.readiness()["phone_ready"]:
            raise VoiceUnavailable("Phone calling is not configured. Add the Bolna worker agent and key first.")
        command_id = identifier(data.get("command_id"))
        with self.db() as db:
            row = db.execute("SELECT data FROM worker_messages WHERE call_id=? AND language=?", (call["id"], case["language"])).fetchone()
        if not row:
            raise ValueError("Prepare and check the worker message before requesting a callback.")
        message = json.loads(row[0])
        now = time.time()
        with self.db() as db:
            db.execute("BEGIN IMMEDIATE")
            case = self._get(db, case["id"])
            if case["phone"] != data["phone"] or not case["followup_consent"]:
                raise StaleRun("Callback details changed. Refresh and ask for permission again.")
            if any(item["id"] == command_id for item in case["callbacks"]):
                return self.read(case["id"])
            if any(item["status"] not in bolna.TERMINAL for item in case["callbacks"]):
                raise ValueError("A callback is already pending or its outcome is unknown. Check Bolna before starting another.")
            rows = db.execute("SELECT data FROM worker_cases WHERE updated>?", (now - 86400,)).fetchall()
            recent = [item for row in rows for item in json.loads(row[0])["callbacks"] if item["created"] > now - 3600]
            if len(recent) >= 10 or any(item.get("phone") == case["phone"] and item["created"] > now - 300 for item in recent):
                raise VoiceUnavailable("Callback limit reached. Wait before requesting another phone call.")
            item = {"id": command_id, "created": now, "phone": case["phone"], "call_id": call["id"],
                    "status": "requesting", "consent": True, "message": message["text"], "transcript": []}
            case["callbacks"].append(item)
            self._event(case, "callback", "Requested a phone callback with the recipient's permission.")
            self._save(db, case)
        try:
            result = outreach.callback(case, message["text"])
        except Exception:
            with self.db() as db:
                db.execute("BEGIN IMMEDIATE")
                case = self._get(db, case["id"])
                next(item for item in case["callbacks"] if item["id"] == command_id)["status"] = "unknown"
                self._save(db, case)
            raise VoiceUnavailable("The callback request could not be confirmed. Check Bolna's call log before retrying; it may have been accepted.") from None
        with self.db() as db:
            db.execute("BEGIN IMMEDIATE")
            case = self._get(db, case["id"])
            next(item for item in case["callbacks"] if item["id"] == command_id).update(result)
            self._save(db, case)
        return self.read(case["id"])

    def callback_status(self, data):
        case = self.read(data.get("id"))
        callback_id = identifier(data.get("callback_id"))
        item = next((item for item in case["callbacks"] if item["id"] == callback_id), None)
        if not item or not item.get("execution_id"):
            raise ValueError("No confirmed phone call to refresh. Check the Bolna call log if its outcome is unknown.")
        if item["status"] in bolna.TERMINAL:
            return case
        if time.time() - item.get("checked_at", 0) < 3:
            return case
        result = bolna.execution(item)
        status = result.get("status")
        if not isinstance(status, str) or len(status) > 80:
            raise VoiceUnavailable("The phone-call status was unreadable. Try again later.")
        turns = bolna.transcript(result) if status in bolna.TERMINAL else []
        for turn in turns:
            if turn["role"] == "recruiter":
                turn["role"] = "worker"
        with self.db() as db:
            db.execute("BEGIN IMMEDIATE")
            case = self._get(db, case["id"])
            saved = next(item for item in case["callbacks"] if item["id"] == callback_id)
            saved.update(status=status, checked_at=time.time(), transcript=turns)
            self._save(db, case)
        return self.read(case["id"])
