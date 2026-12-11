"""Compare the written listing with what the employer said on the recorded call."""
from dataclasses import dataclass, field

CRITICAL = ("in_hand", "pre_wage_payment", "festival_leave_days")


@dataclass(frozen=True)
class Evidence:
    """One answer from the call. Critical fields need a transcript span and a keypress."""
    value: object
    span: str = ""
    keypress: bool = False
    confident: bool = True


@dataclass(frozen=True)
class Listing:
    in_hand: int
    room_free: bool = False
    deductions: dict = field(default_factory=dict)
    leave_days: int | None = None


def tolerance(listed):
    """Rounding room only: about ₹100, or 1% of a large figure. A cut below that is a real cut."""
    return max(100, listed * 0.01)


@dataclass(frozen=True)
class Result:
    contradictions: tuple
    unclear: tuple
    pre_wage_payment: bool
    cuts_over_half: bool


def _usable(name, evidence, transcript):
    if evidence is None or not evidence.confident:
        return False
    if name not in CRITICAL:
        return True
    return bool(evidence.span) and evidence.span in transcript and evidence.keypress


def compare(listing, answers, transcript):
    """answers: {field: Evidence}. Fields: in_hand, cuts, room_charge, pre_wage_payment, festival_leave_days."""
    unclear = tuple(n for n in CRITICAL if not _usable(n, answers.get(n), transcript))
    contradictions = []

    in_hand = answers.get("in_hand")
    if "in_hand" not in unclear:
        # One-sided: paying more than the listing is not a contradiction, paying less is.
        if listing.in_hand - in_hand.value > tolerance(listing.in_hand):
            contradictions.append(f"in-hand pay: listing ₹{listing.in_hand}, on call ₹{in_hand.value}")

    room = answers.get("room_charge")
    if listing.room_free:
        if room is None or not room.confident:
            # A free room is a claim; it stands only if the employer said so plainly.
            unclear = unclear + ("room_charge",)
        elif room.value:
            contradictions.append(f"room listed as free, ₹{room.value} charged")

    leave = answers.get("festival_leave_days")
    if ("festival_leave_days" not in unclear and listing.leave_days is not None
            and leave.value < listing.leave_days):
        contradictions.append(f"festival leave: listing {listing.leave_days} days, on call {leave.value}")

    position = answers.get("position_open")
    if position is not None and position.confident and position.value is False:
        contradictions.append("the employer says the position is not open")

    cuts = answers.get("cuts")
    parts = cuts.value if cuts is not None and isinstance(cuts.value, dict) else listing.deductions
    total = parts["total"] if "total" in parts else sum(parts.values())
    base = in_hand.value if "in_hand" not in unclear else listing.in_hand
    over_half = total > (base + total) * 0.5

    fee = answers.get("pre_wage_payment")
    # A "yes" blocks even without read-back: that only moves toward caution.
    paid_first = bool(fee and fee.value)
    return Result(tuple(contradictions), unclear, paid_first, over_half)
