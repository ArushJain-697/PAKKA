"""Local provider fixtures for UI tests, never imported by the application."""
import json
import os
import pathlib
import sys
import tempfile
from unittest.mock import patch

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from tests.test_bolna import AGENT, ENV, FINDING, WORDS, session
from pakka.call.live import VoiceUnavailable


executions = {}
failures = set()


def provider(url, key, body=None, provider="Bolna"):
    if url.endswith("/web-call/session"):
        minted = session()
        executions[minted["run_id"]] = {"variables": body["user_data"], "polls": 0}
        return minted
    if "/executions/" in url:
        run_id = url.rsplit("/", 1)[1]
        stored = executions[run_id]
        stored["polls"] += 1
        prompt = stored["variables"]["pakka_instructions"]
        words = "I do not want to talk. Goodbye." if "[REFUSE]" in prompt else WORDS
        status = "in-progress" if "[WAIT]" in prompt and stored["polls"] < 2 else "completed"
        return {"id": run_id, "agent_id": AGENT, "status": status, "conversation_duration": 22,
                "transcript": "assistant: Must the worker pay before joining?\nuser: " + words}
    if url.endswith("/chat/completions"):
        data = json.loads(body["messages"][-1]["content"])
        job = data["advertised_job"]
        if "[RETRY]" in job and job not in failures:
            failures.add(job)
            raise VoiceUnavailable("The review service is unavailable in this test. Try reviewing the saved call again.")
        review = {"answers": [], "findings": []} if "[REFUSE]" in job else {
            "answers": [{"topic": "joining", "quote": WORDS}], "findings": [FINDING]}
        return {"choices": [{"finish_reason": "stop", "message": {"content": json.dumps(review)}}]}
    raise AssertionError("Unexpected provider request: " + url)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        os.environ.update(ENV)
        os.environ["PAKKA_CALL_CODE"] = "judge-only"
        os.environ["PAKKA_DEMO_DB"] = folder + "/fixture.sqlite3"
        from ui.server import Server

        with patch("pakka.call.bolna.request_json", side_effect=provider):
            print("Bolna fixture ready", flush=True)
            Server(8767).serve_forever()
