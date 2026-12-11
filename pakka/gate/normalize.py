"""Deterministic text normalisation for the fee gate. Linear time, no float maths, no exceptions on odd input."""
import re
import unicodedata

from .scripts import CONFUSABLES, DIGIT_BASES, INDIC, THIN_SCRIPTS, WORDS, in_ranges, invisible

_DIGITS = {chr(base + i): str(i) for base in DIGIT_BASES for i in range(10)}

_UNITS = {
    "ek": 1, "do": 2, "teen": 3, "char": 4, "chaar": 4, "paanch": 5, "panch": 5, "chhe": 6, "chhah": 6, "che": 6,
    "saat": 7, "aath": 8, "nau": 9, "das": 10, "gyarah": 11, "barah": 12, "terah": 13, "chaudah": 14,
    "pandrah": 15, "solah": 16, "satrah": 17, "atharah": 18, "unnis": 19, "bees": 20, "pachees": 25,
    "tees": 30, "chalis": 40, "pachaas": 50, "pachas": 50, "saath": 60, "sattar": 70, "assi": 80, "nabbe": 90,
}
_UNITS.update({"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
               "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16,
               "seventeen": 17, "eighteen": 18, "nineteen": 19, "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50,
               "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90})
_MULTIPLIERS = {"sau": 100, "hazaar": 1000, "hazar": 1000, "hajar": 1000, "hajaar": 1000, "lakh": 100000, "lac": 100000,
                "hundred": 100, "thousand": 1000}
_HALVES = {"dedh": 150, "dhai": 250, "dhaai": 250, "sava": 125, "adha": 50}  # hundredths of the multiplier

_TOKEN = re.compile(r"[ऀ-ॣ॰-ൿ]+")
_NUMBER_WORD = re.compile(r"[a-z]+")
_SPACED_LETTERS = re.compile(r"\b(?:[a-z][ .\-_*·•]){3,}[a-z]\b")
_BROKEN_WORD = re.compile(r"\b[a-z]{1,12}(?:[.\-_*·•][a-z]{1,12})+\b")
_KILO = re.compile(r"(?<![\d.])(\d{1,9})(?:\.(\d{1,3}))?\s*k\b")
_MULT_AFTER_DIGITS = re.compile(r"(?<![\d.])(\d{1,9})(?:\.(\d{1,3}))?\s+(sau|hazaar|hazar|hajar|hajaar|lakh|lac)\b")
_SPACED_DIGITS = re.compile(r"(?<![\d.])(?:\d ){3,}\d(?![\d.])")
# Phone numbers and account numbers written in groups: 98203 12004, 9825 011 222, 5010 0123 4567 89.
_GROUPED = re.compile(r"(?<![\d.])(?:\d{4} \d{4} \d{4}(?: \d{1,6})?|\d{4} \d{4} \d{2}|[6-9]\d{4} \d{5}|[6-9]\d{3} \d{3} \d{3}|"
                      r"[6-9]\d{2} \d{3} \d{4})(?![\d.])")
_LETTER_O = re.compile(r"(?<=\d)o+(?=\b|\d|o)")
# Three spaced letters or digits are too common to join anywhere: "f e e" only when it spells a word the gate
# reads, "5 0 0" only right after a money word.
_SHORT_SPACED = re.compile(r"\b[a-z](?:[ .\-_*·•][a-z]){2}\b")
_SPACED_AMOUNT = re.compile(r"(\b(?:fees?|charges?|deposit|amount|rs|inr)\b\s*[:=\-]?\s*|₹\s*)(\d(?: \d){2})(?![\d.])")


def _scaled(whole, fraction, factor):
    """whole.fraction * factor in integers (factor is 100 or more; fraction has at most 3 digits)."""
    thousandths = int(whole) * 1000 + int((fraction or "0").ljust(3, "0"))
    return thousandths * factor // 1000


def _kilo(match):
    return str(_scaled(match.group(1), match.group(2), 1000))


def _mult_after_digits(match):
    return str(_scaled(match.group(1), match.group(2), _MULTIPLIERS[match.group(3)]))


_ALL_WORDS = "|".join(sorted(set(_UNITS) | set(_MULTIPLIERS) | set(_HALVES), key=len, reverse=True))
_RUN = re.compile(rf"(?<![a-z])(?:{_ALL_WORDS})(?:\s+(?:{_ALL_WORDS}))*(?![a-z])")


def _run_value(match):
    """'solah hazaar paanch sau' -> '16500'. A run of number words is only read as a number if it holds
    a multiplier, so 'do' (give) and 'ek' (one) survive as ordinary words."""
    run = match.group()
    words = run.split()
    if not any(w in _MULTIPLIERS for w in words):
        return run
    total = current = 0
    half = None
    for word in words:
        if word in _UNITS:
            current += _UNITS[word]
        elif word in _HALVES:
            half = _HALVES[word]
        else:
            unit = _MULTIPLIERS[word]
            if half is not None:
                total += half * unit // 100
                half = None
            else:
                total += (current or 1) * unit
            current = 0
    return str(total + current)


def _word_numbers(text):
    return _RUN.sub(_run_value, text)


def _join_broken_words(text):
    # Only join pieces that are single letters or whose joined form is a word the gate reads.
    def maybe(match):
        word = match.group()
        parts = re.split(r"[.\-_*·•]", word)
        joined = "".join(parts)
        if "@" in word:
            return word
        if joined in READ_WORDS or all(len(p) == 1 for p in parts):
            return joined
        return word

    def short(match):
        joined = re.sub(r"[ .\-_*·•]", "", match.group())
        return joined if joined in READ_WORDS else match.group()

    text = _SPACED_LETTERS.sub(lambda m: re.sub(r"[ .\-_*·•]", "", m.group()), text)
    text = _SHORT_SPACED.sub(short, text)
    return _BROKEN_WORD.sub(maybe, text)


READ_WORDS = frozenset({
    "registration", "uniform", "security", "training", "verification", "processing", "courier", "booking",
    "joining", "insurance", "laptop", "document", "documents", "interview", "activation", "placement",
    "commission", "deposit", "charges", "charge", "fees", "fee", "token", "guarantee", "caution", "payment",
    "refundable", "amount", "medical", "vardi", "kharcha", "advance", "jama", "bhejo", "transfer", "paytm",
    "phonepe", "gpay", "rupaye", "rupees", "payable", "recruitment", "enrollment", "stamp",
})


def normalize(text):
    text = unicodedata.normalize("NFKC", str(text))
    text = "".join(c for c in text if not invisible(c))
    text = "".join(_DIGITS.get(c, c) for c in text)
    text = text.lower().translate(CONFUSABLES)
    text = text.replace("़", "").replace("਼", "")
    text = _TOKEN.sub(lambda m: " " + WORDS.get(m.group(), m.group()) + " ", text)
    text = _join_broken_words(text)
    text = re.sub(r"\brs\.", "rs ", text)
    text = _SPACED_DIGITS.sub(lambda m: m.group().replace(" ", ""), text)
    text = _SPACED_AMOUNT.sub(lambda m: m.group(1) + m.group(2).replace(" ", ""), text)
    text = _GROUPED.sub(lambda m: m.group().replace(" ", ""), text)
    text = _LETTER_O.sub(lambda m: "0" * len(m.group()), text)
    # Indian grouping: 1,50,000 (digit runs are capped so this stays linear)
    while True:
        stripped = re.sub(r"(?<=\d),(?=\d{2,3}(?!\d))", "", text)
        if stripped == text:
            break
        text = stripped
    text = _KILO.sub(_kilo, text)
    text = _MULT_AFTER_DIGITS.sub(_mult_after_digits, text)
    text = _word_numbers(text)
    return re.sub(r"[ \t]+", " ", text).strip()


def unread_letters(norm):
    """True when letters from a script the word tables could not map are still in the text."""
    return any(in_ranges(c, INDIC) for c in norm)


def thin_script(norm):
    return any(in_ranges(c, THIN_SCRIPTS) for c in norm)
