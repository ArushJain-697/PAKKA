"""Kaam Khata: a hash-chained work ledger, plus the payday check."""
import hashlib
import json

from . import merkle

GENESIS = "0" * 64


def _plain(value, where="entry"):
    if isinstance(value, dict):
        for key, inner in value.items():
            if not isinstance(key, str):
                raise ValueError(f"{where} has a key that is not text: {key!r}")
            _plain(inner, f"{where}.{key}")
    elif isinstance(value, (list, tuple)):
        for i, inner in enumerate(value):
            _plain(inner, f"{where}[{i}]")
    elif isinstance(value, str):
        try:
            value.encode("utf-8")
        except UnicodeEncodeError:
            raise ValueError(f"{where} holds text that cannot be stored") from None
    elif value is not None and not isinstance(value, (bool, int)):
        raise ValueError(f"{where} must be text, a whole number, true/false, empty or a list, "
                         f"not {type(value).__name__}")


def canonical(entry):
    """The one byte form an entry is hashed and stored in. No floats, no odd keys, no NaN."""
    _plain(entry)
    return json.dumps(entry, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def _digest(entry, previous):
    return hashlib.sha256((previous + canonical(entry)).encode()).hexdigest()


class Khata:
    def __init__(self):
        self.rows = []

    def add(self, entry):
        body = canonical(entry)
        previous = self.rows[-1]["hash"] if self.rows else GENESIS
        # Store exactly what was hashed, so a tuple or a shared list cannot change later.
        row = {"entry": json.loads(body), "prev": previous,
               "hash": hashlib.sha256((previous + body).encode()).hexdigest()}
        self.rows.append(row)
        return row["hash"]

    @property
    def head(self):
        return self.rows[-1]["hash"] if self.rows else GENESIS

    def root(self, size=None):
        """Merkle root over the first `size` rows (all rows by default)."""
        return merkle.ledger_root(self, size)

    def verify(self, anchor=None):
        """Index of the first broken row (0 is a real index: test `is not None`), len(rows) if only the
        anchor disagrees, else None. Truncation and a full rewrite are caught by khata.anchor, not here."""
        previous = GENESIS
        for i, row in enumerate(self.rows):
            try:
                good = row["prev"] == previous and row["hash"] == _digest(row["entry"], previous)
            except (KeyError, TypeError, ValueError):
                good = False
            if not good:
                return i
            previous = row["hash"]
        if anchor is not None and anchor != self.head:
            return len(self.rows)
        return None


def day_counts_as_worked(checked_in, employer_disputes):
    """Fail toward the worker: a missed check-in is unknown, never absent."""
    if employer_disputes:
        return None  # a person decides; the burden is on the employer
    return True


FULL, SHORT, UNPAID, UNKNOWN, DISPUTED = "FULL", "SHORT", "UNPAID", "UNKNOWN", "DISPUTED"


def payday(promised, worker_answer, employer_entry=None, upi_credit=None):
    """Double-blind: call this only once both sides have filed or the deadline passed.

    worker_answer: "full" | "less" | "not_yet" | None. Cash with no record is never "fine".
    upi_credit is a bank or partner record. A figure the employer typed is `employer_entry`, never this.
    """
    for name, value in (("promised", promised), ("employer_entry", employer_entry), ("upi_credit", upi_credit)):
        if value is not None and (type(value) is not int or value < 0):
            raise ValueError(f"{name} must be a whole number of rupees, zero or more")
    if promised <= 0:
        raise ValueError("promised pay must be above zero")
    if upi_credit is not None:
        if upi_credit >= promised:
            return FULL if worker_answer in (None, "full") else DISPUTED
        if upi_credit == 0:
            return UNPAID
        return SHORT
    if worker_answer == "not_yet":
        return UNPAID
    if worker_answer == "less":
        return SHORT if employer_entry is None or employer_entry < promised else DISPUTED
    return UNKNOWN
