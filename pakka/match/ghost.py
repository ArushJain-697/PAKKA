"""Ghost-job risk from employer behaviour. It can only lower or hide a listing, never raise a tier."""
import math
from dataclasses import dataclass


@dataclass(frozen=True)
class Behaviour:
    missed_agent_calls: int = 0
    applicants_waiting: int = 0
    hires: int = 0
    reposts_without_hire: int = 0
    pay_over_district_median: float = 1.0
    urgent_but_no_block: bool = False
    past_short_pays: int = 0
    finished_jobs: int = 0


def _count(value):
    """A count that is missing, negative or not a finite number is no evidence at all."""
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
        return 0
    return value


def risk(b):
    """0 to 1. A missing or garbled field adds nothing; it never raises and never reads as a signal."""
    median = b.pay_over_district_median
    over_median = isinstance(median, (int, float)) and not isinstance(median, bool) and math.isfinite(median) \
        and median >= 1.5
    signals = [
        (0.20, _count(b.missed_agent_calls) >= 2),
        (0.20, _count(b.applicants_waiting) >= 5 and _count(b.hires) == 0),
        (0.20, _count(b.reposts_without_hire) >= 2),
        (0.15, over_median),
        (0.10, b.urgent_but_no_block is True),
        (0.15, _count(b.past_short_pays) >= 1),
    ]
    total = sum(weight for weight, hit in signals if hit)
    # A new employer looks slow by accident, so the penalty is capped.
    if _count(b.finished_jobs) == 0:
        total = min(total, 0.5)
    return round(total, 2)
