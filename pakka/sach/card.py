"""Sach Card: what the worker keeps. Code writes every number."""
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Costs:
    """District costs. Simulated until a public source is picked."""
    room: int = 0
    food: int = 0
    local_travel: int = 0
    phone: int = 0
    trips_home_per_year: int = 0
    round_trip_fare: int = 0


@dataclass(frozen=True)
class Card:
    keep: int
    trips_monthly: int
    lines: tuple
    warnings: tuple = field(default=())


def sach_card(in_hand, costs, overtime_confirmed=0, checked=True, festivals=(), leave_days=None,
              deductions_total=0, interstate=False, yearly_fare_paid=False):
    trips = costs.trips_home_per_year
    if yearly_fare_paid and trips:
        trips -= 1
    trips_monthly = round(trips * costs.round_trip_fare / 12)
    keep = (in_hand + overtime_confirmed - costs.room - costs.food - costs.local_travel
            - costs.phone - trips_monthly)

    lines = [("In hand", in_hand), ("Overtime confirmed on call", overtime_confirmed), ("Room", -costs.room),
             ("Food", -costs.food), ("Local travel", -costs.local_travel), ("Phone", -costs.phone),
             ("Trips home, per month", -trips_monthly)]

    warnings = []
    if not checked:
        warnings.append("Pay not checked with the employer yet.")
    for name, week, days_needed in festivals:
        if week <= 8 and (leave_days is None or leave_days < days_needed):
            offered = "not stated" if leave_days is None else f"{leave_days} days"
            warnings.append(f"{name} falls in week {week}: you need {days_needed} days, leave is {offered}.")
    if deductions_total and deductions_total > (in_hand + deductions_total) * 0.5:
        warnings.append("By law, deductions can't exceed half the wage.")
    if interstate and not yearly_fare_paid:
        warnings.append("Inter-state job: ask about the yearly fare home (OSH Code s.61, if the job is covered).")
    return Card(keep, trips_monthly, tuple(lines), tuple(warnings))


def rank(cards):
    """cards: [(job_id, Card, leave_ok)]. Highest keep first, festival leave breaks ties."""
    return [job for job, card, ok in sorted(cards, key=lambda x: (-x[1].keep, not x[2]))]
