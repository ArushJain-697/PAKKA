"""Complaint sheet built only from the ledger. It is evidence, not proof.

It states what the ledger supports and nothing more. A figure that depends on a payment nobody recorded
is shown as a claim, never as a total, and a sheet from a ledger that fails its anchors is refused.
"""
from . import receipt

FILE_AT = ("SAMADHAN (samadhan.labour.gov.in, UMANG app or a Common Service Centre), "
           "or the District Legal Services Authority")
SETTLED_SHORT = ("SHORT", "UNPAID")


def _whole(value, name, row):
    if type(value) is not int or value < 0:
        raise ValueError(f"ledger entry {row} has a {name} that is not a whole number of rupees")
    return value


def sheet(book, listing_id, worker, daily_wage, promise_span="", anchors=None):
    broken = book.verify()
    if broken is not None:
        raise ValueError(f"ledger is damaged at entry {broken}; no sheet can be made from it")
    anchor_note, sizes = "not anchored: this sheet is only as strong as PAKKA's own records", []
    if anchors is not None:
        report = anchors.check(book)
        if report.status == "BROKEN":
            raise ValueError("the ledger does not match its published anchors: " + "; ".join(report.problems))
        if report.ok:
            anchor_note = f"anchored: the first {report.latest_size} entries match what was published"
            sizes = anchors.sizes()
    days, paydays, seal, picked, seen = [], [], None, [], set()
    for i, row in enumerate(book.rows):
        entry = row["entry"]
        if entry.get("listing") != listing_id:
            continue
        event = entry.get("event")
        try:
            if event == "seal" and seal is None:
                seal = {"code": entry["code"], "digest": entry["digest"], "promise": entry["promise"]}
                picked.append(i)
            if entry.get("worker") != worker:
                continue
            if event == "day" and entry["day"] not in seen:
                # A replayed day is one day. A disputed day is listed for a person, not billed.
                seen.add(entry["day"])
                paid, disputed = _whole(entry["paid"], "paid amount", i), bool(entry["disputed"])
                days.append({"day": entry["day"], "paid": paid, "disputed": disputed,
                             "due": 0 if disputed else max(0, daily_wage - paid),
                             "if_upheld": daily_wage if disputed else 0, "hash": row["hash"]})
                picked.append(i)
            elif event == "payday" and not paydays:
                credited = entry["credited"]
                if credited is not None:
                    credited = _whole(credited, "bank credit", i)
                paydays.append({"promised": _whole(entry["promised"], "promised pay", i), "credited": credited,
                                "result": entry["result"], "employer_entry": entry.get("employer_entry"),
                                "worker_answer": entry.get("worker_answer"), "hash": row["hash"]})
                picked.append(i)
        except (KeyError, TypeError) as error:
            raise ValueError(f"ledger entry {i} is not a complete {event} record: {error}") from None
    paid_total = sum(d["paid"] for d in days)
    owed = claimed = None
    if not paydays:
        owed = sum(d["due"] for d in days)
    else:
        pay = paydays[0]
        left = max(0, pay["promised"] - paid_total)
        if pay["result"] == "FULL":
            owed = 0
        elif pay["result"] in SETTLED_SHORT:
            if pay["credited"] is not None:
                owed = max(0, left - pay["credited"])
            else:
                claimed = max(0, left - (pay["employer_entry"] or 0))
        pay["paid_from_lock"] = paid_total
    return {
        "worker": worker, "listing": listing_id, "employer_said": promise_span, "seal": seal,
        "days": days, "paydays": paydays, "paid": paid_total, "owed": owed, "claimed": claimed,
        "if_upheld": sum(d["if_upheld"] for d in days), "ledger_head": book.head, "file_at": FILE_AT,
        "anchor": anchor_note,
        "certificate": {
            "law": "Bharatiya Sakshya Adhiniyam, s.63(4)", "hash_function": "SHA-256",
            "record_hashes": [d["hash"] for d in days] + [p["hash"] for p in paydays], "signed_by": "",
        },
        "receipt": receipt.build(book, sorted(set(picked)), sizes),
    }


def text(data):
    lines = ["EVIDENCE SHEET (not a legal case, not proof)",
             f"Worker: {data['worker']}    Job: {data['listing']}"]
    if data["employer_said"]:
        lines.append(f"Employer said on the recorded call: \"{data['employer_said']}\"")
    if data["seal"]:
        lines.append(f"Promise sealed when wages were locked: code {data['seal']['code']}")
    for day in data["days"]:
        state = "disputed, listed for a person to decide" if day["disputed"] else f"paid ₹{day['paid']}, due ₹{day['due']}"
        lines.append(f"Day {day['day']}: {state}  [{day['hash'][:12]}]")
    for pay in data["paydays"]:
        credited = "no bank record" if pay["credited"] is None else f"bank shows ₹{pay['credited']}"
        lines.append(f"Payday: promised ₹{pay['promised']}, {credited}, result {pay['result']}, "
                     f"₹{pay.get('paid_from_lock', 0)} already paid from the locked wages  [{pay['hash'][:12]}]")
    if data["owed"] is not None:
        lines.append(f"Still due, from the records above: ₹{data['owed']}")
    elif data["claimed"] is not None:
        lines.append(f"Claimed by the worker (no bank record, so not a verified figure): ₹{data['claimed']}")
    else:
        lines.append("Amount still due: not known from these records")
    if data["if_upheld"]:
        lines.append(f"Disputed days, due only if a person upholds them: ₹{data['if_upheld']}")
    lines.append(f"Where to file: {data['file_at']}")
    lines.append(f"Ledger head: {data['ledger_head']}")
    lines.append(f"Anchor check: {data['anchor']}")
    return "\n".join(lines)
