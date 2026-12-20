import http.client
import json
import re
import threading
import tempfile
import unittest
import uuid
from unittest.mock import patch

from ui import server


class Http(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        cls.old_runs = server.runs
        cls.old_calls = server.calls
        cls.old_support = server.support
        server.runs = server.Runs(cls.folder.name + "/runs.sqlite3")
        server.calls = server.Calls(cls.folder.name + "/calls.sqlite3")
        server.support = server.Support(server.calls.path, server.calls)
        cls.httpd = server.Server(0)
        cls.port = cls.httpd.server_address[1]
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()
        server.runs = cls.old_runs
        server.calls = cls.old_calls
        server.support = cls.old_support
        cls.folder.cleanup()

    def ask(self, method, path, body=None, headers=None):
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        sent = {"Host": f"127.0.0.1:{self.port}", **(headers or {})}
        payload = None
        if body is not None:
            payload = body if isinstance(body, bytes) else json.dumps(body).encode()
            sent.setdefault("Content-Type", "application/json")
        connection.request(method, path, payload, sent)
        response = connection.getresponse()
        raw = response.read()
        connection.close()
        return response.status, dict(response.getheaders()), raw

    def post(self, path, body, headers=None):
        status, _, raw = self.ask("POST", path, body, headers)
        return status, json.loads(raw)

    def test_pages_and_views_answer_with_hardening_headers(self):
        for path in ("/", "/worker", "/worker?x=1", "/api/view/worker", "/api/view/board?x=1", "/api/start"):
            status, headers, _ = self.ask("GET", path)
            self.assertEqual(status, 200, path)
            self.assertIn("frame-ancestors 'none'", headers["Content-Security-Policy"])
            self.assertEqual(headers["X-Frame-Options"], "DENY")

    def test_every_link_and_asset_on_every_page_resolves(self):
        pages = ["/", "/call", "/help", "/play", "/judwa", "/worker", "/employer", "/board", "/desk", "/proof", "/stage"]
        wanted = set(pages)
        for page in pages:
            status, _, raw = self.ask("GET", page)
            self.assertEqual(status, 200, page)
            html = raw.decode()
            self.assertNotIn("style=", html, f"{page}: the content policy drops inline styles")
            wanted.update(re.findall(r'(?:href|src)="(/[^"#?]*)', html))
        _, _, sheet = self.ask("GET", "/base.css")
        fonts = re.findall(r"url\((/fonts/[^)]+)\)", sheet.decode())
        self.assertEqual(len(fonts), 6)
        for path in sorted(wanted | set(fonts)):
            status, headers, raw = self.ask("GET", path)
            self.assertEqual(status, 200, path)
            if path.endswith(".woff2"):
                self.assertEqual((headers["Content-Type"], raw[:4]), ("font/woff2", b"wOF2"), path)

    def test_head_answers_like_get_without_a_body(self):
        for path in ("/", "/judwa?en"):
            status, headers, raw = self.ask("HEAD", path)
            self.assertEqual((status, raw), (200, b""), path)
            self.assertGreater(int(headers["Content-Length"]), 0)
        status, _, raw = self.ask("HEAD", "/", headers={"Host": "attacker.example"})
        self.assertEqual((status, raw), (421, b""))

    def test_a_foreign_host_is_refused_even_for_reading(self):
        for host in ("attacker.example", f"attacker.example:{self.port}", "127.0.0.1.evil.test"):
            status, _, raw = self.ask("GET", "/api/view/worker", headers={"Host": host})
            self.assertEqual(status, 421, host)
            self.assertNotIn(b"code_word", raw)
            status, _ = self.post("/api/restart", {}, {"Host": host})
            self.assertEqual(status, 421)

    def test_a_foreign_origin_is_refused(self):
        status, _ = self.post("/api/do", {"action": "report", "listing": "knitwear"},
                              {"Origin": "http://attacker.example"})
        self.assertEqual(status, 403)
        status, _ = self.post("/api/check", {"text": "hello"}, {"Origin": f"http://127.0.0.1:{self.port}"})
        self.assertEqual(status, 200)

    def test_only_json_posts_are_accepted(self):
        status, _, _ = self.ask("POST", "/api/restart", b"{}", {"Content-Type": "text/plain"})
        self.assertEqual(status, 415)

    def test_bad_input_gets_an_error_not_a_dropped_connection(self):
        for body in ({"action": "nope"}, {"action": "post"}, {"action": "cause", "listing": "x", "answer": 99},
                     {"action": "work_day", "listing": "x"}, {"action": ["lock"]}):
            status, answer = self.post("/api/do", body)
            self.assertIn(status, (400,), body)
            self.assertIn("error", answer)
        status, _, _ = self.ask("POST", "/api/do", b"{not json")
        self.assertEqual(status, 400)
        status, _, _ = self.ask("POST", "/api/do", b"[1,2]")
        self.assertEqual(status, 400)

    def test_unknown_routes_and_methods(self):
        self.assertEqual(self.ask("GET", "/../README.md")[0], 404)
        self.assertEqual(self.ask("GET", "/..%2fREADME.md")[0], 404)
        self.assertEqual(self.ask("GET", "/api/view/secret")[0], 404)
        self.assertEqual(self.post("/api/nothing", {})[0], 404)

    def test_oversized_body_is_refused(self):
        status, _ = self.post("/api/check", {"text": "x" * 5000})
        self.assertEqual(status, 400)

    def test_saved_run_http_round_trip_and_conflict(self):
        run_id = str(uuid.uuid4())
        command = dict(id=run_id, command_id=str(uuid.uuid4()), revision=0, action="post",
                       employer="HTTP Workshop", title="Helper", trade="factory", place="bahraich",
                       in_hand=15600, leave_days=0, room_free=False, text="No fees.", consent_record=True)
        status, saved = self.post("/api/run", command)
        self.assertEqual(status, 200)
        self.assertEqual(saved["job"]["listed_pay"], 15600)
        status, _, raw = self.ask("GET", "/api/run?id=" + run_id)
        self.assertEqual((status, json.loads(raw)), (200, saved))
        self.assertEqual(self.post("/api/run", command), (200, saved))
        stale = dict(id=run_id, command_id=str(uuid.uuid4()), revision=0, action="start_call")
        self.assertEqual(self.post("/api/run", stale)[0], 409)
        self.assertEqual(self.ask("GET", "/api/run?id=" + str(uuid.uuid4()))[0], 404)
        self.assertEqual(self.ask("GET", "/api/run?id=nope")[0], 400)

    def test_voice_is_explicitly_unavailable_without_key(self):
        with patch.dict("os.environ", {"PAKKA_VOICE_PROVIDER": "openai", "OPENAI_API_KEY": ""}):
            status, _, raw = self.ask("GET", "/api/voice/status")
            self.assertEqual(status, 200)
            self.assertFalse(json.loads(raw)["ready"])
            self.assertEqual(self.post("/api/voice/start", {})[0], 503)

    def test_voice_record_round_trip_and_untrusted_origin(self):
        with patch.dict("os.environ", {"PAKKA_VOICE_PROVIDER": "openai", "OPENAI_API_KEY": "private-test-key", "PAKKA_CALL_CODE": ""}), patch("pakka.call.live.connect", return_value="v=0\r\nanswer"):
            body = {"sdp": "v=0\r\noffer", "consent": True, "applicant": "suman", "job": "Packing, no fees"}
            status, started = self.post("/api/voice/start", body)
            self.assertEqual(status, 200)
            self.assertNotIn("private-test-key", json.dumps(started))
            self.assertEqual(self.post("/api/voice/start", body, {"Origin": "https://foreign.example"})[0], 403)
            self.assertEqual(self.post("/api/voice/event", {"id": started["id"], "action": "end"})[0], 200)
            status, _, raw = self.ask("GET", "/api/voice/record?id=" + started["id"])
            self.assertEqual(status, 200)
            self.assertEqual(json.loads(raw)["outcome"]["status"], "incomplete")

    def test_helper_records_require_the_separate_code(self):
        from tests.test_support import WorkerSupport
        payload = WorkerSupport().intake()
        with patch.dict("os.environ", {"PAKKA_DESK_CODE": "helpers", "PAKKA_CALL_CODE": "judges"}):
            self.assertEqual(self.post("/api/support", {"action": "list"})[0], 403)
            self.assertEqual(self.post("/api/support", {"action": "list"}, {"X-Pakka-Desk-Code": "judges"})[0], 403)
            headers = {"X-Pakka-Desk-Code": "helpers"}
            status, record = self.post("/api/support", {"action": "create", **payload}, headers)
            self.assertEqual(status, 200)
            self.assertEqual(self.post("/api/support", {"action": "read", "id": record["id"]})[0], 403)
            status, again = self.post("/api/support", {"action": "read", "id": record["id"]}, headers)
            self.assertEqual((status, again["worker"]), (200, payload["worker"]))
            self.assertEqual(self.post("/api/support", {"action": "list"}, {**headers, "Origin": "https://other.example"})[0], 403)

    def test_support_status_exposes_presence_never_credentials(self):
        with patch.dict("os.environ", {"PAKKA_DESK_CODE": "private-helper-secret", "SARVAM_API_KEY": "private-sarvam-secret"}):
            status, _, raw = self.ask("GET", "/api/support/status")
            self.assertEqual(status, 200)
            self.assertTrue(json.loads(raw)["requires_code"])
            self.assertTrue(json.loads(raw)["speech_ready"])
            self.assertNotIn(b"private-", raw)


if __name__ == "__main__":
    unittest.main()
