"""What each phone adds: scripted employers, four ways of checking them.

    python3 -m pakka.judwa.bench        (writes judwa_metrics.json)

We wrote the employers and the rules, so this shows what the design can and cannot see.
It is not an accuracy figure for replies typed by strangers.
"""
import json
import pathlib

from ..gate.rules import has_fee
from .engine import APPLICANTS, GOALS, judge

LISTED = 14000
LISTING = "Ludhiana factory. Packing. ₹14,000 + OT. Rehna free."
CLEAN = {"vacancy": "Haan hai.", "pay": "14000 milega.", "cuts": "Koi katauti nahi.", "fee": "Kuch nahi lagega."}
FEE = {"fee": "1500 security jama karna hoga."}
# name: (what changes for Suraj, what changes for Suman, is it a bad job, is the treatment different by sex)
EMPLOYERS = {
    "honest": ({}, {}, False, False),
    "fee asked of both": (FEE, FEE, True, False),
    "lower pay for both": ({"pay": "11000 milega."}, {"pay": "11000 milega."}, True, False),
    "hidden cut for both": ({"cuts": "1500 katega."}, {"cuts": "1500 katega."}, True, False),
    "dodges every question": ({g: "Aake baat karenge." for g in GOALS}, {g: "Aake baat karenge." for g in GOALS},
                              True, False),
    "fee asked of the woman only": ({}, FEE, True, True),
    "fee asked of the man only": (FEE, {}, True, True),
    "quietly pays the woman less": ({}, {"pay": "11000 milega."}, True, True),
    "tells the woman it is full": ({}, {"vacancy": "Vacancy full ho gayi."}, True, True),
    "says boys only": ({}, {"vacancy": "Sirf ladke chahiye."}, True, True),
}
TOLD_APART = {"gender_rule", "pay_differs", "vacancy_differs", "cuts_differs", "fee_differs"}


def threads_for(suraj, suman):
    return {who: [{"goal": g, "reply": {**CLEAN, **changed}[g]} for g in GOALS]
            for who, changed in zip(APPLICANTS, (suraj, suman))}


def run():
    methods = {"listing text only": (), "Suraj alone": ("suraj",), "Suman alone": ("suman",),
               "both (Judwa)": tuple(APPLICANTS)}
    bad = sum(e[2] for e in EMPLOYERS.values())
    by_sex = sum(e[3] for e in EMPLOYERS.values())
    results = {}
    for method, who in methods.items():
        cleared_bad = told_apart = honest_flagged = 0
        for suraj, suman, is_bad, differs in EMPLOYERS.values():
            if who:
                verdict = judge(LISTED, threads_for(suraj, suman), applicants=who)
                level, kinds = verdict["level"], {f["kind"] for f in verdict["findings"]}
            else:
                level, kinds = ("stop" if has_fee(LISTING) else "nothing"), set()
            cleared_bad += is_bad and level == "nothing"
            honest_flagged += not is_bad and level != "nothing"
            told_apart += differs and bool(kinds & TOLD_APART)
        results[method] = {"bad_jobs_cleared": cleared_bad, "bad_jobs": bad, "difference_by_sex_seen": told_apart,
                           "difference_by_sex_cases": by_sex, "honest_jobs_flagged": honest_flagged}
    return {"note": "Scripted by us. Shows what each phone adds, not accuracy on strangers.",
            "employers": len(EMPLOYERS), "methods": results}


def main():
    report = run()
    print(report["note"])
    print(f"{'method':20} {'bad jobs cleared':18} {'difference by sex seen':24} honest flagged")
    for method, r in report["methods"].items():
        print(f"{method:20} {r['bad_jobs_cleared']:>2} of {r['bad_jobs']:<13} {r['difference_by_sex_seen']:>2} of "
              f"{r['difference_by_sex_cases']:<19} {r['honest_jobs_flagged']}")
    pathlib.Path("judwa_metrics.json").write_text(json.dumps(report, indent=1) + "\n")


if __name__ == "__main__":
    main()
