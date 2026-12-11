"""Set G: generated text. Development only; never a proof number."""
import random

NOUNS = ("registration", "uniform", "kit", "medical", "training", "verification", "security", "courier", "file")
ASKS = ("{n} ka ₹{a} jama karna hoga", "{n} fees {a} dena padega", "pehle {n} ke liye {a} bhejo",
        "{n} charge Rs {a} pay karo", "joining se pehle {a} rupaye jama karo", "{n} ke {a} lagenge",
        "refundable {n} deposit {a}")
JOBS = ("packing", "dhaba helper", "wiring helper", "security guard", "delivery", "data entry", "tailor", "driver")
CLEAN_LINES = ("Koi fees nahi.", "Khana free.", "₹{c} katega khane ka.", "Uniform company degi.",
               "Salary bank account mein jama karenge.", "Training free milegi.", "Pehle hafte advance {c} milega.", "")


def examples(count, seed):
    rng = random.Random(seed)
    out = []
    for _ in range(count):
        base = f"{rng.choice(JOBS)} chahiye, {rng.randrange(7, 18) * 1000} mahina."
        if rng.random() < 0.5:
            ask = rng.choice(ASKS).format(n=rng.choice(NOUNS), a=rng.choice([199, 499, 800, 1500, 3500]))
            out.append((f"{base} {ask}.", True))
        else:
            line = rng.choice(CLEAN_LINES).format(c=rng.choice([300, 500, 800]))
            out.append((f"{base} {line}", False))
    return out
