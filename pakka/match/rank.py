"""Hard filters, then score = what he keeps minus a ghost-risk penalty. Reasons only from what counted."""
from dataclasses import dataclass

RISK_WEIGHT = 2000


@dataclass(frozen=True)
class Job:
    id: str
    km: float
    night: bool
    lodging: bool
    tier: str
    seats: int
    interstate: bool
    factory: bool
    keep: int
    ghost_risk: float = 0.0
    festival_leave_ok: bool = True


@dataclass(frozen=True)
class Seeker:
    id: str
    max_km: float
    night_ok: bool
    age: int


def allowed(seeker, job):
    if job.tier in ("BAND", "RUKA") or job.seats <= 0:
        return False
    if (job.interstate or job.factory) and seeker.age < 18:
        return False
    if job.night and not seeker.night_ok:
        return False
    return job.lodging or job.km <= seeker.max_km


def score(job):
    return job.keep - RISK_WEIGHT * job.ghost_risk


def reasons(job):
    parts = [f"₹{job.keep:,} left each month", f"{job.km:g} km away"]
    if job.festival_leave_ok:
        parts.append("festival leave offered")
    if job.ghost_risk > 0:
        parts.append("ranked lower for how this employer treated earlier applicants")
    return parts
