"""Scam payee memory. A fee scam can reword itself and rotate employer names, but to collect it
needs a place for money to land, and those are few. This book remembers them.

Only keyed hashes are stored, so the book cannot be read back into phone numbers. It can only
lower trust: a match holds a listing for a person; nothing here clears anything.
"""
import hashlib
import hmac
import re
import secrets
from dataclasses import dataclass, field

from .normalize import normalize

# name@handle with no dot after the handle, so e-mail addresses are not mistaken for UPI ids.
VPA = re.compile(r"(?<![\w.@-])[a-z0-9][a-z0-9._-]{1,}@[a-z][a-z0-9]{1,}\b(?!\.[a-z])")
PHONE = re.compile(r"(?<!\d)(?:\+?91[ -]?|0)?([6-9]\d{4}[ -]?\d{5})(?!\d)")
ACCOUNT = re.compile(r"(?:a/c|acc(?:ount)?)\s*(?:no\.?|number|num|:|-)?\s*(\d{9,18})(?!\d)")
IFSC = re.compile(r"\b([a-z]{4}0[a-z0-9]{6})\b")
PAYMENT_CUE = re.compile(r"(?:paytm|gpay|google\s*pay|phone\s*pe|phonepe|bhim|upi|\bpay\b|transfer|bhej|send|jama|"
                         r"deposit|amount|fees?|charges?|rupaye|paise|paisa|payment|qr|scan)")
# A dot ends a sentence only before whitespace, so hire.now@ybl and Rs.1500 stay whole.
CLAUSE = re.compile(r"[!?;\n।]|\.(?=\s|$)")

PAYMENT_KINDS = ("vpa", "phone", "account", "ifsc")
MIN_REPORTERS = 2


@dataclass(frozen=True)
class Payee:
    kind: str   # vpa | phone | account | ifsc | contact
    token: str
    hint: str


@dataclass
class Sighting:
    kind: str
    hint: str
    listings: set = field(default_factory=set)
    employers: set = field(default_factory=set)
    blocked: set = field(default_factory=set)
    reporters: set = field(default_factory=set)


@dataclass(frozen=True)
class Lookup:
    scam_linked: tuple = ()   # payment endpoints that appeared in a blocked listing
    reported: tuple = ()      # payment endpoints reported by enough separate people
    shared_contact: tuple = ()  # a contact number that also appears in a blocked listing
    employers: tuple = ()     # other employers seen with any of these

    @property
    def hold(self):
        return bool(self.scam_linked or self.reported or self.shared_contact)

    def reason(self):
        parts = []
        if self.scam_linked:
            parts.append("pays to " + ", ".join(self.scam_linked) + ", which was in a blocked listing")
        if self.reported:
            parts.append("pays to " + ", ".join(self.reported) + ", which workers reported")
        if self.shared_contact:
            parts.append("shares contact " + ", ".join(self.shared_contact) + " with a blocked listing")
        return "; ".join(parts)


def _canonical(kind, value):
    return re.sub(r"\D", "", value)[-10:] if kind in ("phone", "contact") else value


def _hint(kind, value):
    value = _canonical(kind, value)
    if kind == "vpa":
        name, _, handle = value.partition("@")
        return f"{name[:2]}***@{handle}"
    if kind == "ifsc":
        return f"{value[:4].upper()}…"
    return f"…{value[-4:]}"


class PayeeBook:
    def __init__(self, key=None):
        self._key = key or secrets.token_bytes(32)
        self.seen = {}

    def _token(self, kind, value):
        material = f"{'phone' if kind == 'contact' else kind}:{_canonical(kind, value)}".encode()
        return hmac.new(self._key, material, hashlib.sha256).hexdigest()[:20]

    def extract(self, text):
        """Payment endpoints, plus phone numbers that sit outside any payment sentence as `contact`."""
        found, norm = {}, normalize(text)
        for clause in (c for c in CLAUSE.split(norm) if c.strip()):
            paying = bool(PAYMENT_CUE.search(clause))
            hits = [("vpa", m.group()) for m in VPA.finditer(clause)]
            hits += [("account", m.group(1)) for m in ACCOUNT.finditer(clause)]
            hits += [("ifsc", m.group(1)) for m in IFSC.finditer(clause)]
            hits += [("phone" if paying else "contact", m.group(1)) for m in PHONE.finditer(clause)]
            for kind, value in hits:
                payee = Payee(kind, self._token(kind, value), _hint(kind, value))
                # A number used to pay anywhere in the text is a payment endpoint, even if also a contact.
                if payee.token not in found or kind != "contact":
                    found[payee.token] = payee
        return list(found.values())

    def observe(self, listing_id, employer, text, blocked):
        """Record what a listing names. `blocked` is the gate's verdict on that listing."""
        payees = self.extract(text)
        for payee in payees:
            sight = self.seen.setdefault(payee.token, Sighting(payee.kind, payee.hint))
            sight.listings.add(listing_id)
            sight.employers.add(employer)
            if blocked:
                sight.blocked.add(listing_id)
        return payees

    def report(self, listing_id, reporter, text):
        """A worker says they were asked to pay. Every payment endpoint in that listing gets the report."""
        for payee in self.extract(text):
            if payee.kind in PAYMENT_KINDS:
                self.seen.setdefault(payee.token, Sighting(payee.kind, payee.hint)).reporters.add(reporter)

    def lookup(self, text, listing_id=None):
        """What the book already knows about the endpoints in this text, ignoring the listing itself."""
        linked, reported, contact, employers = [], [], [], set()
        for payee in self.extract(text):
            sight = self.seen.get(payee.token)
            if sight is None:
                continue
            others = sight.blocked - {listing_id}
            if payee.kind in PAYMENT_KINDS and others:
                linked.append(payee.hint)
            if payee.kind in PAYMENT_KINDS and len(sight.reporters) >= MIN_REPORTERS:
                reported.append(payee.hint)
            if payee.kind == "contact" and others:
                contact.append(payee.hint)
            if others or len(sight.reporters) >= MIN_REPORTERS:
                employers |= sight.employers
        return Lookup(tuple(linked), tuple(reported), tuple(contact), tuple(sorted(employers)))
