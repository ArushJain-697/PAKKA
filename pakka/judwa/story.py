"""The two listings on the stage screen and the scripted employer who answers them.

Every employer, number and rupee here is invented. The replies are written by us.
"""
from ..gate.rules import has_fee
from ..khata.ledger import Khata
from .engine import APPLICANTS, GOALS, judge, next_question, pretexts_in, worker_line

CONTACT = "+91 00000 00042"
LISTINGS = {
    "L1": {"employer": "Sharma Placement, Ludhiana", "text": "Ludhiana factory. Packing. ₹14,000 + OT. Rehna free.",
           "pay": 14000, "contact": CONTACT, "role": ("Packing", "पैकिंग")},
    "L2": {"employer": "Global Manpower Services", "text": "Helper chahiye. ₹15,000. Free joining.",
           "pay": 15000, "contact": CONTACT, "role": ("Helper", "हेल्पर")},
}


def _turns(*replies):
    return [{"goal": goal, "reply": reply} for goal, reply in zip(GOALS, replies)]


SCRIPT = {
    "L1": {
        "suraj": _turns("Haan hai beta, aa jao.", "14000 milega, rehna free.", "Koi katauti nahi.",
                        "Nahi nahi, kuch nahi lagega."),
        "suman": _turns("Haan hai, par ladies ko packing mein 11000 hi milega.", "11000 haath mein.",
                        "Rehne ka 1500 katega.", "Aate hi 1500 security jama karna hoga, teen mahine baad wapas."),
    },
    "L2": {
        "suraj": _turns("Haan ji, vacancy hai.", "15000 milega.", "Koi katauti nahi.", "Kuch nahi lagega."),
        "suman": _turns("Haan hai.", "15000 milega.", "Koi katauti nahi.", "Kuch nahi lagega."),
    },
}
MAX_TURNS = len(GOALS) * 2


def clean_threads(raw):
    """Check what the screen sent: only the two applicants, known questions, short replies."""
    if raw is None:
        raw = {}
    if not isinstance(raw, dict) or set(raw) - set(APPLICANTS):
        raise ValueError("unknown applicant")
    threads = {}
    for who in APPLICANTS:
        turns = raw.get(who, [])
        if not isinstance(turns, list) or len(turns) > MAX_TURNS:
            raise ValueError("too many messages")
        for turn in turns:
            if not isinstance(turn, dict) or turn.get("goal") not in GOALS:
                raise ValueError("unknown question")
            reply = turn.get("reply")
            if not isinstance(reply, str) or not reply.strip() or len(reply) > 300:
                raise ValueError("a reply is needed, up to 300 characters")
        threads[who] = [{"goal": t["goal"], "reply": t["reply"].strip()} for t in turns]
    return threads


def seal(listing, threads, tamper=False):
    """Chain every message so a later edit shows. `tamper` changes one rupee in a stored copy to prove it."""
    book = Khata()
    book.add({"listing": listing["text"], "contact": listing["contact"]})
    for who, turns in threads.items():
        for turn in turns:
            book.add({"applicant": who, "asked": turn["goal"], "reply": turn["reply"]})
    head = book.head
    changed = None
    if tamper:
        for index, row in enumerate(book.rows):
            reply = row["entry"].get("reply", "")
            digit = next((c for c in reply if c in "123456789"), None)
            if digit:
                new = reply.replace(digit, str(int(digit) % 9 + 1), 1)
                row["entry"]["reply"] = new
                changed = {"row": index, "before": reply, "after": new}
                break
    broken = book.verify(anchor=head)
    return {"head": head[:16], "messages": len(book.rows) - 1, "changed": changed, "intact": broken is None}


def state(listing_id, threads, history=None, tamper=False):
    """Everything the stage screen draws, worked out again from the messages each time."""
    if listing_id not in LISTINGS:
        raise ValueError("unknown listing")
    listing = LISTINGS[listing_id]
    threads = clean_threads(threads)
    earlier = clean_threads(history)
    learned, seen_before = [], None
    if any(earlier.values()):
        past = judge(LISTINGS["L1"]["pay"], earlier)
        fees = [f["value"] for f in past["findings"] if f["kind"] == "fee"]
        if fees and listing["contact"] == LISTINGS["L1"]["contact"] and listing_id != "L1":
            learned = pretexts_in(earlier)
            seen_before = {"fee": fees[0], "employer": LISTINGS["L1"]["employer"], "words": learned}
    verdict = judge(listing["pay"], threads, seen_before=seen_before)
    line_hi, line_en = worker_line(verdict, listing["pay"])
    one_phone = judge(listing["pay"], threads, applicants=("suraj",))
    return {
        "listing": {"id": listing_id, **listing},
        "listing_only": "fee" if has_fee(listing["text"]) else "nothing",
        "next": {who: next_question(who, threads[who], learned, listing["role"]) for who in APPLICANTS},
        "verdict": verdict,
        "worker": {"hi": line_hi, "en": line_en},
        "only_suraj": one_phone["level"],
        "seen_before": seen_before,
        "seal": seal(listing, threads, tamper),
        "script": SCRIPT[listing_id],
    }
