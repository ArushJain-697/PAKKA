"""Local HTTP fixture for browser checks. Never contacts a voice provider."""
import os
import pathlib
import sys
import tempfile
from unittest.mock import patch

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

with tempfile.TemporaryDirectory() as folder:
    os.environ["PAKKA_DEMO_DB"] = folder + "/fixture.sqlite3"
    os.environ["PAKKA_VOICE_PROVIDER"] = "openai"
    os.environ["OPENAI_API_KEY"] = "test-only-not-a-real-key"
    os.environ["PAKKA_CALL_CODE"] = "judge-only"
    from ui.server import Server

    with patch("pakka.call.live.connect", return_value="v=0\r\nfixture-answer"):
        print("Voice fixture ready", flush=True)
        Server(8766).serve_forever()
