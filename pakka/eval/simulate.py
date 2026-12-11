"""SIMULATED markets for M13 to M15. Behaviour rates are our assumptions, not data."""
import random

from ..match.allocate import allocate
from ..match.ghost import Behaviour, risk

FALSE_POSITIVE_BUDGET = 0.05


def _employer(rng, ghost, established, day):
    """What PAKKA would have observed about one employer by `day`."""
    slow = not established and rng.random() < 0.3
    ignores = ghost or slow
    return Behaviour(
        missed_agent_calls=sum(rng.random() < (0.5 if ignores else 0.08) for _ in range(min(day, 4))),
        applicants_waiting=int(day * rng.uniform(0.4, 1.2)) if ignores else rng.randrange(0, 4),
        hires=0 if ghost else int(rng.random() < min(0.9, day / 10)),
        reposts_without_hire=sum(rng.random() < (0.25 if ghost else 0.02) for _ in range(day // 3)),
        pay_over_district_median=rng.uniform(1.2, 2.0) if ghost and rng.random() < 0.4 else rng.uniform(0.8, 1.2),
        urgent_but_no_block=rng.random() < (0.7 if ghost else 0.2),
        past_short_pays=int(rng.random() < (0.1 if established else 0.0)),
        finished_jobs=rng.randrange(1, 12) if established else 0,
    )


def _market(n, ghost_share, seed, day):
    rng = random.Random(seed)
    rows = []
    for _ in range(n):
        ghost, established = rng.random() < ghost_share, rng.random() < 0.6
        rows.append((ghost, established, risk(_employer(rng, ghost, established, day))))
    return rows


def _threshold(rows):
    """The risk above which at most 5% of genuine employers sit, found on a market with known labels."""
    genuine = sorted(r for g, _, r in rows if not g)
    return genuine[-int(len(genuine) * FALSE_POSITIVE_BUDGET) - 1]


def ghost_market(n=3000, ghost_share=0.15, seed=42, days=(3, 7, 14), repeats=20):
    """M14 recall and M15 false flags, with the threshold found on a different market from the one scored.

    Choosing the threshold on the market it is scored on would hide how far real flags can drift from the budget.
    Risk comes in steps of 0.05, so a 5% budget cannot be hit exactly; the realised rate is reported as it fell."""
    results = {}
    for day in days:
        runs = []
        for k in range(repeats):
            threshold = _threshold(_market(n, ghost_share, seed + 100_000 * (k + 1) + day, day))
            rows = _market(n, ghost_share, seed + 1_000 * k + day, day)
            flagged = [(g, e, r > threshold) for g, e, r in rows]
            runs.append({
                "threshold": threshold,
                "ghost_recall": _share(hit for g, _, hit in flagged if g),
                "false_flag_overall": _share(hit for g, _, hit in flagged if not g),
                "false_flag_new": _share(hit for g, e, hit in flagged if not g and not e),
                "false_flag_established": _share(hit for g, e, hit in flagged if not g and e)})
        results[f"day_{day}"] = {key: _spread([r[key] for r in runs]) for key in runs[0]}
    return results


def _spread(values):
    values = [v for v in values if v is not None]
    if not values:
        return None
    return {"mean": round(sum(values) / len(values), 3), "min": min(values), "max": max(values)}


def _share(flags):
    flags = list(flags)
    return round(sum(flags) / len(flags), 3) if flags else None


def gini(values):
    values = sorted(values)
    total, n = sum(values), len(values)
    if not total:
        return 0.0
    return round(sum((2 * i - n + 1) * v for i, v in enumerate(values)) / (n * total), 3)


def exposure(workers=60, jobs=24, seed=7, shortlist=3, seats=8):
    """M13: plain ranking (everyone sees the same top jobs) against the fair allocation."""
    rng = random.Random(seed)
    appeal = {f"j{j}": rng.uniform(4000, 9000) for j in range(jobs)}
    pairs = [(f"w{w}", job, round(keep + rng.uniform(-500, 500)))
             for w in range(workers) for job, keep in appeal.items() if rng.random() < 0.6]

    plain = []
    for w in range(workers):
        mine = sorted((p for p in pairs if p[0] == f"w{w}"), key=lambda p: -p[2])
        plain += [(a, b) for a, b, _ in mine[:shortlist]]
    fair = allocate(pairs, {job: seats for job in appeal}, shortlist)

    def report(chosen):
        shown = {job: 0 for job in appeal}
        for _, job in chosen:
            shown[job] += 1
        return {"job_exposure_gini": gini(shown.values()), "max_applicants_on_one_job": max(shown.values()),
                "workers_with_an_option": len({w for w, _ in chosen})}

    return {"workers": workers, "jobs": jobs, "seats_per_job": seats,
            "plain_ranking": report(plain), "fair_allocation": report(fair)}
