"""One shared, in-memory PAKKA for the screens. Every rule lives in the core; this only adapts it.

There is no sign-in: the demo runs on one machine and every screen is open to whoever sits there. The
desk, employer and worker screens are separate pages, not separate permissions. A real deployment needs
real accounts (a UPI mandate identifies the employer; a phone number identifies the worker) before the
desk actions (`review`, `resolve_day`) and the employer actions are safe to expose.
All employers, the worker, costs and money are SIMULATED.
"""
import dataclasses
import json
import pathlib
import re

from ..call.questions import plan
from ..call.session import Call, Turn
from ..compare.compare import Listing
from ..gate.extras import biased_wording, brand_warning
from ..gate.rules import check
from ..khata import anchor, complaint, ledger as khata, receipt
from ..lock.mock_partner import CAP_INR, Employer, MockPartner, PartnerError, Worker
from ..placement.machine import BLOCK_DAYS, Platform, Refused
from ..promise import causes
from ..promise.returns import propose
from ..sach.card import Costs, sach_card
from ..tier import engine as t
from ..trust.codeword import CodeWords

ROOT = pathlib.Path(__file__).resolve().parents[2]
WORKER, WORKER_AGE, FARE = "Ravi", 22, 600
WORKING_DAYS = 26
MAX_LISTINGS = 60   # the demo keeps everything in memory, so it holds a bounded amount
MAX_DAYS = 60
MAX_LEDGER_ROWS = 5000
MAX_DAILY = (CAP_INR - FARE) // BLOCK_DAYS  # six days plus the fare must fit one ₹10,000 lock
NAME = re.compile(r"[\w .,&'()/-]{1,40}")

PLACES = {
    "bahraich": ("Bahraich", False, 4.0, Costs(food=1000, local_travel=500, phone=340)),
    "ludhiana": ("Ludhiana, Punjab", True, 900.0,
                 Costs(room=1000, food=3500, local_travel=900, phone=400, trips_home_per_year=3,
                       round_trip_fare=2340)),
}
TRADES = ("electrical", "factory", "shop", "dhaba")

SEED = (
    {"id": "electricals", "employer": "Demo Electricals", "title": "Wiring helper", "trade": "electrical",
     "place": "bahraich", "in_hand": 9000, "room_free": False, "leave_days": 10,
     "text": "Wiring helper. ₹9,500 mahina, ₹500 katega khane ka. Haath mein ₹9,000. Koi fees nahi."},
    {"id": "ludhiana", "employer": "Ludhiana factory", "title": "Packing, with room", "trade": "factory",
     "place": "ludhiana", "in_hand": 14000, "room_free": True, "leave_days": 0,
     "text": "Ludhiana factory, ₹14,000 + OT, rehna free."},
    {"id": "knitwear", "employer": "Demo Knitwear", "title": "Machine helper", "trade": "factory",
     "place": "ludhiana", "in_hand": 12500, "room_free": False, "leave_days": 5,
     "text": "Machine helper, ₹12,500 haath mein. Koi fees nahi."},
    {"id": "quickkart", "employer": "QuickKart Staffing", "title": "Packing job", "trade": "factory",
     "place": "ludhiana", "in_hand": 16000, "room_free": False, "leave_days": 0,
     "text": "Packing job ₹16,000. Joining ke time uniform ka ₹1,500 jama karna hoga."},
)


def _clean_answers(listing):
    """A seeded employer who already answered the call, matching the listing."""
    call = Call(plan(listing["trade"], causes.QuestionBank()), consent_record=True)
    said = {"in_hand": f"{listing['in_hand']} haath mein", "pre_wage_payment": "nahi", "position_open": "haan",
            "festival_leave_days": f"{listing['leave_days']} din"}
    while not call.done:
        if call.awaiting_readback:
            call.keypress("1")
        else:
            call.answer(said.get(call.current.field, "theek"))
    return call


