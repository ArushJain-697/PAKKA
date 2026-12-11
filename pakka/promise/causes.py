"""A broken promise is explained with fixed options, then fixed where it started."""
import re
from dataclasses import dataclass

OPTIONS = {
    1: ("pay_less", "Pay was less than told"),
    2: ("deduction", "A deduction or room charge"),
    3: ("distance", "Too far, or too costly to stay"),
    4: ("season", "Going home for a festival or the season"),
    5: ("work_differs", "The work was not what was said"),
    6: ("charged_or_mistreated", "Someone charged me, or treated me badly"),
    7: ("private", "My own reasons, or I don't want to say"),
}

NO_CLEAR_CAUSE = "no_clear_cause"


@dataclass(frozen=True)
class Evidence:
    """Independent of the worker's answer."""
    ledger_short: bool = False
    call_contradicts: bool = False
    card_missed_fact: bool = False
    fee_message: bool = False


@dataclass(frozen=True)
class Route:
    cause: str
    actions: tuple
    lower_record: bool
    new_question: str = ""


MAX_ITEM = 30
MAX_QUESTION = 120
MAX_PER_TRADE = 5


def _item(text):
    """What was cut, as one short plain phrase. Anything else a worker typed is dropped."""
    if not isinstance(text, str):
        return ""
    return re.sub(r"\s+", " ", re.sub(r"[^\w ]", " ", text)).strip()[:MAX_ITEM]


def route(answer, evidence, trade, item=""):
    """One answer on its own can only hold a listing; a record drops only with other evidence."""
    cause = OPTIONS.get(answer if type(answer) is int else None, ("private",))[0]
    item = _item(item)
    if cause == "private":
        return Route(NO_CLEAR_CAUSE, (), False)
    if cause == "season":
        return Route(cause, ("plan_return",), False)

    backed = (evidence.ledger_short or evidence.call_contradicts or evidence.fee_message
              or evidence.card_missed_fact)
    if cause == "distance":
        return Route(cause, ("add_risk_example",), False)
    if not backed:
        return Route(cause, ("hold_listing",), False)

    if cause in ("pay_less", "deduction"):
        question = f"Is there any {item or 'extra'} cut for {trade} workers?"
        return Route(cause, ("hold_listing", "tell_employer", "complaint_sheet", "add_question"), True, question)
    if cause == "work_differs":
        return Route(cause, ("lower_vouchers_or_description",), True)
    return Route(cause, ("lower_sathi", "add_fee_pattern"), True)


class QuestionBank:
    """Questions learned from broken promises, asked of the next employer in that trade."""

    def __init__(self):
        self._by_trade = {}

    def learn(self, trade, question):
        """Keeps at most a few short questions per trade, so one worker cannot fill the next call with their text."""
        if not isinstance(trade, str) or not isinstance(question, str):
            return False
        question = " ".join(question.split())
        if not question or len(question) > MAX_QUESTION or re.search(r"\d{4,}|https?:|www\.", question):
            return False
        bank = self._by_trade.setdefault(trade, [])
        if len(bank) >= MAX_PER_TRADE or question.casefold() in {q.casefold() for q in bank}:
            return False
        bank.append(question)
        return True

    def for_trade(self, trade):
        return list(self._by_trade.get(trade, []))
