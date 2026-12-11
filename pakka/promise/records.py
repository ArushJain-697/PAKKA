"""Kept-vs-broken records for employers, vouchers and sathis. Never for workers."""
import math
from dataclasses import dataclass

WEEKLY_KEEP = 0.93
# Good news fades at the full rate, bad news at half of it: waiting a quarter must not wash out a broken promise.
BROKEN_FORGET = 0.5
MONEY_BONUS = 0.5


@dataclass
class Record:
    alpha: float
    beta: float
    prior_alpha: float
    prior_beta: float
    kept: int = 0
    broken: int = 0
    blocked_bonus: bool = False
    fare_bonus: bool = False

    @classmethod
    def new(cls, money_blocked=False, fare_paid=False):
        """The starting point comes from money, not paperwork."""
        record = cls(1.0, 1.0, 1.0, 1.0)
        if money_blocked:
            record.blocked()
        if fare_paid:
            record.fare()
        return record

    def _bonus(self):
        self.alpha += MONEY_BONUS
        self.prior_alpha += MONEY_BONUS

    def blocked(self):
        """Putting money behind a listing raises the starting point once, in any order with the fare."""
        if not self.blocked_bonus:
            self.blocked_bonus = True
            self._bonus()

    def fare(self):
        if not self.fare_bonus:
            self.fare_bonus = True
            self._bonus()

    def outcome(self, kept):
        if type(kept) is not bool:
            raise ValueError("an outcome is kept or broken")
        if kept:
            self.alpha += 1
            self.kept += 1
        else:
            self.beta += 1
            self.broken += 1

    def week_passes(self, weeks=1):
        if isinstance(weeks, bool) or not isinstance(weeks, (int, float)) or not math.isfinite(weeks) or weeks < 0:
            raise ValueError("weeks must be a number, zero or more")
        self.alpha = self.prior_alpha + (self.alpha - self.prior_alpha) * WEEKLY_KEEP ** weeks
        self.beta = self.prior_beta + (self.beta - self.prior_beta) * WEEKLY_KEEP ** (weeks * BROKEN_FORGET)

    @property
    def mean(self):
        return self.alpha / (self.alpha + self.beta)

    @property
    def floor(self):
        """Mean minus one standard deviation: 2 of 2 sits below 20 of 20."""
        a, b = self.alpha, self.beta
        variance = a * b / ((a + b) ** 2 * (a + b + 1))
        return self.mean - variance ** 0.5

    def summary(self):
        total = self.kept + self.broken
        if not total:
            return "No finished jobs recorded yet."
        return f"{self.kept} of {total} finished jobs were paid as promised."
