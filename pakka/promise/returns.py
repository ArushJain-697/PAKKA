"""The job pauses for a festival or ends with the season: propose what comes next.

A proposal binds nobody until both sides say yes.
"""
from dataclasses import dataclass


@dataclass
class Opening:
    job_id: str
    employer: str
    km: float
    starts_day: int
    keep: int
    tier: str


@dataclass
class Proposal:
    kind: str  # "return" or "next_job"
    job_id: str
    starts_day: int
    worker_yes: bool = False
    employer_yes: bool = False

    @property
    def booked(self):
        return self.worker_yes and self.employer_yes


def propose(current_employer, employer_record_ok, leaves_day, days_away, max_km, openings):
    """Back to an employer who kept their promise; otherwise the best nearby opening."""
    back = leaves_day + days_away
    if employer_record_ok:
        return Proposal("return", current_employer, back)
    usable = [o for o in openings if o.tier in ("PAKKA", "JAANCHA") and o.km <= max_km and o.starts_day >= back
              and o.employer != current_employer]
    if not usable:
        return None
    best = max(usable, key=lambda o: (o.keep, -o.starts_day))
    return Proposal("next_job", best.job_id, best.starts_day)
