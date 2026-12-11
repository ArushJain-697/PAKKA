"""One employer call. The agent can ask, read back, record and end. Nothing else.

Speech recognition is outside this module: `answer` receives its text and confidence.
"""
from dataclasses import dataclass, replace

from ..compare.compare import CRITICAL, Evidence, compare
from ..gate.rules import has_fee
from .extract import clean_no, extract, parse_cuts

MAX_TRIES = 2
MIN_SPEECH_CONFIDENCE = 0.6


@dataclass
class Turn:
    speaker: str
    text: str


class Call:
    def __init__(self, questions, consent_record, lang="hi"):
        self.questions = list(questions)
        self.consent_record = consent_record
        self.lang = lang
        self.keypress_mode = False
        self.answers = {}
        self.turns = [Turn("agent", "I am an AI assistant calling for PAKKA. This call is being recorded.")]
        self._index = 0
        self._tries = 0
        self._awaiting_readback = None
        self.fee_mentioned = False

    @property
    def awaiting_readback(self):
        return self._awaiting_readback is not None

    @property
    def current(self):
        return self.questions[self._index] if self._index < len(self.questions) else None

    @property
    def done(self):
        return self.current is None

    def prompt(self):
        question = self.current
        if question is None:
            return ""
        if self._awaiting_readback:
            return f"You said {self._spoken(question.kind)}. Press 1 if that is right, 2 to say it again."
        if self.keypress_mode and question.kind == "yesno":
            return f"{getattr(question, self.lang)} Press 1 for yes, 2 for no."
        return getattr(question, self.lang)

    def _spoken(self, kind):
        value = self._awaiting_readback.value
        if kind == "yesno":
            return "yes" if value else "no"
        if kind == "days":
            return f"{value} days of leave"
        return f"₹{value}"

    def answer(self, text, speech_confidence=1.0):
        question = self._expect()
        if self._awaiting_readback:
            raise ValueError("waiting for a keypress")
        if not isinstance(text, str):
            raise ValueError("an answer is text")
        value, confident = extract(question.kind, text)
        self.turns.append(Turn("employer", text))
        confident = confident and speech_confidence >= MIN_SPEECH_CONFIDENCE
        # Money asked from the worker, said in ANY answer, is acted on even when unsure: it only moves toward caution.
        if has_fee(text):
            self.fee_mentioned = True
        if question.field == "pre_wage_payment":
            if has_fee(text):
                value, confident = True, True
            elif value is False and not clean_no(text):
                # "nahi, bas 2000 ki id banwani padegi" starts with no and still asks for money.
                confident = False
        if not confident and self._tries + 1 < MAX_TRIES:
            self._tries += 1
            return
        evidence = Evidence(value, text, False, confident)
        if confident and question.field in CRITICAL and not (question.field == "pre_wage_payment" and value):
            self._awaiting_readback = evidence
            return
        self._store(question, evidence)

    def keypress(self, key):
        question = self._expect()
        if self._awaiting_readback:
            evidence = self._awaiting_readback
            self._awaiting_readback = None
            self.turns.append(Turn("employer", f"key {key}"))
            if key == "1":
                self._store(question, Evidence(evidence.value, evidence.span, True, True))
            elif self._tries + 1 < MAX_TRIES:
                self._tries += 1
            else:
                self._store(question, Evidence(evidence.value, evidence.span, False, False))
            return
        if not (self.keypress_mode and question.kind == "yesno" and key in ("1", "2")):
            raise ValueError("no keypress expected here")
        span = f"{question.field}: key {key}"
        self.turns.append(Turn("employer", span))
        self._store(question, Evidence(key == "1", span, True, True))

    def fall_back_to_keypress(self):
        """Used when the model or the network is gone. Only yes/no answers can be confirmed."""
        self.keypress_mode = True

    def skip(self):
        self._expect()
        self._awaiting_readback = None
        self._advance()

    @property
    def transcript(self):
        return "\n".join(turn.text for turn in self.turns)

    def result(self, listing):
        """Compare what was said with the written listing."""
        answers = dict(self.answers)
        cuts = answers.get("cuts")
        if cuts is not None:
            answers["cuts"] = replace(cuts, value=parse_cuts(cuts.value) if isinstance(cuts.value, str) else {})
        if not self.consent_record:
            answers = {k: v for k, v in answers.items() if k == "pre_wage_payment" and v.value}
        result = compare(listing, answers, self.transcript)
        contradictions = list(result.contradictions)
        for name, evidence in answers.items():
            if name.startswith("learned_") and evidence.confident and evidence.value is True:
                contradictions.append(f"the employer said yes to a question workers raised ({name})")
        fee = result.pre_wage_payment or self.fee_mentioned
        return replace(result, contradictions=tuple(contradictions), pre_wage_payment=fee)

    def _store(self, question, evidence):
        self.answers[question.field] = evidence
        self._advance()

    def _advance(self):
        self._index += 1
        self._tries = 0

    def _expect(self):
        if self.current is None:
            raise ValueError("the call is over")
        return self.current
