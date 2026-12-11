"""Placement state machine (master bible §5 and §6).

Event-sourced: every change is an event, written to a hash-chained ledger, and the
state can be rebuilt by replaying them. The tier is recomputed from facts after each
event; the block status is read from the partner, never cached.

The agent only appears here as jobs in the outbox (calls to make, people to warn).
Nothing it says can raise a tier except through checked call evidence.

Money rules this file enforces, each one found by attacking an earlier version:
- one wage lock per listing, sized for every seat plus the fare, never shared by employer name;
- a lock counts as live only while it still covers what is unpaid to the workers who accepted;
- once wages are locked or a worker accepted, the pay terms cannot be changed or re-called;
- a fee the employer admitted on the call stays admitted;
- the promise is sealed when wages are locked, and the payday check reads the seal.
"""
import re
import unicodedata
from dataclasses import dataclass, field, replace

from ..compare.compare import Result
from ..gate.extras import biased_wording, brand_warning
from ..gate.payee import PayeeBook
from ..gate.rules import check
from ..khata.ledger import Khata
from ..lock.mock_partner import CAP_INR, Employer, PartnerError, Worker
from ..promise import causes, seal as sealing
from ..promise.records import Record
from ..tier import engine as t

BLOCK_DAYS = 6
NEW_EMPLOYER_INTERSTATE_CAP = 2
SWEEP_WINDOW_DAYS = 30
UNCHECKED_EXPIRY_DAYS = 7
CHECKIN_DAYS = (1, 7, 30)
COOLING_OFF_DAYS = 90
MAX_LISTINGS = 500
MAX_SEATS = 10
MAX_APPLICANTS = 200


class Refused(Exception):
    """The rules do not allow this action in the current state."""


def name_key(name):
    """'Acme Ltd' and 'ACME  ltd.' are one employer."""
    return re.sub(r"[^a-z0-9]+", " ", unicodedata.normalize("NFKC", str(name)).lower()).strip()


def _whole(value, name, minimum=0):
    if type(value) is not int or value < minimum:
        raise ValueError(f"{name} must be a whole number, {minimum} or more")
    return value


@dataclass(frozen=True)
class Job:
    kind: str
    to: str
    listing: str
    note: str = ""


@dataclass
class Placement:
    worker: str
    state: str = "APPLIED"
    consented_to_share: bool = False
    fare_paid: int = 0
    days_paid: int = 0
    promised_daily: int = 0
    recorded_days: set = field(default_factory=set)
    disputed_days: set = field(default_factory=set)
    refused_days: set = field(default_factory=set)


@dataclass
class ListingState:
    id: str
    employer: str
    posted_day: int
    daily_wage: int
    interstate: bool
    gate_fee: bool = False
    gate_amount: int | None = None
    hold_reason: str = ""
    consent_call: bool = False
    consent_record: bool = False
    call_done: bool = False
    compare: Result | None = None
    second_voter_flag: bool = False
    reports: set = field(default_factory=set)
    report_upheld: bool = False
    mismatch: bool = False
    safety_alert: bool = False
    block_revoked: bool = False
    placements: dict = field(default_factory=dict)
    text: str = ""
    seats: int = 1
    fare: int = 0
    promised_pay: int | None = None
    fee_admitted: bool = False
    payer: str | None = None
    mandate_key: str | None = None
    seal: object = None

    @property
    def block_needed(self):
        """Every seat's six days of wages and the fare home, locked in one block."""
        return self.seats * (self.daily_wage * BLOCK_DAYS + self.fare)


