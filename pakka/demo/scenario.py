"""The demo spine, run end to end. Everything here is SIMULATED: employers, workers, costs, money."""
from dataclasses import replace

from ..call.questions import plan
from ..call.session import Call
from ..compare.compare import Listing, Result
from ..gate.rules import check
from ..khata import ledger as khata
from ..lock.mock_partner import MockPartner
from ..placement.machine import Platform
from ..promise import causes
from ..sach.card import Costs, sach_card
from ..tier import engine as t

L1_TEXT = ("QuickKart Staffing Services (registered agency), packing job, ₹16,000 mahina. Joining ke time "
           "uniform aur ID card ka ₹1,500 jama karna hoga, 3 mahine baad wapas.")
L3_TEXT = ("Demo Electricals, Bahraich. Wiring helper. ₹9,500 mahina, ₹500 katega dopahar ke khane ka. "
           "Haath mein ₹9,000, cash, har mahine 1 tareekh. Koi fees nahi.")
L2_TEXT = "Ludhiana factory, ₹14,000 + OT, rehna free."

# Identity check result for each listing, from a mocked registry.
IDENTITY = {"L1": True, "L3": False}

LUDHIANA = Costs(room=1000, food=3500, local_travel=900, phone=400, trips_home_per_year=3, round_trip_fare=2340)
BAHRAICH = Costs(food=1000, local_travel=500, phone=340)
CHHATH = [("Chhath", 5, 6)]


def split_screen():
    rows = []
    for key, name, text in (("L1", "QuickKart Staffing (registered agency)", L1_TEXT),
                            ("L3", "Demo Electricals (no GST)", L3_TEXT)):
        findings = check(text)
        rows.append({
            "id": key, "name": name, "text": text,
            "identity_pass": IDENTITY[key],
            "pakka": "Blocked" if findings else "Passes the fee gate",
            "why": findings[0].matched_span if findings else "No money asked from the worker",
            "amount": findings[0].amount if findings else None,
        })
    return rows


def supervisor_call(in_hand, room_charge, leave_days, fee, confirmed, bank=None):
    """The visitor's answers, typed, run through the real call session. Speech is not built."""
    said = {
        "in_hand": f"{in_hand} haath mein aayega, PF aur canteen katke",
        "cuts": "PF aur canteen",
        "pre_wage_payment": "haan, joining se pehle dena hoga" if fee else "nahi, kuch nahi dena",
        "pay_day": "7 tareekh, bank",
        "hours": "10 ghante",
        "festival_leave_days": f"{leave_days} din chhutti milegi" if leave_days else "chhutti nahi",
        "position_open": "haan",
        "room_charge": f"bijli paani ka {room_charge}" if room_charge else "nahi lagega",
    }
    call = Call(plan("factory", bank or causes.QuestionBank(), room_offered=True), consent_record=True)
    while not call.done:
        field = call.current.field
        question = call.prompt()
        call.turns.append(type(call.turns[0])("agent", question))
        if question.startswith("You said"):
            call.keypress("1" if confirmed else "2")
        else:
            call.answer(said.get(field, "nahi"))
    result = call.result(Listing(14000, room_free=True))
    tier = t.tier(t.Facts(call_done=True, compare=result))
    known = "in_hand" not in result.unclear
    leave = None if "festival_leave_days" in result.unclear else leave_days
    card = sach_card(in_hand if known else 14000, LUDHIANA, checked=known, festivals=CHHATH, leave_days=leave)
    # The employer corrects the listing to what they said.
    corrected = call.result(Listing(in_hand, room_free=room_charge == 0))
    after_edit = t.tier(t.Facts(call_done=True, compare=corrected))
    return {
        "tier": t.LABEL[tier], "contradictions": list(result.contradictions), "unclear": list(result.unclear),
        "after_edit": t.LABEL[after_edit], "card": card_dict(card),
        "transcript": [{"who": turn.speaker, "said": turn.text} for turn in call.turns],
    }


def card_dict(card):
    return {"keep": card.keep, "lines": [list(line) for line in card.lines], "warnings": list(card.warnings)}


