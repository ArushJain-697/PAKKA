"""Publish the ledger's Merkle root to an append-only log kept outside the ledger.

Each line is `day size root`: the root over the first `size` rows. A rewrite changes the root, and a
truncation leaves the ledger shorter than an anchor says it was. In production this file is a public
repository commit, so PAKKA cannot rewrite history. An empty or missing log never counts as a pass.
"""
import pathlib
import re
from dataclasses import dataclass, field

from . import merkle

LINE = re.compile(r"^(\d+) (\d+) ([0-9a-f]{64})$")


@dataclass
class Report:
    anchors: int = 0
    latest_size: int = 0
    problems: list = field(default_factory=list)

    @property
    def ok(self):
        return self.anchors > 0 and not self.problems

    @property
    def status(self):
        if self.problems:
            return "BROKEN"
        return "OK" if self.anchors else "UNANCHORED"


def parse(text):
    """([(day, size, root)], [problems]). Anything that is not exactly `day size root` is a problem."""
    entries, problems = [], []
    for number, line in enumerate(text.split("\n"), start=1):
        if not line:
            continue
        found = LINE.match(line)
        if not found:
            problems.append(f"anchor line {number} is not 'day size root'")
            continue
        day, size, root = int(found.group(1)), int(found.group(2)), found.group(3)
        if entries and (day < entries[-1][0] or size < entries[-1][1]):
            problems.append(f"anchor line {number} goes backwards")
        entries.append((day, size, root))
    return entries, problems


class AnchorLog:
    """The published roots, in memory and optionally mirrored to a file."""

    def __init__(self, path=None):
        self.path = pathlib.Path(path) if path else None
        self.entries, self.problems = [], []
        if self.path and self.path.exists():
            self.entries, self.problems = parse(self.path.read_text(encoding="utf-8"))

    def publish(self, day, book):
        """Add today's root. Quietly ignores a repeat; refuses to go backwards or contradict an earlier line."""
        size, root = len(book.rows), book.root().hex()
        if self.entries:
            last_day, last_size, last_root = self.entries[-1]
            if (size, root) == (last_size, last_root):
                return False
            if size < last_size or day < last_day:
                raise ValueError("the ledger cannot shrink or go back in time")
            if size == last_size:
                raise ValueError("the ledger changed without growing: it was rewritten")
        self.entries.append((day, size, root))
        if self.path:
            with self.path.open("a", encoding="utf-8") as out:
                out.write(f"{day} {size} {root}\n")
        return True

    def sizes(self):
        return [size for _, size, _ in self.entries]

    def check(self, book):
        report = Report(len(self.entries), max(self.sizes(), default=0), list(self.problems))
        broken = book.verify()
        if broken is not None:
            report.problems.append(f"the hash chain is broken at row {broken}")
        known = {}
        for day, size, root in self.entries:
            if size > len(book.rows):
                report.problems.append(f"day {day}: anchored {size} rows but the ledger has {len(book.rows)}")
                continue
            try:
                if size not in known:
                    known[size] = book.root(size).hex()
            except (KeyError, TypeError, ValueError):
                report.problems.append(f"day {day}: the ledger rows cannot be read")
                continue
            if known[size] != root:
                report.problems.append(f"day {day}: the first {size} rows no longer match what was published")
        return report


def publish(path, day, book):
    return AnchorLog(path).publish(day, book)


def check(path, book):
    return AnchorLog(path).check(book)
