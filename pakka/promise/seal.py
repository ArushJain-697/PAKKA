"""The sealed parchi: what the employer promised, frozen at the moment wages are locked.

The seal is a SHA-256 over the promise in a fixed form. Its first 60 bits are printed as a short
code the worker can read out over the phone or copy by hand; the full digest goes on the ledger.
Anything the employer changes after that point is a difference against the seal, never a new promise.
"""
import base64
import hashlib
import json
from dataclasses import dataclass

VERSION = 1
LABELS = {"in_hand": "Pay in hand", "room_charge": "Room charge", "leave_days": "Festival leave days",
          "fee": "Worker pays before first wage", "daily_wage": "Daily wage", "block": "Wages locked",
          "employer": "Employer", "title": "Job"}


def canonical(promise):
    return json.dumps({"v": VERSION, **promise}, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def digest_of(promise):
    return hashlib.sha256(canonical(promise).encode()).hexdigest()


def code_of(digest):
    raw = base64.b32encode(bytes.fromhex(digest)[:8]).decode().rstrip("=")[:12]
    return "-".join(raw[i:i + 4] for i in range(0, 12, 4))


@dataclass(frozen=True)
class Seal:
    promise: tuple   # sorted (field, value) pairs, so the seal itself is hashable and read-only
    digest: str
    code: str

    def get(self, name, default=None):
        return dict(self.promise).get(name, default)

    def as_dict(self):
        return dict(self.promise)

    def differences(self, promise):
        """[(label, sealed, now)] for every sealed field the given promise no longer matches."""
        sealed, now = self.as_dict(), dict(promise)
        return [(LABELS.get(k, k), sealed[k], now.get(k)) for k in sorted(sealed) if now.get(k) != sealed[k]]

    def matches(self, promise):
        return not self.differences(promise)


def seal(promise):
    """Freeze a promise. Values must be plain JSON: numbers, text, booleans, None."""
    for key, value in promise.items():
        if not isinstance(value, (int, str, bool, type(None))):
            raise ValueError(f"promise field {key!r} must be a whole number, text, true/false or empty")
    digest = digest_of(promise)
    return Seal(tuple(sorted(promise.items())), digest, code_of(digest))


def code_matches(code, promise):
    """True if a code read out by the worker belongs to this promise (case and dashes ignored)."""
    clean = lambda c: c.replace("-", "").replace(" ", "").upper()
    return clean(code) == clean(code_of(digest_of(promise)))