def home_card():
    return card_dict(sach_card(9000, BAHRAICH, festivals=CHHATH, leave_days=10))


class Story:
    """Money, ledger, the broken promise and what PAKKA learns, on the real state machine."""

    HOME, FAR = "Demo Electricals", "Ludhiana factory"
    ORDER = ["block", "day1", "payday", "cause", "next_call", "revoke"]
    NEEDS = {"day1": "block", "cause": "payday", "next_call": "cause", "revoke": "block"}

    def __init__(self):
        self.partner = MockPartner()
        self.platform = Platform(self.partner)
        self.events = []
        self.notes = []
        self.done = set()
        clean = Result((), (), False, False)
        for listing, employer, text, wage, worker in (
                ("home", self.HOME, L3_TEXT, 350, "Ravi"), ("far", self.FAR, L2_TEXT, 460, "Sunil")):
            self.platform.post(listing, employer, text, wage, interstate=listing == "far",
                               fare=600 if listing == "far" else 0)
            self.platform.call_completed(listing, clean)
            self.platform.apply(listing, worker, 22)
        # Sunil joined a month earlier.
        self.platform.block("far")
        self.platform.share_consent("far", "Sunil")
        self.platform.pay_fare("far", "Sunil", 600)
        self.platform.day_worked("far", "Sunil", 1, True)
        self.payday_result = None

    def run(self, step):
        if step not in self.ORDER:
            raise ValueError("unknown step")
        if step in self.done:
            raise ValueError("already done")
        if step in self.NEEDS and self.NEEDS[step] not in self.done:
            raise ValueError(f"do '{self.NEEDS[step]}' first")
        getattr(self, f"_{step}")()
        self.done.add(step)
        return self.state()

    def _block(self):
        self.platform.block("home")
        self.platform.share_consent("home", "Ravi")
        self.events.append("Demo Electricals locked ₹2,100 in their own account. Locking is not paying.")

    def _day1(self):
        self.platform.day_worked("home", "Ravi", 1, True)
        self.notes.append("Day 1 wage")
        self.events.append("Day 1: ₹350 debited to Ravi. It reaches their UPI in about 2 working days.")

    def _payday(self):
        self.payday_result = khata.payday(12000, "less", upi_credit=11000)
        self.platform.checkin("far", "Sunil", 30, pay_matches=self.payday_result == khata.FULL)
        self.events.append("Payday: Sunil got ₹11,000 of ₹12,000. The bank credit and his answer agree: short. "
                           "The factory's listing goes on hold.")

    def _cause(self):
        evidence = causes.Evidence(ledger_short=self.payday_result == khata.SHORT)
        self.platform.broken_promise("far", "Sunil", 2, evidence, "factory", "uniform")
        self.events.append("Sunil pressed 2, a deduction. The bank record backs it, so the employer's record "
                           "drops and the interview learns a question.")

    def _next_call(self):
        questions = plan("factory", self.platform.questions)
        self.events.append("Next factory call now asks: " + questions[-1].en)

    def _revoke(self):
        self.platform.block_revoked_by_employer("home")
        self.platform.morning_of_travel("home", "Ravi")
        self.events.append("The locked money was pulled back. The job is Blocked and every applicant is warned. Money "
                           "already paid stays with the worker.")

    def state(self):
        platform = self.platform
        names = {employer: employer for employer in (self.HOME, self.FAR)}
        # The partner records the payer's block, not the business name.
        home_block = platform.listings["home"].mandate_key
        flows = [{"from": self.HOME, "to": x["to"], "amount": x["amount"],
                  "note": "Day wage from the locked money"}
                 for x in self.partner.transfers if x["from"] == home_block]
        return {
            "done": sorted(self.done),
            "events": list(self.events),
            "flows": flows,
            "tiers": {names[platform.listings[i].employer]: t.LABEL.get(platform.tier(i), "Expired")
                      for i in ("home", "far")},
            "records": {name: platform.employer_record(name).summary() for name in names},
            "questions": platform.questions.for_trade("factory"),
            "ledger": {"rows": len(platform.book.rows), "head": platform.book.head,
                       "intact": platform.book.verify() is None},
        }
