"""Demo server. Saved runs use SQLite; the older example desks use shared memory.

There is no sign-in, so the server refuses any request whose Host or Origin is not this machine.
That stops a web page on another site from driving it through DNS rebinding.
When hosted, only the public host name is accepted, and every visitor shares the same simulated state.
"""
import json
import os
import pathlib
import sys
import threading
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from pakka.app.service import ERRORS, Service  # noqa: E402
from pakka.app.runs import MissingRun, Runs, StaleRun  # noqa: E402
from pakka.call.live import Calls, CallMissing, VoiceAccess, VoiceUnavailable, availability, load_env  # noqa: E402
from pakka.call.outreach import readiness  # noqa: E402
from pakka.app.support import Support, authorize  # noqa: E402
from pakka.demo import scenario  # noqa: E402
from pakka.gate.rules import check  # noqa: E402
from pakka.judwa import story as judwa  # noqa: E402

STATIC = pathlib.Path(__file__).resolve().parent / "static"
PAGES = ("index", "worker", "employer", "board", "desk", "proof", "stage", "judwa", "journey", "call", "help")
SCRIPTS = ("common", "worker", "employer", "board", "desk", "proof", "stage", "judwa", "nav", "journey", "call", "help")
STYLES = ("base", "landing", "judwa", "style", "journey", "call", "help")
FONTS = tuple(f"archivo-{weight}-{part}" for weight in (400, 600, 800) for part in ("latin", "latin-ext"))
TYPES = {"/": ("index.html", "text/html"), "/play": ("journey.html", "text/html")}
TYPES.update({f"/{name}": (f"{name}.html", "text/html") for name in PAGES})
TYPES.update({f"/{name}.css": (f"{name}.css", "text/css") for name in STYLES})
TYPES.update({f"/fonts/{name}.woff2": (f"fonts/{name}.woff2", "font/woff2") for name in FONTS})
TYPES.update({f"/{name}.js": (f"{name}.js", "text/javascript") for name in SCRIPTS})
TYPES["/bolna-web-call-3.2.0.js"] = ("bolna-web-call-3.2.0.js", "text/javascript")
MAX_BODY = 4096
MAX_JUDWA_BODY = 16384  # two whole conversations, plus the earlier test it learned from
MAX_CONNECTIONS = 64
SOCKET_TIMEOUT = 10
SLOTS = threading.BoundedSemaphore(MAX_CONNECTIONS)
LOCK = threading.Lock()
story = scenario.Story()
app = Service()
runs = Runs(os.environ.get("PAKKA_DEMO_DB", str(STATIC.parents[1] / "data" / "demo.sqlite3")))
calls = Calls(os.environ.get("PAKKA_DEMO_DB", str(STATIC.parents[1] / "data" / "demo.sqlite3")))
support = Support(calls.path, calls)
load_env(STATIC.parents[1] / ".env")
CSP = ("default-src 'self'; connect-src 'self' wss://*.bolna.ai; img-src 'self' data:; "
       "media-src 'self' blob:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")


def words(data, key, limit=600):
    value = data.get(key)
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError(f"{key.replace('_', ' ')} is needed (up to {limit} characters)")
    return value.strip()


def flag(data, key):
    return data.get(key) is True


# Each screen action: name -> how to read its arguments.
ACTIONS = {
    "post": lambda d: app.post(words(d, "employer", 40), words(d, "title", 40), words(d, "trade", 20),
                               words(d, "place", 20), whole(d, "in_hand", 1000, 100000),
                               whole(d, "leave_days", 0, 60), flag(d, "room_free"), words(d, "text", 300),
                               flag(d, "consent_record")),
    "start_call": lambda d: app.start_call(words(d, "listing", 20)),
    "call_text": lambda d: app.call_reply(words(d, "listing", 20), text=words(d, "text", 300)),
    "call_key": lambda d: app.call_reply(words(d, "listing", 20), key=words(d, "key", 1)),
    "call_skip": lambda d: app.call_skip(words(d, "listing", 20)),
    "call_keypad": lambda d: app.call_keypad(words(d, "listing", 20)),
    "match_listing": lambda d: app.match_listing(words(d, "listing", 20)),
    "interested": lambda d: app.interested(words(d, "listing", 20)),
    "lock": lambda d: app.lock(words(d, "listing", 20), d.get("payer") if "payer" in d else None),
    "accept": lambda d: app.accept(words(d, "listing", 20)),
    "fare": lambda d: app.fare(words(d, "listing", 20)),
    "revoke": lambda d: app.revoke(words(d, "listing", 20)),
    "work_day": lambda d: app.work_day(words(d, "listing", 20), flag(d, "checked_in"), flag(d, "disputed")),
    "documents_taken": lambda d: app.documents_taken(words(d, "listing", 20)),
    "employer_pay": lambda d: app.employer_pay_entry(words(d, "listing", 20), whole(d, "amount", 0, 200000),
                                                     flag(d, "by_upi")),
    "worker_pay": lambda d: app.worker_pay_answer(words(d, "listing", 20), words(d, "answer", 10)),
    "cause": lambda d: app.cause(words(d, "listing", 20), whole(d, "answer", 1, 7), str(d.get("item", ""))),
    "report": lambda d: app.report(words(d, "listing", 20)),
    "resolve_day": lambda d: app.resolve_day(words(d, "listing", 20), whole(d, "day", 1, 60), flag(d, "pay")),
    "review": lambda d: app.review(words(d, "listing", 20), flag(d, "upheld")),
}
VIEWS = ("worker", "employer", "board", "desk", "proof")