class Service:
    def __init__(self, seeded=True):
        self.partner = MockPartner()
        self.anchors = anchor.AnchorLog()
        self.platform = Platform(self.partner, anchors=self.anchors)
        self.words = CodeWords()
        self.info = {}
        self.calls = {}
        self.call_log = {}
        self.said = {}
        self.paydays = {}
        self.next_listing = 1
        if seeded:
            for listing in SEED:
                self._add(dict(listing))
            self.calls["electricals"] = call = _clean_answers(self.info["electricals"])
            self._finish_call("electricals", call)

    # --- actions -------------------------------------------------------------

    def post(self, employer, title, trade, place, in_hand, leave_days, room_free, text, consent_record):
        if trade not in TRADES or place not in PLACES:
            raise ValueError("choose a trade and a place from the list")
        self._room()
        if len(self.info) >= MAX_LISTINGS:
            raise Refused("this demo holds at most 60 listings; reset it from the review desk")
        for label, value in (("employer", employer), ("title", title)):
            if not isinstance(value, str) or not NAME.fullmatch(value.strip()):
                raise ValueError(f"the {label} may use letters, digits and . , & ' ( ) / - only, up to 40 characters")
        listing_id = f"new{self.next_listing}"
        self._add({"id": listing_id, "employer": employer.strip(), "title": title.strip(), "trade": trade,
                   "place": place, "in_hand": in_hand, "leave_days": leave_days, "room_free": bool(room_free),
                   "text": text}, consent_record)
        self.next_listing += 1
        return listing_id

    def start_call(self, listing_id):
        info, state = self._info(listing_id), self.platform.listings[listing_id]
        if state.gate_fee:
            raise Refused("a listing that asks for money is not called")
        if state.fee_admitted:
            raise Refused("the employer said the worker must pay; only a person at the desk can reopen this")
        if self.platform.terms_frozen(listing_id):
            raise Refused("the pay terms are fixed once wages are locked or a worker has accepted")
        old = self.calls.get(listing_id)
        if old is not None and old.done:
            self.call_log.setdefault(listing_id, []).append(old)
        place = PLACES[info["place"]]
        call = Call(plan(info["trade"], self.platform.questions, interstate=place[1],
                         room_offered=place[1] or bool(info["room_free"])), consent_record=state.consent_record)
        self.calls[listing_id] = call

    def call_reply(self, listing_id, text=None, key=None):
        call = self._call(listing_id)
        prompt = call.prompt()
        if key is not None:
            call.keypress(key)
        else:
            call.answer(text)
        call.turns.insert(len(call.turns) - 1, Turn("agent", prompt))
        if call.done:
            self._finish_call(listing_id, call)

    def call_skip(self, listing_id):
        call = self._call(listing_id)
        call.skip()
        if call.done:
            self._finish_call(listing_id, call)

    def call_keypad(self, listing_id):
        self._call(listing_id).fall_back_to_keypress()

    def match_listing(self, listing_id):
        """The employer rewrites the listing to what they said on the call."""
        info, call = self._info(listing_id), self.calls.get(listing_id)
        state = self.platform.listings[listing_id]
        if call is None or not call.done:
            raise Refused("finish the call first")
        if state.fee_admitted:
            raise Refused("the employer said the worker must pay; the listing cannot be rewritten around that")
        if self.platform.terms_frozen(listing_id):
            raise Refused("the pay terms are fixed once wages are locked or a worker has accepted")
        pay, room = call.answers.get("in_hand"), call.answers.get("room_charge")
        if pay is None or not pay.keypress:
            raise Refused("the pay figure was not confirmed on the call")
        text = f"{info['title']}. ₹{pay.value} haath mein." + (
            f" Room, bijli aur paani ka ₹{room.value}." if room is not None and room.value else "")
        self.platform.edit(listing_id, text)  # screens the new text first; nothing below runs if it is refused
        info["in_hand"] = pay.value
        info["room_free"] = bool(room is not None and room.confident and room.value == 0)
        info["text"] = text
        self._finish_call(listing_id, call)

    def interested(self, listing_id):
        self._info(listing_id)
        self.platform.apply(listing_id, WORKER, WORKER_AGE)

    def lock(self, listing_id, payer=None):
        info = self._info(listing_id)
        promise = {"title": info["title"], "room_free": bool(info["room_free"]), "leave_days": info["leave_days"],
                   "listed_pay": info["in_hand"]}
        self.platform.block(listing_id, payer=payer, promise=promise)

    def accept(self, listing_id):
        self.platform.share_consent(listing_id, WORKER)

    def fare(self, listing_id):
        self.platform.pay_fare(listing_id, WORKER, FARE)

    def revoke(self, listing_id):
        self._info(listing_id)
        self.platform.block_revoked_by_employer(listing_id)

    def work_day(self, listing_id, checked_in, disputed):
        placement = self._placement(listing_id)
        self._room()
        day = max(placement.recorded_days, default=0) + 1
        if day > MAX_DAYS:
            raise Refused("a record holds up to 60 days")
        self.platform.day_worked(listing_id, placement.worker, day, checked_in, disputed)

    def resolve_day(self, listing_id, day, pay):
        """The desk decides a day the employer disputed."""
        placement = self._placement(listing_id)
        self.platform.resolve_day(listing_id, placement.worker, day, pay)

    def documents_taken(self, listing_id):
        self._placement(listing_id)
        self.platform.checkin(listing_id, WORKER, 1, documents_taken=True, family="family contact")

    def employer_pay_entry(self, listing_id, amount, by_upi):
        """The employer says what they paid. A payment made by UPI moves through the partner, and only that
        movement counts as a bank record; a typed figure for cash is the employer's word, nothing more."""
        pay = self._payday(listing_id)
        if "employer" in pay:
            raise Refused("the employer has already filed for this payday")
        if type(amount) is not int or amount < 0:
            raise ValueError("amount must be whole rupees, zero or more")
        state = self.platform.listings[listing_id]
        if by_upi and amount > 0:
            self.partner.pay_salary(Employer(state.payer), Worker(WORKER), amount, f"{listing_id}:{WORKER}:salary")
        pay.update(employer=amount, by_upi=bool(by_upi))
        self._settle(listing_id)

    def worker_pay_answer(self, listing_id, answer):
        if answer not in ("full", "less", "not_yet"):
            raise ValueError("choose 1, 2 or 3")
        pay = self._payday(listing_id)
        if "worker" in pay:
            raise Refused("you have already answered for this payday")
        pay["worker"] = answer
        self._settle(listing_id)

    def cause(self, listing_id, answer, item):
        pay = self.paydays.get(listing_id, {})
        if "result" not in pay:
            raise Refused("this can be answered once the payday is settled")
        if pay.get("cause_done"):
            raise Refused("this has already been answered")
        evidence = causes.Evidence(ledger_short=pay["result"] in (khata.SHORT, khata.UNPAID, khata.DISPUTED))
        info = self._info(listing_id)
        item = re.sub(r"[^\w ]", "", str(item))[:30].strip()
        if check(item):
            item = ""
        route = self.platform.broken_promise(listing_id, WORKER, answer, evidence, info["trade"], item)
        pay["cause_done"] = True
        pay["route"] = route.cause

    def report(self, listing_id):
        self._info(listing_id)
        self.platform.report_fee(listing_id, WORKER)

    def review(self, listing_id, upheld):
        self._info(listing_id)
        self.platform.review(listing_id, upheld)

    # --- views ---------------------------------------------------------------

    def worker_view(self):
        jobs = []
        for listing_id in self.info:
            state = self.platform.listings[listing_id]
            visible = self.platform.visible_to_workers(listing_id)
            if not visible and state.placements.get(WORKER) is None:
                continue
            view = self._job(listing_id)
            view["ledger"] = self._my_days(listing_id)
            jobs.append(view)
        jobs.sort(key=lambda j: (j["tier"] != t.PAKKA, -j["card"]["keep"], -j["leave_days"]))
        warnings = [j.listing for j in self.platform.outbox if j.kind in ("warning", "do_not_travel") and j.to == WORKER]
        return {"worker": WORKER, "code_word": self.words.issue(WORKER), "jobs": jobs,
                "warned": sorted({self.info[i]["employer"] for i in warnings}), "causes": self._causes()}

    def employer_view(self):
        jobs = []
        for listing_id in self.info:
            job = self._job(listing_id)
            job["record"] = self.platform.employer_record(self.info[listing_id]["employer"]).summary()
            call = self.calls.get(listing_id)
            job["call"] = None if call is None else {
                "done": call.done, "prompt": call.prompt(), "keypad": call.keypress_mode,
                "readback": call.awaiting_readback,
                "kind": None if call.done else call.current.kind,
                "turns": [{"who": turn.speaker, "said": turn.text} for turn in call.turns],
            }
            # Double-blind: the worker's answer is not shown until both sides have filed. What the worker said
            # about why (the cause) is never shown to the employer.
            job["employer_filed"] = "employer" in self.paydays.get(listing_id, {})
            jobs.append(job)
        return {"jobs": jobs, "trades": list(TRADES), "places": {k: v[0] for k, v in PLACES.items()}}

    def board_view(self):
        # Block debits leave from the mandate key; a payday by UPI leaves from the payer.
        names = {key: self.info[i]["employer"] for i, lst in self.platform.listings.items()
                 for key in (lst.mandate_key, lst.payer) if key}
        flows = [{"from": names.get(x["from"], "an employer"), "to": x["to"], "amount": x["amount"],
                  "kind": x["kind"]} for x in self.partner.transfers]
        blocked = [{"employer": self.info[i]["employer"], "amount": lst.gate_amount}
                   for i, lst in self.platform.listings.items() if lst.gate_fee]
        events = [self._event(row["entry"]) for row in self.platform.book.rows if row["entry"]["event"] != "seal"]
        return {"flows": flows, "blocked": blocked, "events": events[::-1][:14],
                "listings": [{"employer": self.info[i]["employer"], "title": self.info[i]["title"],
                              "tier": self._tier_label(i),
                              "record": self.platform.employer_record(self.info[i]["employer"]).summary()} for i in self.info],
                "questions": {trade: self.platform.questions.for_trade(trade) for trade in TRADES
                              if self.platform.questions.for_trade(trade)},
                "ledger": {"rows": len(self.platform.book.rows), "head": self.platform.book.head,
                           "intact": self.platform.book.verify() is None,
                           "anchored": self.anchors.check(self.platform.book).status}}

    def desk_view(self):
        held = []
        for listing_id, lst in self.platform.listings.items():
            tier = self.platform.tier(listing_id)
            if tier != t.RUKA and not (lst.fee_admitted and tier == t.BAND and lst.mandate_key is None
                                       and not lst.gate_fee and not lst.report_upheld):
                continue
            why = []
            if lst.fee_admitted:
                why.append("the employer said on the call that the worker must pay")
            if lst.reports:
                why.append(f"{len(lst.reports)} report of money being asked")
            if lst.mismatch:
                why.append("what happened did not match what was promised")
            if lst.safety_alert:
                why.append("a worker said their phone or ID was taken")
            if lst.hold_reason:
                why.append(lst.hold_reason)
            if lst.second_voter_flag:
                why.append("the second check found unusual wording")
            if lst.compare is not None and lst.compare.cuts_over_half:
                why.append("deductions are more than half the wage")
            held.append({"id": listing_id, "employer": lst.employer, "title": self.info[listing_id]["title"],
                         "why": why, "text": self.info[listing_id]["text"]})
        disputes = [{"listing": listing_id, "employer": self.info[listing_id]["employer"],
                     "title": self.info[listing_id]["title"], "day": day}
                    for listing_id, lst in self.platform.listings.items()
                    for placement in lst.placements.values() for day in sorted(placement.disputed_days)]
        queue = [{"kind": job.kind.replace("_", " "), "to": job.to, "listing": self.info[job.listing]["title"],
                  "employer": self.info[job.listing]["employer"], "note": job.note}
                 for job in self.platform.outbox][::-1][:20]
        return {"held": held, "disputes": disputes, "queue": queue}

    def sheet(self, listing_id):
        info = self._info(listing_id)
        said = self.said.get(listing_id, "")
        data = complaint.sheet(self.platform.book, listing_id, WORKER, self._daily(info), said, anchors=self.anchors)
        return {"text": complaint.text(data), "receipt": data["receipt"]}

    def proof_view(self):
        path = ROOT / "metrics.json"
        if not path.exists():
            return {"metrics": None}
        return {"metrics": json.loads(path.read_text(encoding="utf-8"))}

    def anchors_text(self):
        """The published `day size root` lines, exactly what receipt.py reads."""
        return "".join(f"{d} {s} {r}\n" for d, s, r in self.anchors.entries)

    def screen(self, text):
        found = check(text)
        known = self.platform.payees.lookup(text)
        return {"fee": bool(found), "amount": found[0].amount if found else None,
                "span": found[0].matched_span if found else "",
                "known_payee": known.reason() if known.hold else "",
                "warning": brand_warning(text) or biased_wording(text)}

    # --- helpers -------------------------------------------------------------

    def _add(self, info, consent_record=True):
        place = PLACES[info["place"]]
        self.platform.post(info["id"], info["employer"], info["text"], self._daily(info), interstate=place[1],
                           consent_record=consent_record, fare=FARE)
        self.info[info["id"]] = info

    def _daily(self, info):
        # Six days and the fare must fit the ₹10,000 block limit.
        return min(MAX_DAILY, max(1, round(info["in_hand"] / WORKING_DAYS)))

    def _finish_call(self, listing_id, call):
        info, state = self.info[listing_id], self.platform.listings[listing_id]
        if not state.consent_call or state.gate_fee:
            return
        result = call.result(Listing(info["in_hand"], info["room_free"], leave_days=info["leave_days"]))
        self.platform.call_completed(listing_id, result, daily_wage=self._daily(info), promised_pay=info["in_hand"])
        room, leave = call.answers.get("room_charge"), call.answers.get("festival_leave_days")
        in_hand = call.answers.get("in_hand")
        self.said[listing_id] = in_hand.span if in_hand is not None else ""
        self.said[f"{listing_id}:facts"] = {
            "room": room.value if room is not None and room.confident else None,
            "leave": leave.value if leave is not None and leave.confident else None}

    def _room(self):
        if len(self.platform.book.rows) >= MAX_LEDGER_ROWS:
            raise Refused("this demo's ledger is full; reset it from the review desk")

    def _tier_label(self, listing_id):
        return t.LABEL.get(self.platform.tier(listing_id), "Expired")

    def _job(self, listing_id):
        info, state = self.info[listing_id], self.platform.listings[listing_id]
        name, interstate, km, costs = PLACES[info["place"]]
        checked = bool(state.call_done and state.compare and "in_hand" not in state.compare.unclear)
        pay = state.promised_pay or info["in_hand"]
        facts = self.said.get(f"{listing_id}:facts", {})
        if checked and facts.get("room") is not None:
            costs = dataclasses.replace(costs, room=facts["room"])
        leave = info["leave_days"]
        if checked and facts.get("leave") is not None:
            leave = min(leave, facts["leave"])
        card = sach_card(pay, costs, checked=checked, festivals=[("Chhath", 5, 6)], leave_days=leave,
                         interstate=interstate)
        mine = state.placements.get(WORKER)
        paid = self.paydays.get(listing_id, {})
        covered, _ = self.platform.coverage(listing_id)
        mandate = self.platform.mandate(listing_id)
        returns = None
        if mine is not None and mine.state == "WORKING" and not paid.get("route") == "private":
            proposal = propose(state.employer, not state.mismatch, 35, 10, 25, [])
            returns = None if proposal is None else {"day": proposal.starts_day}
        return {
            "id": listing_id, "employer": info["employer"], "title": info["title"], "trade": info["trade"],
            "place": name, "km": km, "interstate": interstate, "text": info["text"], "listed_pay": info["in_hand"],
            "promised_pay": pay, "leave_days": leave, "tier": self.platform.tier(listing_id),
            "label": self._tier_label(listing_id), "checked": checked, "fee": state.gate_fee,
            "contradictions": list(state.compare.contradictions) if state.compare else [],
            "unclear": list(state.compare.unclear) if state.compare else [],
            "card": {"keep": card.keep, "lines": [list(line) for line in card.lines],
                     "warnings": list(card.warnings)},
            "block_needed": state.block_needed, "locked": bool(covered and mandate is not None),
            "seal": None if state.seal is None else {"code": state.seal.code, "digest": state.seal.digest},
            "applied": mine is not None, "accepted": bool(mine and mine.consented_to_share),
            "fare_paid": mine.fare_paid if mine else 0, "working": bool(mine and mine.state == "WORKING"),
            "fare": FARE, "block_days": BLOCK_DAYS,
            "worker_filed": "worker" in paid, "pay_result": paid.get("result"),
            "cause_done": bool(paid.get("cause_done")), "return_plan": returns,
            "disputed_days": sorted(mine.disputed_days) if mine else [],
        }

    def _my_days(self, listing_id):
        return [{"day": r["entry"]["day"], "paid": r["entry"]["paid"], "disputed": r["entry"]["disputed"],
                 "checked_in": r["entry"]["checked_in"], "hash": r["hash"][:12]}
                for r in self.platform.book.rows
                if r["entry"]["event"] == "day" and r["entry"]["listing"] == listing_id]

    def _causes(self):
        return {number: key for number, (key, _) in causes.OPTIONS.items()}

    def _event(self, entry):
        """Structured so the screen can bold the name and nothing typed by an employer is read as markup."""
        who = self.info[entry["listing"]]["employer"]
        event = entry["event"]
        phrases = {
            "post": "posted a job", "call": "answered the check call", "apply": "got an interested worker",
            "block": f"locked ₹{entry.get('amount')} in their own account", "share_consent": "was accepted by the worker",
            "fare": f"paid the ₹{entry.get('amount')} fare before travel", "day": f"day {entry.get('day')} recorded",
            "day_resolved": f"day {entry.get('day')} decided by a person",
            "checkin": "was named in a worker check-in", "report": "was reported for asking money",
            "revoke": "cancelled the locked amount", "review": "was reviewed by a person", "edit": "changed the listing",
            "cause": "had a broken promise explained", "travel_check": "was checked on the morning of travel",
            "day30": "reached day 30", "second_voter": "was held by the second check",
            "payday": f"payday checked: {str(entry.get('result', '')).lower()}",
        }
        return {"who": who, "what": phrases.get(event, event), "now": t.LABEL.get(entry["tier"], "Expired")}

    def _info(self, listing_id):
        if not isinstance(listing_id, str) or listing_id not in self.info:
            raise ValueError("no such job")
        return self.info[listing_id]

    def _call(self, listing_id):
        self._info(listing_id)
        call = self.calls.get(listing_id)
        if call is None or call.done:
            raise Refused("there is no call in progress")
        return call

    def _placement(self, listing_id):
        self._info(listing_id)
        placement = self.platform.listings[listing_id].placements.get(WORKER)
        if placement is None or not placement.consented_to_share:
            raise Refused("the worker has not accepted this job")
        return placement

    def _payday(self, listing_id):
        placement = self._placement(listing_id)
        if placement.state != "WORKING":
            raise Refused("no days have been worked yet")
        pay = self.paydays.setdefault(listing_id, {})
        if "result" in pay:
            raise Refused("this payday is already settled")
        return pay

    def _lock_paid(self, listing_id):
        return sum(r["entry"]["paid"] for r in self.platform.book.rows
                   if r["entry"].get("event") in ("day", "day_resolved") and r["entry"].get("listing") == listing_id
                   and r["entry"].get("worker") == WORKER)

    def _settle(self, listing_id):
        pay = self.paydays[listing_id]
        if "worker" not in pay or "employer" not in pay:
            return
        state = self.platform.listings[listing_id]
        # The promise is what was sealed when wages were locked, not what a later call or edit says.
        promised = (state.seal.get("in_hand") if state.seal else None) or self.info[listing_id]["in_hand"]
        # Wages the lock already paid count toward the promise; the payday payment covers the rest.
        due = promised - self._lock_paid(listing_id)
        credited = self.partner.credited(Worker(WORKER), f"{listing_id}:{WORKER}:salary") if pay["by_upi"] else None
        entry = None if pay["by_upi"] else pay["employer"]
        if due > 0:
            pay["result"] = khata.payday(due, pay["worker"], employer_entry=entry, upi_credit=credited)
        else:
            pay["result"] = khata.FULL if pay["worker"] in ("full",) else khata.DISPUTED
            credited = 0 if credited is None else credited
        self.platform.payday(listing_id, WORKER, promised, pay["result"], credited, employer_entry=entry,
                             worker_answer=pay["worker"])
        if pay["result"] in (khata.SHORT, khata.UNPAID, khata.DISPUTED):
            self.platform.checkin(listing_id, WORKER, 30, pay_matches=False)
        elif pay["result"] == khata.FULL:
            self.platform.day30_confirmed(listing_id, WORKER, True)


ERRORS = (ValueError, Refused, PartnerError)
