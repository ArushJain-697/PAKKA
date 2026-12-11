"""Hunar Clip vouching: people who saw the work vouch; their weight comes from past vouches.

No model looks at the skill. Vouches are used to flag unproven claims, not to rank stars.

What stops a ring of fake vouchers:
  * a voucher has no weight until a vouch of theirs was borne out by a real, paid placement;
  * "backed" needs at least two independent vouchers, or one anchor a person at the desk has verified;
  * kin are never independent, and a vouch cannot be re-filed to change that;
  * a clip is settled once; replaying the outcome does nothing.
"""
import re
from dataclasses import dataclass

from ..promise.records import Record

KIN_WEIGHT = 0.25
BACKED_AT = 0.5
MIN_INDEPENDENT = 2
MAX_WEIGHT = 0.4  # no single voucher can carry a claim alone


def normal(identity):
    """'W1', 'w1 ', 'w-1' and a zero-width variant are one person."""
    return re.sub(r"[\W_]+", "", str(identity).casefold())


class AnchorRegistry:
    """Instructors and master craftsmen, verified by a person. A voucher cannot declare themselves one."""

    def __init__(self):
        self._anchors = set()

    def verify(self, voucher_id, trade):
        self._anchors.add((normal(voucher_id), trade))

    def is_anchor(self, voucher_id, trade):
        return (normal(voucher_id), trade) in self._anchors


@dataclass
class Voucher:
    id: str
    record: Record = None

    def __post_init__(self):
        self.record = self.record or Record.new()

    def weight(self):
        """Nothing until a vouch of theirs was borne out; then their record's floor, up to the cap."""
        if not self.record.kept:
            return 0.0
        return min(MAX_WEIGHT, max(0.0, self.record.floor))


class Clip:
    def __init__(self, worker, trade, anchors=None):
        self.worker, self.trade = worker, trade
        self.anchors = anchors or AnchorRegistry()
        self.vouches = {}
        self.shared_with = set()
        self.settled = False

    def vouch(self, voucher, kin=False):
        key = normal(voucher.id)
        if not key:
            raise ValueError("a voucher needs a name")
        if key == normal(self.worker):
            raise ValueError("a worker cannot vouch for themselves")
        if self.settled:
            raise ValueError("this clip is already settled")
        previous = self.vouches.get(key)
        # A relative stays a relative: filing the vouch again cannot make them independent.
        self.vouches[key] = (voucher, bool(kin) or bool(previous and previous[1]))

    def share(self, employer, worker_says_yes):
        if worker_says_yes:
            self.shared_with.add(employer)
        else:
            self.shared_with.discard(employer)

    def _independent(self):
        return [v for v, kin in self.vouches.values() if not kin]

    def strength(self):
        return sum(v.weight() * (KIN_WEIGHT if kin else 1) for v, kin in self.vouches.values())

    def status(self):
        """'backed' needs a verified anchor, or two independent vouchers carrying enough weight together."""
        independent = self._independent()
        if any(self.anchors.is_anchor(v.id, self.trade) for v in independent):
            return "backed"
        weight = sum(v.weight() for v in independent)
        return "backed" if len(independent) >= MIN_INDEPENDENT and weight >= BACKED_AT else "unproven"

    def settle(self, work_as_described):
        """Called once, by the platform, after a paid placement. A second call is refused, not applied."""
        if self.settled:
            raise ValueError("this clip is already settled")
        self.settled = True
        for voucher, _ in self.vouches.values():
            voucher.record.outcome(bool(work_as_described))