def whole(data, key, low, high):
    value = data.get(key)
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"{key} must be a whole number from {low} to {high}")
    return value


def local_hosts(port):
    return {f"127.0.0.1:{port}", f"localhost:{port}", f"[::1]:{port}"}


class Handler(BaseHTTPRequestHandler):
    timeout = SOCKET_TIMEOUT

    def handle(self):
        # A stalled client must not hold a thread forever, and a flood must not grow threads without end.
        if not SLOTS.acquire(blocking=False):
            self.request.close()
            return
        try:
            super().handle()
        finally:
            SLOTS.release()

    def _from_this_machine(self):
        hosts = getattr(self.server, "allowed_hosts", None)
        if hosts is None:
            return True
        if self.headers.get("Host", "").lower() not in hosts:
            self._json({"error": "this server answers only on this machine"}, 421)
            return False
        origin = self.headers.get("Origin")
        if origin is not None and origin.lower() not in {f"{self.server.scheme}://{h}" for h in hosts}:
            self._json({"error": "cross-site request refused"}, 403)
            return False
        return True

    def do_GET(self):
        if not self._from_this_machine():
            return
        route = urlsplit(self.path).path
        try:
            if route in TYPES:
                name, kind = TYPES[route]
                self._send(200, (STATIC / name).read_bytes(), kind)
            elif route.startswith("/api/view/") and route[10:] in VIEWS:
                with LOCK:
                    self._json(getattr(app, f"{route[10:]}_view")())
            elif route == "/api/anchors":
                with LOCK:
                    self._send(200, app.anchors_text().encode(), "text/plain")
            elif route == "/api/run":
                run_id = parse_qs(urlsplit(self.path).query).get("id", [""])[0]
                self._json(runs.read(run_id))
            elif route == "/api/voice/status":
                self._json(availability(self.server.scheme == "https"))
            elif route == "/api/support/status":
                self._json({**readiness(), "requires_code": bool(os.environ.get("PAKKA_DESK_CODE", "").strip()),
                            "available": self.server.scheme != "https" or bool(os.environ.get("PAKKA_DESK_CODE", "").strip())})
            elif route == "/api/support/invite":
                self._json(support.invited_offer(parse_qs(urlsplit(self.path).query).get("id", [""])[0]))
            elif route == "/api/voice/record":
                self._json(calls.read(parse_qs(urlsplit(self.path).query).get("id", [""])[0]))
            elif route == "/api/start":
                with LOCK:
                    self._json({"split": scenario.split_screen(), "home": scenario.home_card(),
                                "story": story.state()})
            else:
                self._json({"error": "not found"}, 404)
        except (MissingRun, CallMissing) as error:
            self._json({"error": str(error)}, 404)
        except ValueError as error:
            self._json({"error": str(error)}, 400)
        except Exception:  # a bug here must still answer, not drop the connection
            traceback.print_exc()
            self._json({"error": "the server could not show that"}, 500)

    # A host asks with HEAD whether the app is awake: same answer as GET, without the body.
    do_HEAD = do_GET

    def do_POST(self):
        global story, app
        if not self._from_this_machine():
            return
        # A cross-site form cannot send this content type without a preflight.
        if self.headers.get("Content-Type", "").split(";")[0] != "application/json":
            return self._json({"error": "send JSON"}, 415)
        route = urlsplit(self.path).path
        try:
            length = int(self.headers.get("Content-Length", 0))
            limit = 40000 if route.startswith("/api/voice/") else 16000 if route == "/api/support" else MAX_JUDWA_BODY if route == "/api/judwa" else MAX_BODY
            if not 0 <= length <= limit:
                raise ValueError("message too long")
            data = json.loads(self.rfile.read(length) or b"{}")
            if not isinstance(data, dict):
                raise ValueError("expected an object")
            if route == "/api/voice/start":
                if data.get("worker_invite"):
                    return self._json(support.start_invited(data, self.server.scheme == "https"))
                if data.get("case_id"):
                    authorize(self.headers.get("X-Pakka-Desk-Code", ""), self.server.scheme == "https")
                    return self._json(support.start_call(data, self.server.scheme == "https"))
                return self._json(calls.start(data, self.server.scheme == "https"))
            if route == "/api/support":
                authorize(self.headers.get("X-Pakka-Desk-Code", ""), self.server.scheme == "https")
                return self._json(support.command(data))
            if route == "/api/voice/event":
                return self._json(calls.command(data))
            if route == "/api/voice/review":
                return self._json(calls.refresh(data.get("id")))
            with LOCK:
                if route == "/api/call":
                    result = scenario.supervisor_call(
                        whole(data, "in_hand", 0, 100000), whole(data, "room_charge", 0, 20000),
                        whole(data, "leave_days", 0, 60), data.get("fee") is True, data.get("confirmed") is True)
                elif route == "/api/check":
                    text = data.get("text")
                    if not isinstance(text, str) or not text.strip():
                        raise ValueError("paste a message first")
                    found = check(text)
                    result = {"fee": bool(found), "span": found[0].matched_span if found else "",
                              "amount": found[0].amount if found else None}
                elif route == "/api/do":
                    handler = ACTIONS.get(str(data.get("action")))
                    if handler is None:
                        raise ValueError("unknown action")
                    handler(data)
                    result = {"ok": True}
                elif route == "/api/run":
                    result = runs.command(data)
                elif route == "/api/judwa":
                    result = judwa.state(str(data.get("listing")), data.get("threads"), data.get("history"),
                                         flag(data, "tamper"))
                elif route == "/api/screen":
                    result = app.screen(words(data, "text", 1000))
                elif route == "/api/sheet":
                    result = app.sheet(words(data, "listing", 20))
                elif route == "/api/restart":
                    app = Service()
                    result = {"ok": True}
                elif route == "/api/story":
                    result = story.run(str(data.get("step")))
                elif route == "/api/reset":
                    story = scenario.Story()
                    result = story.state()
                else:
                    return self._json({"error": "not found"}, 404)
            self._json(result)
        except StaleRun as error:
            self._json({"error": str(error)}, 409)
        except VoiceUnavailable as error:
            self._json({"error": str(error)}, 503)
        except VoiceAccess as error:
            self._json({"error": str(error)}, 403)
        except CallMissing as error:
            self._json({"error": str(error)}, 404)
        except (*ERRORS, json.JSONDecodeError) as error:
            self._json({"error": str(error)}, 400)
        except Exception:  # a bug here must still answer, not drop the connection
            traceback.print_exc()
            self._json({"error": "the server could not do that"}, 500)

    def _json(self, body, status=200):
        self._send(status, json.dumps(body).encode(), "application/json")

    def _send(self, status, body, kind):
        self.send_response(status)
        font = kind.startswith("font/")
        self.send_header("Content-Type", kind if font else f"{kind}; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Content-Security-Policy", CSP)
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cache-Control", "public, max-age=604800" if font else "no-store")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)


class Server(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, port, public_host=None):
        super().__init__(("0.0.0.0" if public_host else "127.0.0.1", port), Handler)
        self.scheme = "https" if public_host else "http"
        self.allowed_hosts = {public_host.lower()} if public_host else local_hosts(self.server_address[1])


if __name__ == "__main__":
    port = int(sys.argv[1] if len(sys.argv) > 1 else os.environ.get("PORT", 8765))
    host = os.environ.get("RENDER_EXTERNAL_HOSTNAME")  # set by the host; absent on a laptop
    print(f"PAKKA demo on {'https://' + host if host else f'http://127.0.0.1:{port}'}", flush=True)
    Server(port, host).serve_forever()
