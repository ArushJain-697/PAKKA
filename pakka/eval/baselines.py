"""Honest baselines. B2 (AI only) needs a language model and is not implemented yet."""
from ..gate.normalize import normalize

KEYWORDS = ("fee", "fees", "deposit", "registration", "charge", "security", "advance", "pay", "jama", "paise",
            "payment", "shulk", "money")


def keyword_filter(text):
    """B1: block when a money word appears."""
    words = set(normalize(text).replace(",", " ").replace(".", " ").split())
    return bool(words & set(KEYWORDS))


def identity_check(listing):
    """B3: block unless the recruiter is registered and the name matches."""
    return not (listing.get("registered") and listing.get("name_matches"))
