"""Two independent rule passes read each answer. A value counts only when both agree.

A language model can replace either pass later; the agreement rule and the keypress
read-back stay.
"""
import re

from ..gate.normalize import normalize

_NUMBER = re.compile(r"\d{1,7}")
_NOT_PAY = re.compile(r"(?:katega|katenge|katauti|charge|bijli|paani|rent|kiraya|canteen|pf|advance|bonus|overtime)")
_IN_HAND = re.compile(r"(?:haath|hath|in hand|milega|milenge|aayega|tankhwah|salary)")
_NO = re.compile(r"\b(?:nahi|nahin|nhi|no|bilkul nahi|zero|koi nahi|kuch nahi)\b")
_YES = re.compile(r"\b(?:haan|haa|han|yes|dena hoga|dena padega|lagega|lagenge|jama)\b")
_PER_DAY = re.compile(r"\b(?:per\s*day|roz|rozana|daily|din\s+ka|/day|per\s*din)\b")
_IN_HAND_CUE = re.compile(r"\b(?:haath|hath|in\s*hand|take\s*home|bank\s+mein)\b")
# Words an honest "no" is made of. Anything else in the answer (a number, "pata", "bas", a noun) is not a clean no.
_NO_VOCAB = frozenset("""nahi nahin nhi no nope none nothing koi kuch kuchh bhi bilkul kabhi mat na hai hain hoga hogi dena
    padega padegi lagta lagti lagega lagegi lagte fee fees charge charges paisa paise free sir madam ji hum aap""".split())


def _money_near_cue(text):
    """Pass A: the amount closest to a word that means take-home pay."""
    amounts = [(m.start(), int(m.group())) for m in _NUMBER.finditer(text) if int(m.group()) >= 100]
    cues = [m.start() for m in _IN_HAND.finditer(text)]
    if not amounts:
        return None
    if not cues:
        return amounts[0][1] if len(amounts) == 1 else None
    return min(amounts, key=lambda a: min(abs(a[0] - c) for c in cues))[1]


def _money_not_a_cut(text):
    """Pass B: drop clauses that talk about deductions, then expect one pay figure."""
    values = set()
    for clause in re.split(r"[,.;]|\blekin\b|\baur\b", text):
        if not _NOT_PAY.search(clause):
            values.update(int(n) for n in _NUMBER.findall(clause) if int(n) >= 100)
    return values.pop() if len(values) == 1 else None


def _yesno_words(text):
    no, yes = _NO.search(text), _YES.search(text)
    if no and (not yes or no.start() <= yes.start()):
        return False
    if yes:
        return True
    return None


def _yesno_opening(text):
    """Pass B: only the first clause, where people put their answer."""
    return _yesno_words(re.split(r"[,.;]", text)[0])


def _days_stated(text):
    if re.fullmatch(r"\d{1,2}", text) and int(text) <= 60:
        return int(text)
    if _NO.search(text) and ("chhutti" in text or "leave" in text):
        return 0
    found = re.search(r"(?<![\d.])(\d{1,2})(?![\d.])\s*(?:din|days?)", text)
    return int(found.group(1)) if found else None


def _days_any(text):
    numbers = [int(n) for n in re.findall(r"(?<![\d.])\d{1,7}(?![\d.])", text) if int(n) <= 60]
    if _NO.search(text) and not re.search(r"\d+\s*(?:din|days?)", text):
        return 0
    if re.search(r"mahine|month|saal|hafte|week", text) and not re.search(r"din|days?", text):
        return None
    return numbers[-1] if numbers else None


def _only_amount(text):
    """For a charge: exactly one figure, or a plain "no"."""
    values = {int(n) for n in _NUMBER.findall(text) if int(n) == 0 or int(n) >= 50}
    if not values and _NO.search(text):
        return 0
    return values.pop() if len(values) == 1 else None


def _last_amount(text):
    values = [int(n) for n in _NUMBER.findall(text) if int(n) == 0 or int(n) >= 50]
    if values:
        return values[-1]
    return 0 if _NO.search(text) else None


PASSES = {"charge": (_only_amount, _last_amount), "money": (_money_near_cue, _money_not_a_cut), "yesno": (_yesno_words, _yesno_opening),
          "days": (_days_stated, _days_any)}


def _clause_of(text, value):
    for clause in re.split(r"[,.;]|\blekin\b|\baur\b", text):
        if re.search(rf"(?<![\d.]){value}(?!\d)", clause):
            return clause
    return text


def _money_is_take_home(text, value):
    """A pay figure counts only if it is plainly the monthly amount in hand: not a daily rate, not a figure
    the employer said they will not give, and not a gross figure with cuts talked about around it."""
    if _PER_DAY.search(text):
        return False
    clause = _clause_of(text, value)
    if _NO.search(clause):
        return False
    if _NOT_PAY.search(text) and not _IN_HAND_CUE.search(clause):
        return False
    return True


def clean_no(answer):
    """True only for a bare "no": every word is one a plain refusal uses, and there is no number."""
    text = normalize(answer)
    words = re.findall(r"[a-z0-9]+", text)
    return bool(words) and not re.search(r"\d", text) and all(w in _NO_VOCAB for w in words) and bool(
        _NO.search(text))


def extract(kind, answer):
    """(value, confident). Text answers are kept as said."""
    if not isinstance(answer, str):
        raise ValueError("an answer is text")
    if kind == "text":
        return answer.strip(), bool(answer.strip())
    text = normalize(answer)
    first, second = (run(text) for run in PASSES[kind])
    confident = first is not None and first == second
    if confident and kind == "money" and not _money_is_take_home(text, first):
        return first, False
    return first, confident


_CUT_AFTER = re.compile(r"([a-z][a-z ]{1,24}?)\s*(?:ka|ki|ke)?\s*(?:rs|₹)?\s*(\d{2,7})(?!\d)")
_CUT_BEFORE = re.compile(r"(?<![\d.])(\d{2,7})\s*(?:ka|ki|ke)?\s*([a-z][a-z ]{1,24})")


def parse_cuts(answer):
    """{'pf': 3000, 'room': 5000} from 'PF 3000, room 5000 katega'. A stated total ('kul 14000') is kept as
    {'total': 14000} so the parts are not counted twice. No figure at all gives {}."""
    text = normalize(answer)
    found = {}
    for clause in re.split(r"[,;.]|\baur\b", text):
        match = _CUT_AFTER.search(clause)
        name = amount = None
        if match:
            name, amount = match.group(1).strip(), int(match.group(2))
        else:
            match = _CUT_BEFORE.search(clause)
            if match:
                amount, name = int(match.group(1)), match.group(2).strip()
        if amount is None:
            continue
        key = re.sub(r"\b(?:katega|katenge|katauti|ka|ki|ke|rs|rupaye|per|mahina)\b", "", name).strip() or "cut"
        found["total" if key.split()[0] in ("kul", "total", "sab", "saara") else key] = amount
    return {"total": found["total"]} if "total" in found else found
