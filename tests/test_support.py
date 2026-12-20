import base64
import json
import os
import tempfile
import unittest
import uuid
from datetime import timedelta
from unittest.mock import patch

from pakka.app.support import Support, authorize, today_in_india
from pakka.app.runs import StaleRun
from pakka.call import outreach
from pakka.call.live import Calls, VoiceAccess, VoiceUnavailable


AGENT = str(uuid.uuid4())
ENV = {"PAKKA_VOICE_PROVIDER": "bolna", "BOLNA_API_KEY": "test-bolna-secret",
       "BOLNA_AGENT_ID": AGENT, "BOLNA_WORKER_AGENT_ID": str(uuid.uuid4()),
       "SARVAM_API_KEY": "test-sarvam-secret", "BOLNA_FROM_NUMBER": "", "PAKKA_CALL_CODE": "", "PAKKA_DESK_CODE": ""}
WORDS = "Send 731 rupees before joining. It is refundable."


class WorkerSupport(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.env = patch.dict(os.environ, ENV)
        self.env.start()
        self.calls = Calls(self.folder.name + "/support.sqlite3")
        self.support = Support(self.calls.path, self.calls)
        self.case = self.support.create(self.intake())

    def tearDown(self):
        self.env.stop()
        self.folder.cleanup()

    def intake(self, **changes):
        return {"id": str(uuid.uuid4()), "worker": "Test worker", "helper": "Test helper", "helper_role": "placement",
                "language": "en-IN", "home": "Test home", "destination": "Test destination", "job": "Packing, 14000 rupees, free room, no fees.",
                "phone": "9876543210", "ncs_claimed": True, "consent": True, "followup_consent": True, **changes}

    def command(self, action, **data):
        command = {"action": action, "id": self.case["id"], "revision": self.case["revision"], "command_id": str(uuid.uuid4()), **data}
        self.case = self.support.command(command)
        return self.case

    def call(self, review=True, finding=True):
        run_id = str(uuid.uuid4())
        with patch("pakka.call.bolna.mint", return_value={"run_id": run_id, "agent_id": AGENT}):
            result = self.support.start_call({"case_id": self.case["id"], "applicant": "suman", "consent": True, "job": "tampered job"})
        with self.calls._db() as db:
            call = self.calls._get(db, result["id"])
            call.update(state="ended", transcript_final=True, transcript=[{"role": "recruiter", "text": WORDS, "id": "t1", "order": 0}])
            if review:
                self.calls._save_review(db, call, {"answers": [{"topic": "joining", "quote": WORDS}], "findings": [{"kind": "advance_payment", "quote": WORDS, "detail": "The worker is asked to pay before joining."}] if finding else []})
            self.calls._put(db, call)
        self.case = self.support.read(self.case["id"])
        return result["id"]

    def message(self):
        return self.support.command({"action": "message", "id": self.case["id"]})

    def callback_data(self):
        return {"action": "callback", "id": self.case["id"], "call_id": self.case["calls"][-1], "phone": self.case["phone"],
                "command_id": str(uuid.uuid4()), "consent": True, "checked_message": True}

    def test_intake_is_durable_idempotent_and_requires_consent(self):
        payload = self.intake()
        created = self.support.create(payload)
        again = Support(self.calls.path, self.calls).create(payload)
        self.assertEqual(created, again)
        self.assertEqual(created["phone"], "+919876543210")
        with self.assertRaises(StaleRun):
            self.support.create({**payload, "job": "different offer"})
        with self.assertRaises(ValueError):
            self.support.create(self.intake(consent=False))
        self.assertEqual(len(self.support.list()), 2)

    def test_helper_code_is_separate_from_recruiter_code(self):
        with patch.dict(os.environ, {"PAKKA_DESK_CODE": "helper", "PAKKA_CALL_CODE": "judge"}):
            with self.assertRaises(VoiceAccess):
                authorize("judge", public=True)
            authorize("helper", public=True)
        with self.assertRaises(VoiceAccess):
            authorize("", public=True)
        authorize("", public=False)

    def test_invalid_language_and_number_rejected_before_save(self):
        for changes in ({"language": "invented"}, {"phone": "+441234567890"}, {"phone": "123"}):
            with self.assertRaises(ValueError):
                self.support.create(self.intake(**changes))
        self.assertEqual(len(self.support.list()), 1)

    def test_call_uses_saved_offer_and_attaches_to_case(self):
        call_id = self.call()
        self.assertEqual(self.calls.read(call_id)["job"], self.case["job"])
        self.assertNotIn("Test worker", json.dumps(self.calls.read(call_id)))
        self.assertEqual(self.case["status"], "needs_followup")
        self.assertEqual(self.case["call_records"][0]["outcome"]["status"], "hold")

    def test_judge_invitation_exposes_only_offer_and_attaches_call(self):
        token = self.support.command({"action": "invite", "id": self.case["id"]})["token"]
        self.assertEqual(self.support.invited_offer(token), {"job": self.case["job"]})
        with patch("pakka.call.bolna.mint", return_value={"run_id": str(uuid.uuid4()), "agent_id": AGENT}):
            result = self.support.start_invited({"worker_invite": token, "case_id": str(uuid.uuid4()),
                                                 "job": "different offer", "applicant": "suraj", "consent": True})
        saved = self.support.read(self.case["id"])
        self.assertIn(result["id"], saved["calls"])
        self.assertEqual(self.calls.read(result["id"])["job"], self.case["job"])
        self.assertIsNone(self.calls.read(result["id"])["previous"])

    def test_plans_reject_stale_writes_and_do_not_duplicate_on_retry(self):
        data = {"action": "plan", "id": self.case["id"], "command_id": str(uuid.uuid4()), "revision": self.case["revision"],
                "helper": "New helper", "status": "checking", "next_action": "Call the published employer contact", "note": "Original documents still need checking.", "due": today_in_india().isoformat()}
        first = self.support.command(data)
        self.assertEqual(self.support.command(data), first)
        with self.assertRaises(StaleRun):
            self.support.command({**data, "command_id": str(uuid.uuid4())})
        self.assertEqual(first["helper"], "New helper")

    def test_no_completion_without_independent_check_and_resolution(self):
        with self.assertRaises(ValueError):
            self.command("plan", helper="Helper", status="completed", next_action="Finished", note="Recruiter hung up", resolved=True)
        self.command("check", method="ncs", by="Helper", note="Asked helpline about claimed association. Awaiting reply.")
        self.assertEqual(self.case["status"], "needs_followup")
        with self.assertRaises(ValueError):
            self.command("plan", helper="Helper", status="completed", next_action="Finished", note="Still unanswered", resolved=False)
        self.command("plan", helper="Helper", status="completed", next_action="Share the checked written offer", note="Helper recorded an independent check.", resolved=True)
        self.assertEqual(self.case["status_label"], "Review completed")

    def test_schedule_and_worker_report_reopen_a_completed_review(self):
        self.command("check", method="written_offer", by="Helper", note="Read the offer with the worker.")
        self.command("plan", helper="Helper", status="completed", next_action="Ask after joining", note="Pre-joining review complete", resolved=True)
        joined = (today_in_india() - timedelta(days=4)).isoformat()
        self.command("schedule", joined_on=joined, payday=today_in_india().isoformat(), followup_consent=True)
        self.assertEqual(len(self.case["due_tasks"]), 2)
        answers = {key: {"status": "unknown", "quote": ""} for key in ("room", "deductions", "documents", "pay")}
        answers["documents"] = {"status": "concern", "quote": "They kept my original certificate yesterday."}
        self.command("report", stage="joining", observed_on=today_in_india().isoformat(), by="Helper", consent=True, **answers)
        self.assertEqual(self.case["status"], "needs_followup")
        self.assertIn("Original documents", self.case["next_action"])
        self.assertEqual(len(self.case["due_tasks"]), 1)
        self.assertEqual(self.case["reports"][0]["answers"]["documents"], answers["documents"])
        self.assertIn("not independently verified", self.case["reports"][0]["source"])

    def test_report_cannot_invent_an_answer_or_future_conversation(self):
        answers = {key: {"status": "unknown", "quote": ""} for key in ("room", "deductions", "documents", "pay")}
        with self.assertRaises(ValueError):
            self.command("report", stage="joining", observed_on=(today_in_india() + timedelta(days=1)).isoformat(), by="Helper", consent=True, **answers)
        answers["pay"] = {"status": "as_promised", "quote": ""}
        with self.assertRaises(ValueError):
            self.command("report", stage="payday", observed_on=today_in_india().isoformat(), by="Helper", consent=True, **answers)
        self.assertFalse(self.support.read(self.case["id"])["reports"])

    def test_message_keeps_actual_quote_and_uncertainty(self):
        call_id = self.call()
        message = self.message()
        self.assertIn("731", message["text"])
        self.assertIn("not been verified", message["text"])
        self.assertIn("unanswered", message["text"])
        self.assertEqual(message["call_id"], call_id)
        with patch("pakka.call.outreach.translate", side_effect=AssertionError("Should use saved message")):
            self.assertEqual(self.message(), message)

    def test_an_unreviewed_call_cannot_produce_a_worker_message(self):
        self.call(review=False)
        with self.assertRaises(ValueError):
            self.message()
        self.assertEqual(self.support.read(self.case["id"])["call_records"][0]["outcome"]["status"], "incomplete")

    def test_refusal_stays_incomplete_in_spoken_message(self):
        self.call(finding=False)
        message = self.message()
        self.assertIn("not enough information", message["text"])
        self.assertIn("unanswered", message["text"])
        self.assertNotIn("731", message["text"])

    def test_message_must_belong_to_case(self):
        call_id = self.call()
        other = self.support.create(self.intake())
        with self.assertRaises(ValueError):
            self.support.command({"action": "message", "id": other["id"], "call_id": call_id})

    def test_audio_is_cached_and_failures_do_not_erase_message(self):
        self.call()
        with patch("pakka.call.outreach.speech", side_effect=VoiceUnavailable("Unavailable")):
            with self.assertRaises(VoiceUnavailable):
                self.support.command({"action": "audio", "id": self.case["id"]})
        self.assertIn(WORDS, self.message()["text"])
        with patch("pakka.call.outreach.speech", return_value=b"ID3" + b"0" * 100) as speech:
            first = self.support.command({"action": "audio", "id": self.case["id"]})
            second = self.support.command({"action": "audio", "id": self.case["id"]})
        self.assertEqual(first, second)
        self.assertEqual(speech.call_count, 1)
        self.assertEqual(base64.b64decode(first["audio"]), b"ID3" + b"0" * 100)

    def test_callback_requires_checked_message_consent_and_current_number(self):
        self.call()
        data = self.callback_data()
        with patch("pakka.call.outreach.callback") as dial:
            for changes in ({"consent": False}, {"checked_message": False}, {"phone": "+919000000000"}, {}):
                with self.assertRaises((ValueError, StaleRun)):
                    self.support.command({**data, **changes})
            dial.assert_not_called()

    def test_callback_is_idempotent_and_retrieves_provider_transcript(self):
        self.call(); self.message()
        data = self.callback_data()
        execution_id = str(uuid.uuid4())
        with patch("pakka.call.outreach.callback", return_value={"execution_id": execution_id, "agent_id": ENV["BOLNA_WORKER_AGENT_ID"], "status": "queued"}) as dial:
            first = self.support.command(data)
            self.assertEqual(self.support.command(data), first)
            self.assertEqual(dial.call_count, 1)
            with self.assertRaises(ValueError):
                self.support.command({**data, "command_id": str(uuid.uuid4())})
        result = {"id": execution_id, "agent_id": ENV["BOLNA_WORKER_AGENT_ID"], "status": "completed", "transcript": "assistant: Is now a private time?\nuser: Yes, I asked for this update."}
        with patch("pakka.call.bolna.request_json", return_value=result):
            saved = self.support.command({"action": "callback_status", "id": self.case["id"], "callback_id": data["command_id"]})
        self.assertEqual(saved["callbacks"][0]["status"], "completed")
        self.assertEqual(saved["callbacks"][0]["transcript"][-1]["role"], "worker")
        self.assertFalse(saved["reports"])

    def test_ambiguous_phone_failure_does_not_automatically_redial(self):
        self.call(); self.message()
        data = self.callback_data()
        with patch("pakka.call.outreach.callback", side_effect=VoiceUnavailable("network timeout")) as dial:
            with self.assertRaises(VoiceUnavailable):
                self.support.command(data)
            saved = self.support.command(data)
            self.assertEqual(saved["callbacks"][0]["status"], "unknown")
            self.assertEqual(dial.call_count, 1)
            with self.assertRaises(ValueError):
                self.support.command({**data, "command_id": str(uuid.uuid4())})

    def test_phone_provider_contract_uses_separate_agent_and_language(self):
        execution_id = str(uuid.uuid4())
        with patch("pakka.call.bolna.request_json", return_value={"execution_id": execution_id, "status": "queued"}) as request:
            result = outreach.callback({**self.case, "language": "ta-IN"}, "A reviewed message")
        args = request.call_args.args
        self.assertEqual(args[0], "https://api.bolna.ai/call")
        self.assertEqual(args[2]["agent_id"], ENV["BOLNA_WORKER_AGENT_ID"])
        self.assertEqual(args[2]["agent_data"], {"language": "ta"})
        self.assertNotIn("retry_config", args[2])
        self.assertNotIn("bypass_call_guardrails", args[2])
        self.assertIn("voicemail", args[2]["user_data"]["pakka_instructions"])
        self.assertEqual(result["execution_id"], execution_id)

    def test_sarvam_contract_preserves_language_and_rejects_bad_audio(self):
        with patch("pakka.call.bolna.request_json", return_value={"translated_text": "पहले जाँच करें।"}) as request:
            self.assertEqual(outreach.translate(["Check first."], "hi-IN"), "पहले जाँच करें।")
            self.assertEqual(request.call_args.args[2]["target_language_code"], "hi-IN")
            self.assertTrue(request.call_args.kwargs["subscription"])
        with patch("pakka.call.bolna.request_json", return_value={"audios": [base64.b64encode(b"not mp3 content that is long").decode()]}):
            with self.assertRaises(VoiceUnavailable):
                outreach.speech("Test", "hi-IN")

    def test_long_quote_translation_stays_inside_provider_input_limit(self):
        quote = "certificate " * 100
        with patch("pakka.call.bolna.request_json", side_effect=lambda url, key, body, **kwargs: {"translated_text": body["input"]}) as request:
            translated = outreach.translate(["Update", quote, "The job is not verified."], "hi-IN")
        self.assertIn("not verified", translated)
        self.assertTrue(all(len(call.args[2]["input"]) <= 1000 for call in request.call_args_list))


if __name__ == "__main__":
    unittest.main()