class Platform:
    def __init__(self, partner, anchors=None, payees=None):
        self.partner = partner
        self.book = Khata()
        self.anchors = anchors
        self.payees = payees if payees is not None else PayeeBook()
        self.listings = {}
        self.outbox = []
        self.proven_payers = set()
        self.strikes = {}
        self.records = {}
        self.questions = causes.QuestionBank()
        self.applications = []
        self.day = 0

    # --- tier ---------------------------------------------------------------

    def tier(self, listing_id):
        lst = self.listings[listing_id]
        live, cut = self._coverage(lst)
        shared = any(p.consented_to_share for p in lst.placements.values())
        expired = (not lst.call_done and self.day - lst.posted_day > UNCHECKED_EXPIRY_DAYS)
        compare = lst.compare
        if compare is not None and lst.fee_admitted and not compare.pre_wage_payment:
            compare = replace(compare, pre_wage_payment=True)
        facts = t.Facts(
            gate_fee=lst.gate_fee, call_done=lst.call_done, recording_consent=lst.consent_record,
            compare=compare, block_live=live and lst.call_done,
            block_revoked=lst.block_revoked or (cut and self._ever_locked(lst)),
            share_consent=shared, second_voter_flag=lst.second_voter_flag or bool(lst.hold_reason),
            open_reports=len(lst.reports), reviewed_report_upheld=lst.report_upheld,
            checkin_mismatch=lst.mismatch, safety_alert=lst.safety_alert)
        result = t.tier(facts)
        if expired and result == t.KACHCHA:
            return "EXPIRED"
        return result

    def _ever_locked(self, lst):
        return lst.mandate_key is not None

    def visible_to_workers(self, listing_id):
        return self.tier(listing_id) in (t.PAKKA, t.JAANCHA, t.KACHCHA)

    def terms_frozen(self, listing_id):
        """True once wages are locked or a worker has accepted: the pay terms can no longer move."""
        lst = self._listing(listing_id)
        return lst.mandate_key is not None or any(p.consented_to_share for p in lst.placements.values())

    def coverage(self, listing_id):
        """(covered, cut): does the lock still pay everything owed, and was it revoked or cut below that."""
        return self._coverage(self._listing(listing_id))

    def mandate(self, listing_id):
        lst = self._listing(listing_id)
        return self.partner.mandates.get(lst.mandate_key) if lst.mandate_key else None

    def outstanding(self, listing_id):
        """Rupees the lock must still be able to pay: unpaid fare and unpaid days for workers who accepted,
        plus the full amount for seats nobody has taken yet."""
        return self._outstanding(self._listing(listing_id))

    def _outstanding(self, lst):
        taken = [p for p in lst.placements.values() if p.consented_to_share]
        total = 0
        for p in taken:
            if lst.fare and not p.fare_paid:
                total += lst.fare
            wage = p.promised_daily or lst.daily_wage
            owed_days = BLOCK_DAYS - p.days_paid - len(p.refused_days)
            total += wage * max(0, owed_days)
        total += max(0, lst.seats - len(taken)) * (lst.daily_wage * BLOCK_DAYS + lst.fare)
        return total

    def _coverage(self, lst):
        if lst.mandate_key is None:
            return False, False
        return self.partner.block_status(Employer(lst.mandate_key), self._outstanding(lst))

    # --- events -------------------------------------------------------------

    def post(self, listing_id, employer, text, daily_wage, interstate=False, consent_call=True, consent_record=True,
             seats=1, fare=0):
        if not isinstance(listing_id, str) or not 0 < len(listing_id) <= 60:
            raise ValueError("a listing id is 1 to 60 characters")
        if not isinstance(employer, str) or not 0 < len(employer.strip()) <= 80:
            raise ValueError("an employer name is 1 to 80 characters")
        if not isinstance(text, str):
            raise ValueError("listing text must be text")
        _whole(daily_wage, "daily wage", 1)
        _whole(fare, "fare", 0)
        if type(seats) is not int or not 1 <= seats <= MAX_SEATS:
            raise ValueError(f"seats must be a whole number from 1 to {MAX_SEATS}")
        if seats * (daily_wage * BLOCK_DAYS + fare) > CAP_INR:
            raise Refused(f"{seats} seat(s) need more than the ₹{CAP_INR:,} wage lock allows; lower the seats or the wage")
        if listing_id in self.listings:
            raise Refused("listing id already used")
        if len(self.listings) >= MAX_LISTINGS:
            raise Refused("too many listings on this platform")
        screened = f"{employer}. {text}"
        known = self.payees.lookup(text, listing_id)
        found = check(screened)
        lst = ListingState(listing_id, employer.strip(), self.day, daily_wage, bool(interstate),
                           gate_fee=bool(found), gate_amount=found[0].amount if found else None,
                           hold_reason=brand_warning(screened) or biased_wording(screened) or (
                               known.reason() if known.hold else ""),
                           consent_call=bool(consent_call), consent_record=bool(consent_record),
                           text=text, seats=seats, fare=fare)
        self.listings[listing_id] = lst
        self.payees.observe(listing_id, lst.employer, text, lst.gate_fee)
        if not lst.gate_fee and consent_call:
            self.outbox.append(Job("employer_call", employer, listing_id))
        return self._record("post", listing_id, fee=lst.gate_fee, hold=lst.hold_reason)

    def call_completed(self, listing_id, result, daily_wage=None, promised_pay=None):
        lst = self._listing(listing_id)
        if not lst.consent_call:
            raise Refused("no consent for an AI call")
        if lst.gate_fee:
            raise Refused("listing is blocked at the fee gate")
        if self.terms_frozen(listing_id):
            raise Refused("a call cannot change a listing once wages are locked or a worker has accepted")
        if daily_wage is not None:
            _whole(daily_wage, "daily wage", 1)
            if lst.seats * (daily_wage * BLOCK_DAYS + lst.fare) > CAP_INR:
                raise Refused("the wage said on the call does not fit the ₹10,000 wage lock")
        if promised_pay is not None:
            _whole(promised_pay, "promised pay", 1)
        lst.call_done, lst.compare = True, result
        if result.pre_wage_payment:
            lst.fee_admitted = True  # only a person's review can clear it, never another call
        if daily_wage is not None:
            lst.daily_wage = daily_wage
        if promised_pay is not None:
            lst.promised_pay = promised_pay
        return self._record("call", listing_id, contradictions=list(result.contradictions),
                            unclear=list(result.unclear), fee=bool(result.pre_wage_payment),
                            promised_pay=lst.promised_pay, daily_wage=lst.daily_wage)

    def second_voter(self, listing_id, suspicious):
        """Can add a hold. There is no argument that removes one."""
        lst = self._listing(listing_id)
        lst.second_voter_flag = lst.second_voter_flag or bool(suspicious)
        return self._record("second_voter", listing_id, flag=lst.second_voter_flag)

    def apply(self, listing_id, worker, age):
        lst = self._listing(listing_id)
        if not isinstance(worker, str) or not worker:
            raise ValueError("a worker has a name")
        if type(age) is not int:
            raise ValueError("age is a whole number")
        if not self.visible_to_workers(listing_id):
            raise Refused("listing is not shown to workers")
        if lst.interstate and age < 18:
            raise Refused("18 or older for work away from home")
        if worker in lst.placements:
            raise Refused("already applied")
        if len(lst.placements) >= MAX_APPLICANTS:
            raise Refused("this listing has enough applicants")
        if sum(1 for p in lst.placements.values() if p.consented_to_share) >= lst.seats and lst.mandate_key:
            raise Refused("every seat on this listing is taken")
        lst.placements[worker] = Placement(worker)
        self.applications.append((self.day, lst.employer, worker, listing_id))
        return self._record("apply", listing_id, worker=worker)

    def block(self, listing_id, payer=None, promise=None):
        """The employer approves this in their own UPI app. `payer` is that account; it defaults to one that
        belongs to this listing alone, so a name typed by someone else can never share its lock or record."""
        lst = self._listing(listing_id)
        if lst.mandate_key is not None:
            raise Refused("wages are already locked for this listing")
        if self.tier(listing_id) != t.JAANCHA:
            raise Refused("only a checked listing can lock wages")
        payer = self._payer(payer, lst)
        self._check_cooling_off(payer)
        needed = lst.block_needed
        key = f"{payer}|{lst.id}"
        self.partner.block(Employer(key), needed)
        lst.payer, lst.mandate_key = payer, key
        self.employer_record(lst.employer).blocked()
        terms = {"employer": lst.employer, "daily_wage": lst.daily_wage, "in_hand": lst.promised_pay,
                 "seats": lst.seats, "fare": lst.fare, "block": needed}
        if promise:
            terms.update(promise)
        lst.seal = sealing.seal(terms)
        self.book.add({"event": "seal", "listing": listing_id, "day": self.day, "tier": self.tier(listing_id),
                       "code": lst.seal.code, "digest": lst.seal.digest, "promise": lst.seal.as_dict()})
        return self._record("block", listing_id, amount=needed)

    def share_consent(self, listing_id, worker):
        lst = self._listing(listing_id)
        placement = self._placement(lst, worker)
        covered, _ = self._coverage(lst)
        if not covered:
            raise Refused("details are shared only after wages are locked")
        if not placement.consented_to_share:
            if sum(1 for p in lst.placements.values() if p.consented_to_share) >= lst.seats:
                raise Refused("every seat on this listing is taken")
            placement.consented_to_share = True
            placement.promised_daily = lst.daily_wage  # what the worker accepted is what they are paid
        return self._record("share_consent", listing_id, worker=worker)

    def pay_fare(self, listing_id, worker, fare):
        lst = self._listing(listing_id)
        placement = self._placement(lst, worker)
        if self.tier(listing_id) != t.PAKKA or not placement.consented_to_share:
            raise Refused("fare is paid only on a locked job the worker accepted")
        if placement.fare_paid:
            raise Refused("fare already paid")
        if type(fare) is not int or fare <= 0 or fare != lst.fare:
            raise Refused("the fare must be the amount locked for it when the wages were locked")
        if lst.interstate and lst.payer not in self.proven_payers:
            active = sum(1 for other in self.listings.values() if other.payer == lst.payer
                         for p in other.placements.values() if p.state in ("TRAVELLING", "WORKING"))
            if active >= NEW_EMPLOYER_INTERSTATE_CAP:
                raise Refused("new out-of-state employer: at most 2 active workers")
        if self._busy(worker):
            raise Refused("one active trip at a time")
        # A completed debit cannot be revoked, unlike the block.
        self.partner.debit(Employer(lst.mandate_key), Worker(worker), fare, f"{listing_id}:{worker}:fare", "fare")
        placement.fare_paid, placement.state = fare, "TRAVELLING"
        self.employer_record(lst.employer).fare()  # a fare really paid raises the starting point, once
        return self._record("fare", listing_id, worker=worker, amount=fare)

    def morning_of_travel(self, listing_id, worker):
        lst = self._listing(listing_id)
        self._placement(lst, worker)
        live, _ = self._coverage(lst)
        if not live:
            lst.block_revoked = True
            self.outbox.append(Job("do_not_travel", worker, listing_id, "keep the fare"))
        self._record("travel_check", listing_id, worker=worker, live=live)
        return live

    def day_worked(self, listing_id, worker, day, checked_in, disputed=False):
        """A missed check-in never costs a wage; a dispute goes to a person."""
        if type(day) is not int or day < 1:
            raise Refused("a day is a whole number from 1")
        lst = self._listing(listing_id)
        placement = self._placement(lst, worker)
        if placement.state not in ("TRAVELLING", "WORKING", "APPLIED") or not placement.consented_to_share:
            raise Refused("no active placement")
        if lst.interstate and not placement.fare_paid:
            raise Refused("the worker does not travel before the fare is paid")
        if day in placement.recorded_days:
            raise Refused("that day is already recorded")
        placement.state = "WORKING"
        placement.recorded_days.add(day)
        paid = 0
        if disputed:
            placement.disputed_days.add(day)
            self.outbox.append(Job("human_review", "ops", listing_id, f"day {day} disputed"))
        elif day <= BLOCK_DAYS:
            paid = self._pay_day(lst, placement, day)
        if day in CHECKIN_DAYS:
            self.outbox.append(Job(f"worker_call_day{day}", worker, listing_id))
        return self._record("day", listing_id, worker=worker, day=day, checked_in=bool(checked_in),
                            disputed=bool(disputed), paid=paid)

    def resolve_day(self, listing_id, worker, day, pay):
        """A person decides a disputed day: pay the wage out of the lock, or refuse it."""
        lst = self._listing(listing_id)
        placement = self._placement(lst, worker)
        if day not in placement.disputed_days:
            raise Refused("that day is not waiting for a decision")
        placement.disputed_days.discard(day)
        paid = 0
        if pay:
            paid = self._pay_day(lst, placement, day)
        else:
            placement.refused_days.add(day)
        return self._record("day_resolved", listing_id, worker=worker, day=day, paid=paid, upheld=bool(pay))

    def _pay_day(self, lst, placement, day):
        try:
            self.partner.debit(Employer(lst.mandate_key), Worker(placement.worker),
                               placement.promised_daily or lst.daily_wage, f"{lst.id}:{placement.worker}:day{day}")
        except PartnerError:
            lst.mismatch = True
            return 0
        placement.days_paid += 1
        return placement.promised_daily or lst.daily_wage

    def checkin(self, listing_id, worker, day, documents_taken=False, pay_matches=None, family=None):
        lst = self._listing(listing_id)
        self._placement(lst, worker)
        if documents_taken:
            for other in self._family(lst):
                other.safety_alert = True
            if family:
                self.outbox.append(Job("family_sms", family, listing_id, "phone or ID reported taken"))
            self.outbox.append(Job("helpline_options", worker, listing_id))
        if pay_matches is False:
            # A mismatch flags the employer, never the worker.
            for other in self._family(lst):
                other.mismatch = True
        return self._record("checkin", listing_id, worker=worker, day=day,
                            documents_taken=bool(documents_taken), pay_matches=pay_matches)

    def payday(self, listing_id, worker, promised, result, credited=None, employer_entry=None, worker_answer=None):
        """The settled payday check goes on the ledger, so it can be used as evidence."""
        lst = self._listing(listing_id)
        self._placement(lst, worker)
        return self._record("payday", listing_id, worker=worker, promised=_whole(promised, "promised pay"),
                            result=str(result), credited=credited, employer_entry=employer_entry,
                            worker_answer=worker_answer)

    def day30_confirmed(self, listing_id, worker, paid_as_promised):
        lst = self._listing(listing_id)
        placement = self._placement(lst, worker)
        if placement.state == "CLOSED":
            raise Refused("this placement is already closed")
        if paid_as_promised and not self._backed_full_payday(listing_id, worker):
            raise Refused("paid as promised needs a settled payday with a bank record")
        placement.state = "CLOSED"
        if paid_as_promised:
            if lst.payer:
                self.proven_payers.add(lst.payer)
            self.outbox.append(Job("invoice_success_fee", lst.employer, listing_id))
        else:
            lst.mismatch = True
            if lst.payer:
                self._strike(lst.payer, "pay did not match the promise")
        self.employer_record(lst.employer).outcome(bool(paid_as_promised))
        return self._record("day30", listing_id, worker=worker, paid_as_promised=bool(paid_as_promised))

    def _backed_full_payday(self, listing_id, worker):
        for row in self.book.rows:
            e = row["entry"]
            if (e.get("event") == "payday" and e.get("listing") == listing_id and e.get("worker") == worker
                    and e.get("result") == "FULL" and e.get("credited") is not None):
                return True
        return False

    def employer_record(self, employer):
        key = name_key(employer)
        if key not in self.records:
            self.records[key] = Record.new()
        return self.records[key]

    def broken_promise(self, listing_id, worker, answer, evidence, trade, item=""):
        """The cause call after a short pay or an exit. Code routes it, never the agent."""
        lst = self._listing(listing_id)
        self._placement(lst, worker)
        route = causes.route(answer, evidence, trade, item)
        if "hold_listing" in route.actions:
            for other in self._family(lst):
                other.mismatch = True
        if route.lower_record and route.cause in ("pay_less", "deduction"):
            self.employer_record(lst.employer).outcome(False)
        self.questions.learn(trade, route.new_question)
        for action in route.actions:
            if action in ("plan_return", "tell_employer", "complaint_sheet", "lower_sathi",
                          "lower_vouchers_or_description", "add_fee_pattern", "add_risk_example"):
                target = worker if action in ("plan_return", "complaint_sheet") else lst.employer
                self.outbox.append(Job(action, target, listing_id, route.cause))
        # The raw answer stays private: the ledger keeps only the routed cause.
        self._record("cause", listing_id, worker=worker, cause=route.cause)
        return route

    def report_fee(self, listing_id, reporter):
        lst = self._listing(listing_id)
        if reporter not in lst.placements:
            raise Refused("only a worker who applied to this listing can report it")
        first = not lst.reports
        lst.reports.add(reporter)
        self.payees.report(listing_id, reporter, lst.text)
        if first:
            self._sweep(lst.employer, listing_id)
        return self._record("report", listing_id, reporter=reporter, independent=len(lst.reports))

    def block_revoked_by_employer(self, listing_id):
        lst = self._listing(listing_id)
        if lst.mandate_key is None:
            raise Refused("no wages are locked on this listing")
        self.partner.user_revoke(Employer(lst.mandate_key))
        lst.block_revoked = True
        if any(p.consented_to_share for p in lst.placements.values()):
            self._strike(lst.payer, "cancelled the lock after a worker accepted")
        self._sweep(lst.employer, listing_id)
        return self._record("revoke", listing_id)

    def edit(self, listing_id, text):
        """A changed listing is screened again. A fee found once is never edited away."""
        lst = self._listing(listing_id)
        if self.terms_frozen(listing_id):
            raise Refused("a listing cannot be changed once wages are locked or a worker has accepted")
        if not isinstance(text, str):
            raise ValueError("listing text must be text")
        screened = f"{lst.employer}. {text}"
        found = check(screened)
        if found and not lst.gate_fee:
            lst.gate_amount = found[0].amount
        lst.gate_fee = lst.gate_fee or bool(found)
        known = self.payees.lookup(text, listing_id)
        lst.hold_reason = lst.hold_reason or brand_warning(screened) or biased_wording(screened) or (
            known.reason() if known.hold else "")
        lst.text = text
        self.payees.observe(listing_id, lst.employer, text, lst.gate_fee)
        return self._record("edit", listing_id)

    def review(self, listing_id, upheld):
        """A person, not the agent, closes a hold."""
        lst = self._listing(listing_id)
        tier = self.tier(listing_id)
        misheard_fee = (tier == t.BAND and lst.fee_admitted and not upheld and not lst.gate_fee
                        and lst.mandate_key is None and not lst.report_upheld)
        if tier != t.RUKA and not misheard_fee:
            raise Refused("nothing is waiting for review on this listing")
        if misheard_fee:
            # The desk heard the call and the employer did not mean it: a fresh call is needed.
            lst.fee_admitted, lst.call_done, lst.compare = False, False, None
        elif upheld:
            lst.report_upheld = True
            if lst.payer:
                self._strike(lst.payer, "a report about asking money was upheld")
        else:
            lst.reports.clear()
            lst.second_voter_flag = False
            lst.hold_reason = ""
            for other in self._family(lst):
                other.mismatch = other.safety_alert = False
        return self._record("review", listing_id, upheld=bool(upheld))

    def advance_days(self, days):
        if type(days) is not int or days < 0:
            raise Refused("time only moves forward, in whole days")
        self.day += days
        self.partner.today += days

    # --- helpers ------------------------------------------------------------

    def _payer(self, payer, lst):
        if payer is None:
            return f"payer:{lst.id}"
        if not isinstance(payer, str) or not re.fullmatch(r"[A-Za-z0-9._@-]{3,60}", payer):
            raise ValueError("a payer reference is 3 to 60 letters, digits or . _ @ -")
        return f"payer:{payer.lower()}"

    def _strike(self, payer, why):
        record = self.strikes.setdefault(payer, {"count": 0, "day": self.day, "why": why})
        record.update(count=record["count"] + 1, day=self.day, why=why)

    def _check_cooling_off(self, payer):
        record = self.strikes.get(payer)
        if record and self.day - record["day"] < COOLING_OFF_DAYS:
            left = COOLING_OFF_DAYS - (self.day - record["day"])
            raise Refused(f"this payer is in a cooling-off for {left} more days ({record['why']})")

    def _family(self, lst):
        """Listings held together after a safety or pay report: the same payer once locked, and any other
        listing under the same normalised name that has no payer yet. A locked listing with its own payer is
        never swept in by a name someone else typed."""
        key = name_key(lst.employer)
        return [other for other in self.listings.values()
                if other is lst or (lst.payer and other.payer == lst.payer)
                or (other.payer is None and name_key(other.employer) == key)]

    def _sweep(self, employer, listing_id):
        warned = {job.to for job in self.outbox if job.kind == "warning" and job.listing == listing_id}
        for day, name, worker, _ in self.applications:
            if name_key(name) == name_key(employer) and self.day - day <= SWEEP_WINDOW_DAYS and worker not in warned:
                warned.add(worker)
                self.outbox.append(Job("warning", worker, listing_id, "reported employer"))

    def _busy(self, worker):
        return any(p.worker == worker and p.state == "TRAVELLING"
                   for lst in self.listings.values() for p in lst.placements.values())

    def _listing(self, listing_id):
        if listing_id not in self.listings:
            raise Refused("no such listing")
        return self.listings[listing_id]

    def _placement(self, lst, worker):
        if worker not in lst.placements:
            raise Refused("this worker has not applied")
        return lst.placements[worker]

    def _record(self, event, listing_id, **details):
        tier = self.tier(listing_id)
        self.book.add({"event": event, "listing": listing_id, "day": self.day, "tier": tier, **details})
        if self.anchors is not None:
            self.anchors.publish(self.day, self.book)
        return tier
