"""Provider simulation for the helper desk's browser checks. Never loaded by the app."""
import base64
import os
import pathlib
import sys
import tempfile
import uuid
from unittest.mock import patch

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from tests.bolna_fixture import provider as recruiter_provider
from tests.test_bolna import ENV

WORKER_AGENT = str(uuid.uuid4())
phone_calls = {}


def provider(url, key, body=None, provider="Bolna", **kwargs):
    if url.endswith("/translate"):
        return {"translated_text": "परीक्षण अनुवाद: " + body["input"]}
    if url.endswith("/text-to-speech"):
        return {"audios": [base64.b64encode(b"ID3" + b"0" * 100).decode()]}
    if url.endswith("/call"):
        execution_id = str(uuid.uuid4())
        phone_calls[execution_id] = body
        return {"execution_id": execution_id, "status": "queued"}
    if "/executions/" in url and url.rsplit("/", 1)[-1] in phone_calls:
        execution_id = url.rsplit("/", 1)[-1]
        return {"id": execution_id, "agent_id": WORKER_AGENT, "status": "completed",
                "transcript": "assistant: Is this a private time to hear your job-check update?\nuser: Yes, I requested this test call.\nassistant: The job still needs a person's check."}
    return recruiter_provider(url, key, body, provider)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        os.environ.update(ENV)
        os.environ.update(PAKKA_CALL_CODE="judge-only", PAKKA_DESK_CODE="helper-only", BOLNA_WORKER_AGENT_ID=WORKER_AGENT,
                          BOLNA_FROM_NUMBER="", PAKKA_DEMO_DB=folder + "/fixture.sqlite3")
        from ui.server import Server
        with patch("pakka.call.bolna.request_json", side_effect=provider):
            print("Support fixture ready", flush=True)
            Server(8768).serve_forever()
