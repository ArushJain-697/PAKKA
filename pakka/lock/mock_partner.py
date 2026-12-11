"""SIMULATED payment partner, following NPCI UPI Reserve Pay rules (Consolidated Circular §16).

Money only ever moves from an Employer to a Worker. There is no method that debits a worker.
Every amount is a whole number of rupees; a block is keyed by whoever approved it, never by a typed name.
"""
from dataclasses import dataclass

CAP_INR = 10_000
MAX_DAYS = 90
MAX_SALARY_INR = 1_000_000


@dataclass(frozen=True)
class Employer:
    id: str


@dataclass(frozen=True)
class Worker:
    id: str


class PartnerError(Exception):
    pass


def _rupees(amount, name="amount"):
    if type(amount) is not int:
        raise PartnerError(f"{name} must be a whole number of rupees")
    return amount


@dataclass
class Mandate:
    employer: Employer
    amount: int
    expires_day: int
    debited: int = 0
    revoked: bool = False

    @property
    def remaining(self):
        return self.amount - self.debited

    def alive(self, today):
        return not self.revoked and today <= self.expires_day

    def live(self, today):
        return self.alive(today) and self.remaining > 0


class MockPartner:
    def __init__(self):
        self.mandates = {}
        self.notifications = []
        self.transfers = []
        self._seen = {}
        self.today = 0

    def block(self, employer, amount, days=14):
        if not isinstance(employer, Employer):
            raise PartnerError("only an employer can block money")
        _rupees(amount)
        if not 0 < amount <= CAP_INR or type(days) is not int or not 0 < days <= MAX_DAYS:
            raise PartnerError("outside the ₹10,000 / 90 day limits")
        current = self.mandates.get(employer.id)
        if current and current.live(self.today):
            raise PartnerError("one active block per payer and job")
        mandate = self.mandates[employer.id] = Mandate(employer, amount, self.today + days)
        self._notify(employer, "block", amount)
        return mandate

    def debit(self, employer, worker, amount, key, kind="wage"):
        """A block permits payment; only a debit is payment. The same key is the same payment."""
        if not isinstance(employer, Employer) or not isinstance(worker, Worker):
            raise PartnerError("debits go from an employer to a worker only")
        _rupees(amount)
        if key in self._seen:
            prior = self._seen[key]
            if (prior["from"], prior["to"], prior["amount"]) != (employer.id, worker.id, amount):
                raise PartnerError("that payment key was already used for a different payment")
            return prior
        mandate = self.mandates.get(employer.id)
        if not mandate or not mandate.alive(self.today) or not 0 < amount <= mandate.remaining:
            raise PartnerError("block cannot cover this debit")
        mandate.debited += amount
        return self._move(employer, worker, amount, key, kind)

    def pay_salary(self, employer, worker, amount, key):
        """A payment made in the employer's own UPI app and seen by the partner. It is not drawn from a block."""
        if not isinstance(employer, Employer) or not isinstance(worker, Worker):
            raise PartnerError("payments go from an employer to a worker only")
        _rupees(amount)
        if key in self._seen:
            prior = self._seen[key]
            if (prior["from"], prior["to"], prior["amount"]) != (employer.id, worker.id, amount):
                raise PartnerError("that payment key was already used for a different payment")
            return prior
        if not 0 < amount <= MAX_SALARY_INR:
            raise PartnerError("a payment is between ₹1 and ₹10,00,000")
        return self._move(employer, worker, amount, key, "salary")

    def credited(self, worker, key_prefix):
        """Rupees the partner saw reach this worker under keys starting with the prefix."""
        return sum(t["amount"] for t in self.transfers if t["to"] == worker.id and t["key"].startswith(key_prefix))

    def user_revoke(self, employer):
        mandate = self.mandates.get(employer.id)
        if mandate is None:
            raise PartnerError("there is no block to cancel")
        mandate.revoked = True
        self._notify(employer, "revoke", 0)

    def user_modify(self, employer, amount):
        mandate = self.mandates.get(employer.id)
        if mandate is None:
            raise PartnerError("there is no block to change")
        _rupees(amount)
        mandate.amount = max(mandate.debited, min(amount, CAP_INR))
        self._notify(employer, "modify", amount)

    def block_status(self, employer, needed):
        """(covered, cut) read fresh, never cached. `needed` is what is still owed out of the block."""
        mandate = self.mandates.get(employer.id)
        if mandate is None:
            return False, False
        covered = mandate.alive(self.today) and mandate.remaining >= needed
        return covered, mandate.revoked or mandate.remaining < needed

    def _move(self, employer, worker, amount, key, kind):
        transfer = {"from": employer.id, "to": worker.id, "amount": amount, "key": key, "day": self.today,
                    "kind": kind}
        self.transfers.append(transfer)
        self._seen[key] = transfer
        self._notify(employer, "debit" if kind != "salary" else "payment", amount)
        return transfer

    def _notify(self, employer, event, amount):
        self.notifications.append((employer.id, event, amount))
