import json
import io
import os
import tempfile
import unittest
import urllib.error
from unittest.mock import patch

from pakka.call import live


class LiveCalls(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.store = live.Calls(self.folder.name + "/calls.sqlite3")
        self.env = patch.dict(os.environ, {"PAKKA_VOICE_PROVIDER": "openai", "OPENAI_API_KEY": "test-only-key", "PAKKA_CALL_CODE": ""})
        self.env.start()
        self.addCleanup(self.env.stop)
        self.connect = patch.object(live, "connect", return_value="v=0\r\nanswer").start()
        self.addCleanup(patch.stopall)

    def start(self, **overrides):
        return self.store.start({"applicant": "suraj", "job": "Packing, 14000, free room, no fee",
                                 "sdp": "v=0\r\noffer", "consent": True, **overrides})["id"]

    def said(self, call_id, words, role="recruiter", item="turn1"):
        return self.store.command({"id": call_id, "action": "transcript", "item_id": item,
                                   "role": role, "text": words})

    def review(self, call_id, findings=None, answers=None):
        return self.store.command({"id": call_id, "action": "review",
                                   "review": {"findings": findings or [], "answers": answers or []}})

    def test_no_key_never_makes_a_provider_request(self):
        with patch.dict(os.environ, {"PAKKA_VOICE_PROVIDER": "openai", "OPENAI_API_KEY": ""}):
            self.assertFalse(live.availability()["ready"])
            with self.assertRaises(live.VoiceUnavailable):
                self.start()
        self.connect.assert_not_called()

    def test_public_call_requires_access_code_and_consent(self):
        self.assertFalse(live.availability(public=True)["ready"])
        with patch.dict(os.environ, {"PAKKA_CALL_CODE": "judge-only"}):
            with self.assertRaises(live.VoiceAccess):
                self.start(code="wrong")
            with self.assertRaises(ValueError):
                self.start(code="judge-only", consent=False)
            self.assertTrue(self.start(code="judge-only"))
        self.assertEqual(self.connect.call_count, 1)

    def test_unexpected_condition_is_saved_with_its_real_quote(self):
        call_id = self.start()
        words = "Not a fee. You must send 1800 to reserve the seat before coming."
        self.said(call_id, words)
        result = self.review(call_id, [{"kind": "advance_payment", "quote": words,
                                        "detail": "A required seat deposit puts the worker's money at risk before joining."}])
        self.assertEqual(result["outcome"]["status"], "hold")
        reopened = live.Calls(self.store.path).read(call_id)
        self.assertEqual(reopened, result)
        self.assertEqual(reopened["review"]["findings"][0]["quote"], words)

    def test_invented_quote_and_assistant_words_cannot_support_finding(self):
        call_id = self.start()
        self.said(call_id, "Please send 1500 first.", role="pakka")
        for quote in ("Please send 1500 first.", "You must pay a deposit."):
            with self.assertRaisesRegex(ValueError, "not found"):
                self.review(call_id, [{"kind": "advance_payment", "quote": quote, "detail": "Pay first."}])
        self.assertIsNone(self.store.read(call_id)["review"])

    def test_clean_replies_never_certify_a_recruiter(self):
        call_id = self.start()
        phrases = ("The job is available.", "14000 in hand.", "No room or other deduction.", "No fee or originals kept.")
        for index, phrase in enumerate(phrases):
            self.said(call_id, phrase, item=f"item{index}")
        result = self.review(call_id, answers=[{"topic": topic, "quote": quote} for topic, quote in zip(live.TOPICS, phrases)])
        self.assertEqual(result["outcome"]["status"], "unverified")
        self.assertIn("do not verify", result["outcome"]["message"])

    def test_refusal_and_hangup_stay_incomplete(self):
        call_id = self.start()
        self.said(call_id, "I don't want to talk.")
        result = self.store.command({"id": call_id, "action": "end"})
        self.assertEqual(result["outcome"]["status"], "incomplete")
        result = self.review(call_id)
        self.assertEqual(result["outcome"]["status"], "incomplete")
        with self.assertRaises(ValueError):
            self.said(call_id, "Made up after ending", item="later")

    def test_duplicate_speech_is_idempotent_but_edits_are_rejected(self):
        call_id = self.start()
        self.said(call_id, "No fee.")
        self.said(call_id, "No fee.")
        self.assertEqual(len(self.store.read(call_id)["transcript"]), 1)
        with self.assertRaises(ValueError):
            self.said(call_id, "Pay me 1000.")

    def test_delayed_transcription_keeps_conversation_order(self):
        call_id = self.start()
        self.store.command({"id": call_id, "action": "transcript", "item_id": "assistant",
                            "role": "pakka", "text": "Does the worker pay first?", "order": 1})
        saved = self.store.command({"id": call_id, "action": "transcript", "item_id": "recruiter",
                                   "role": "recruiter", "text": "There is a deposit.", "order": 0})
        self.assertEqual([t["id"] for t in saved["transcript"]], ["recruiter", "assistant"])

    def test_separate_applicants_have_separate_records_and_context(self):
        first, second = self.start(), self.start(applicant="suman")
        self.said(first, "Pay 2000.")
        self.assertEqual(self.store.read(second)["transcript"], [])
        context = self.connect.call_args.args[1]["instructions"]
        self.assertIn("Suman, a woman", context)
        self.assertNotIn("Pay 2000", context)

    def test_failed_connect_does_not_create_a_fake_live_call(self):
        self.connect.side_effect = live.VoiceUnavailable("No quota")
        with self.assertRaises(live.VoiceUnavailable):
            self.start()
        with self.store._db() as db:
            record = json.loads(db.execute("SELECT data FROM voice_calls").fetchone()[0])
        self.assertEqual(record["state"], "failed")
        self.assertIsNone(record["review"])

    def test_cross_applicant_review_needs_both_actual_quotes(self):
        first = self.start()
        self.said(first, "Men get 16000 in hand.")
        self.store.command({"id": first, "action": "end"})
        second = self.start(applicant="suman", previous=first)
        self.said(second, "Women get 14000 in hand.")
        self.assertNotIn("Men get 16000", self.connect.call_args.args[1]["instructions"])
        request = self.store.command({"id": second, "action": "prepare_review"})
        self.assertIn("Men get 16000", json.dumps(request))
        finding = {"kind": "unequal_terms", "quote": "Women get 14000 in hand.",
                   "earlier_quote": "Men get 20000 in hand.", "detail": "The two applicants were offered different pay."}
        with self.assertRaisesRegex(ValueError, "earlier quote"):
            self.review(second, [finding])
        finding["earlier_quote"] = "Men get 16000 in hand."
        result = self.review(second, [finding])
        self.assertEqual(result["outcome"]["status"], "hold")
        self.assertEqual(result["review"]["findings"][0]["earlier_applicant"], "suraj")

    def test_different_jobs_cannot_be_compared(self):
        first = self.start()
        self.store.command({"id": first, "action": "end"})
        with self.assertRaises(ValueError):
            self.start(applicant="suman", previous=first, job="A different job")

    def test_provider_calls_are_limited_before_connect(self):
        for _ in range(4):
            self.start()
        with self.assertRaisesRegex(live.VoiceUnavailable, "call limit"):
            self.start()
        self.assertEqual(self.connect.call_count, 4)

    def test_review_uses_saved_words_not_ad_as_answer(self):
        call_id = self.start()
        self.said(call_id, "My answer is not the ad.")
        request = self.store.command({"id": call_id, "action": "prepare_review"})["event"]
        self.assertEqual(request["response"]["tool_choice"]["name"], "save_call_review")
        self.assertEqual(request["response"]["conversation"], "none")
        self.assertIn("My answer is not the ad.", json.dumps(request))
        self.assertNotIn("test-only-key", json.dumps(request))


class VoiceProvider(unittest.TestCase):
    def test_offer_is_exchanged_on_server_without_returning_the_key(self):
        with patch.dict(os.environ, {"PAKKA_VOICE_PROVIDER": "openai", "OPENAI_API_KEY": "private-test-key"}), patch("urllib.request.urlopen", return_value=io.BytesIO(b"v=0\r\nanswer")) as request:
            answer = live.connect("v=0\r\noffer", {"type": "realtime", "model": "test-model"})
        sent = request.call_args.args[0]
        self.assertEqual(sent.full_url, "https://api.openai.com/v1/realtime/calls")
        self.assertEqual(sent.get_header("Authorization"), "Bearer private-test-key")
        self.assertIn(b'name="sdp"', sent.data)
        self.assertIn(b'name="session"', sent.data)
        self.assertNotIn("private-test-key", answer)

    def test_provider_errors_do_not_expose_response_body_or_key(self):
        error = urllib.error.HTTPError("https://api.openai.com/v1/realtime/calls", 401,
                                      "private-test-key", {}, io.BytesIO(b"sensitive response"))
        with patch.dict(os.environ, {"PAKKA_VOICE_PROVIDER": "openai", "OPENAI_API_KEY": "private-test-key"}), patch("urllib.request.urlopen", side_effect=error):
            with self.assertRaises(live.VoiceUnavailable) as caught:
                live.connect("v=0", {})
        self.assertNotIn("private-test-key", str(caught.exception))
        self.assertNotIn("sensitive response", str(caught.exception))
        error.close()


if __name__ == "__main__":
    unittest.main()
