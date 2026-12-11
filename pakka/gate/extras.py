"""Warnings that hold a listing for a person. Neither one can clear or block on its own."""
import re

from .normalize import normalize

# Brand and its mail domain. A seed list for the demo, not a registry.
BRANDS = {"tata motors": "tatamotors.com", "amazon": "amazon.com", "flipkart": "flipkart.com",
          "reliance": "ril.com", "indian railways": "gov.in"}
FREE_MAIL = ("gmail.com", "yahoo.com", "outlook.com", "hotmail.com", "rediffmail.com")


def brand_warning(text):
    low = normalize(text)
    for brand, domain in BRANDS.items():
        if brand not in low:
            continue
        for sender in re.findall(r"[\w.+-]+@([\w.-]+\.\w+)", low):
            if sender in FREE_MAIL or not sender.endswith(domain):
                return f"names {brand.title()} but writes from {sender}"
    return ""


BIAS = re.compile(r"\b(?:only (?:boys|girls|males?|females?)|sirf (?:ladke|ladkiya\w*|mard)|fair (?:candidate|skin)\w*"
                  r"|(?:hindu|muslim|brahmin|general caste) only|(?:upper|general) caste)\b")


def biased_wording(text):
    found = BIAS.search(normalize(text))
    return found.group() if found else ""
