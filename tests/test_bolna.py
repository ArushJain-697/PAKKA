import io
import json
import os
import tempfile
import time
import unittest
import urllib.error
import uuid
from unittest.mock import patch

from pakka.call import bolna, live


AGENT = "8e24663e-33e2-4a24-bd51-f26a7d3868b1"
WORDS = "It is not a fee. You must send 1800 to reserve the seat before coming."
FINDING = {"kind": "advance_payment", "quote": WORDS,
           "detail": "The worker must send money before joining, despite the no-fee ad."}
REVIEW = {"answers": [{"topic": "joining", "quote": WORDS}], "findings": [FINDING]}
ENV = {"PAKKA_VOICE_PROVIDER": "bolna", "BOLNA_API_KEY": "private-bolna-test-key",
       "BOLNA_AGENT_ID": AGENT, "SARVAM_API_KEY": "private-sarvam-test-key", "PAKKA_CALL_CODE": ""}


def session():
    return {"run_id": str(uuid.uuid4()), "agent_id": AGENT, "sip_username": "one-call-only",
            "sip_password": "short-lived-test-password", "sip_domain": "voice.bolna.ai",
            "wss_url": "wss://voice.bolna.ai/ws", "sip_register": True, "expires_in": 120,
            "ice_servers": []}


class BolnaCalls(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.store = live.Calls(folder.name + "/calls.sqlite3")
        self.clock = time.time() + 10
        env = patch.dict(os.environ, ENV)
        env.start()
        self.addCleanup(env.stop)
        self.session = session()
        self.mint = patch.object(bolna, "mint", return_value=self.session).start()
        self.fetch = patch.object(bolna, "execution", side_effect=lambda call: {
            "id": call["execution_id"], "agent_id": AGENT, "status": "completed",
            "conversation_duration": 21, "transcript": "assistant: Must the worker pay before joining?\nuser: " + WORDS}).start()
        self.review = patch.object(bolna, "review", return_value=REVIEW).start()
        self.addCleanup(patch.stopall)

    def start(self, **extra):
        return self.store.start({"job": "Packing, 14000, free room, no fee", "applicant": "suraj",
                                 "consent": True, **extra})["id"]

    def refresh(self, call_id):
        self.clock += 3
        with patch.object(live.time, "time", return_value=self.clock):
            return self.store.refresh(call_id)

    def test_default_provider_needs_bolna_and_sarvam_but_not_openai(self):
        with patch.dict(os.environ, {"OPENAI_API_KEY": ""}):
            self.assertTrue(live.availability()["ready"])
            self.assertTrue(self.start())
        with patch.dict(os.environ, {"SARVAM_API_KEY": ""}):
            self.assertEqual(live.availability()["missing"], ["SARVAM_API_KEY"])
            with self.assertRaises(live.VoiceUnavailable):
                self.start()
        self.assertEqual(self.mint.call_count, 1)

    def test_private_credentials_and_session_password_are_not_saved(self):
        call_id = self.start()
        reopened = json.dumps(self.store.read(call_id))
        self.assertNotIn("private-bolna", reopened)
        self.assertNotIn("private-sarvam", reopened)
        self.assertNotIn(self.session["sip_password"], reopened)
        self.assertIn(self.session["run_id"], reopened)

    def test_browser_cannot_supply_a_transcript_or_verdict(self):
        call_id = self.start()
        for action in ("transcript", "review", "prepare_review"):
            with self.assertRaisesRegex(ValueError, "server"):
                self.store.command({"id": call_id, "action": action, "review": REVIEW,
                                    "item_id": "fake", "text": WORDS, "role": "recruiter"})
        self.assertIsNone(self.store.read(call_id)["review"])

    def test_pending_provider_record_does_not_clear_job_or_call_model(self):
        call_id = self.start()
        self.fetch.side_effect = None
        self.fetch.return_value = {"status": "in-progress", "transcript": "user: The job is safe"}
        result = self.refresh(call_id)
        self.assertEqual(result["review_state"], "waiting")
        self.assertEqual(result["outcome"]["status"], "incomplete")
        self.assertEqual(result["transcript"], [])
        self.review.assert_not_called()

    def test_provider_record_is_reviewed_once_and_survives_restart(self):
        call_id = self.start()
        saved = self.refresh(call_id)
        self.assertEqual(saved["outcome"]["status"], "hold")
        self.assertEqual(saved["transcript_source"], "bolna")
        self.assertIn(WORDS, saved["brief"]["text"])
        self.assertEqual(len(saved["brief"]["unanswered"]), 3)
        self.assertEqual(self.refresh(call_id), saved)
        self.assertEqual(live.Calls(self.store.path).refresh(call_id), saved)
        self.assertEqual(self.fetch.call_count, 1)
        self.assertEqual(self.review.call_count, 1)

    def test_invalid_review_keeps_transcript_for_retry_without_inventing_findings(self):
        call_id = self.start()
        self.review.return_value = {"answers": [], "findings": [{**FINDING, "quote": "An invented fee"}]}
        with self.assertRaisesRegex(ValueError, "not found"):
            self.refresh(call_id)
        saved = self.store.read(call_id)
        self.assertEqual(saved["review_state"], "failed")
        self.assertTrue(saved["transcript_final"])
        self.assertEqual(saved["outcome"]["status"], "incomplete")
        self.assertEqual(saved["brief"]["unanswered"], [])
        self.assertIn("Finish the review", saved["brief"]["next_steps"][0])
        self.review.return_value = REVIEW
        self.assertEqual(self.refresh(call_id)["outcome"]["status"], "hold")
        self.assertEqual(self.fetch.call_count, 1)

    def test_failed_provider_lookup_keeps_record_and_can_be_retried(self):
        call_id = self.start()
        fetch = self.fetch.side_effect
        self.fetch.side_effect = live.VoiceUnavailable("Not ready")
        with self.assertRaises(live.VoiceUnavailable):
            self.refresh(call_id)
        self.assertEqual(self.store.read(call_id)["outcome"]["status"], "incomplete")
        self.fetch.side_effect = fetch
        self.assertEqual(self.refresh(call_id)["outcome"]["status"], "hold")

    def test_failed_model_attempts_are_bounded(self):
        call_id = self.start()
        self.review.side_effect = live.VoiceUnavailable("Model unavailable")
        for _ in range(3):
            with self.assertRaises(live.VoiceUnavailable):
                self.refresh(call_id)
        with self.assertRaisesRegex(live.VoiceUnavailable, "three attempts"):
            self.refresh(call_id)
        self.assertEqual(self.review.call_count, 3)
        self.assertEqual(self.fetch.call_count, 1)

    def test_in_progress_review_is_not_submitted_twice(self):
        call_id = self.start()
        with self.store._db() as db:
            call = self.store._get(db, call_id)
            call.update(review_started=self.clock, review_state="running")
            self.store._put(db, call)
        self.assertIsNone(self.refresh(call_id)["review"])
        self.fetch.assert_not_called()

    def test_second_call_context_is_only_added_to_review(self):
        first = self.start()
        self.refresh(first)
        self.mint.return_value = session()
        second = self.start(applicant="suman", previous=first)
        self.assertNotIn(WORDS, str(self.mint.call_args))
        self.refresh(second)
        self.assertEqual(self.review.call_args.args[1]["applicant"], "suraj")
        self.assertEqual(self.review.call_args.args[1]["transcript"][1]["text"], WORDS)


class ProviderContracts(unittest.TestCase):
    def test_mint_uses_private_key_and_passes_job_and_applicant_variables(self):
        with patch.dict(os.environ, ENV), patch("urllib.request.urlopen", return_value=io.BytesIO(json.dumps(session()).encode())) as request:
            bolna.mint("suman", "Packing, 14000", str(uuid.uuid4()))
        sent = request.call_args.args[0]
        self.assertEqual(sent.full_url, "https://api.bolna.ai/web-call/session")
        self.assertEqual(sent.get_header("Authorization"), "Bearer private-bolna-test-key")
        body = json.loads(sent.data)
        self.assertEqual(body["agent_id"], AGENT)
        self.assertIn("Suman, a woman", body["user_data"]["pakka_instructions"])
        self.assertIn("Packing, 14000", body["user_data"]["pakka_instructions"])
        self.assertNotIn("api_key", body)

    def test_cannot_review_another_execution_or_agent(self):
        call = {"execution_id": str(uuid.uuid4()), "agent_id": AGENT}
        for result in ({"id": str(uuid.uuid4()), "agent_id": AGENT},
                       {"id": call["execution_id"], "agent_id": str(uuid.uuid4())}):
            with patch.object(bolna, "request_json", return_value=result):
                with self.assertRaisesRegex(live.VoiceUnavailable, "does not belong"):
                    bolna.execution(call)

    def test_transcript_preserves_original_language_and_multiline_turns(self):
        result = bolna.transcript({"transcript": "assistant: कितने पैसे?\nuser: कमरे का किराया है।\nकोई फीस नहीं।\n"})
        self.assertEqual(result[1]["role"], "recruiter")
        self.assertEqual(result[1]["text"], "कमरे का किराया है।\nकोई फीस नहीं।")
        with self.assertRaises(live.VoiceUnavailable):
            bolna.transcript({"transcript": "Unlabelled conversation"})

    def test_empty_or_assistant_only_call_never_calls_model(self):
        with patch.object(bolna, "request_json") as request:
            self.assertEqual(bolna.review({"transcript": [{"role": "pakka", "text": "Hello"}]}), {"answers": [], "findings": []})
        request.assert_not_called()

    def test_review_uses_sarvam_structured_output_and_rejects_truncation(self):
        call = {"job": "Packing", "applicant": "suraj", "transcript": [{"role": "recruiter", "text": WORDS}]}
        result = {"choices": [{"finish_reason": "stop", "message": {"content": json.dumps(REVIEW)}}]}
        with patch.dict(os.environ, ENV), patch("urllib.request.urlopen", return_value=io.BytesIO(json.dumps(result).encode())) as request:
            self.assertEqual(bolna.review(call), REVIEW)
        sent = request.call_args.args[0]
        self.assertEqual(sent.full_url, "https://api.sarvam.ai/v2/chat/completions")
        self.assertEqual(sent.get_header("Authorization"), "Bearer private-sarvam-test-key")
        self.assertEqual(json.loads(sent.data)["response_format"]["type"], "json_schema")
        result["choices"][0]["finish_reason"] = "length"
        with patch.object(bolna, "request_json", return_value=result):
            with self.assertRaises(live.VoiceUnavailable):
                bolna.review(call)

    def test_remote_errors_never_echo_secrets_or_provider_body(self):
        error = urllib.error.HTTPError("https://api.bolna.ai", 401, "private-key", {}, io.BytesIO(b"private-provider-body"))
        with patch("urllib.request.urlopen", side_effect=error):
            with self.assertRaises(live.VoiceUnavailable) as caught:
                bolna.request_json("https://api.bolna.ai", "private-key")
        self.assertNotIn("private-", str(caught.exception))
        error.close()


if __name__ == "__main__":
    unittest.main()
