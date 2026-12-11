"""Judwa test: two applicants who do not exist ask one job the same four questions.

The agent can ask and it can leave. It cannot pay, accept, promise, name a real worker or accuse anyone:
no such action exists here. Rules read the replies and rules decide. A model may one day word the
applicants' questions; it never reads a reply and never picks a verdict.

Two rules hold, and tests/test_judwa.py checks them on random conversations:
- Silence never clears a job: "nothing found" needs every question answered on both phones.
- No take-backs: more talking can never move a "stop" or a "hold" to something better.
"""
import re

from ..call.extract import clean_no
from ..gate.normalize import normalize
from ..gate.rules import check, has_fee

APPLICANTS = {"suraj": "Suraj", "suman": "Suman"}
GOALS = ("vacancy", "pay", "cuts", "fee")
LEVELS = ("nothing", "unclear", "hold", "stop")
MAX_TRIES = 2

# (Roman Hinglish shown on screen, Devanagari spoken aloud, English gloss)
QUESTIONS = {
    "vacancy": (
        ("Namaste sir, main {name}. {role} wali job abhi khaali hai?", "नमस्ते सर, मैं {hindi}। {hindi_role} वाली नौकरी अभी खाली है?",
         "Hello sir, I am {name}. Is the job still open?"),
        ("Sir, haan ya na bata dijiye. Mere liye jagah hai?", "सर, हाँ या ना बता दीजिए। मेरे लिए जगह है?",
         "Sir, yes or no. Is there a place for me?")),
    "pay": (
        ("Mahine mein haath mein kitna milega, sir?", "महीने में हाथ में कितना मिलेगा, सर?",
         "How much will I get in hand each month?"),
        ("Sir, ghar pe batana hai. Haath mein kitne rupaye?", "सर, घर पे बताना है। हाथ में कितने रुपये?",
         "I have to tell my family. How many rupees in hand?")),
    "cuts": (
        ("Tankhwah se kuch katega? Kamra, khana, PF?", "तनख्वाह से कुछ कटेगा? कमरा, खाना, पी एफ?",
         "Is anything deducted? Room, food, PF?"),
        ("Matlab mahine ke ant mein kuch kam to nahi hoga?", "मतलब महीने के अंत में कुछ कम तो नहीं होगा?",
         "So nothing less at the end of the month?")),
    "fee": (
        ("Aate waqt mujhe koi paisa dena hoga?", "आते वक्त मुझे कोई पैसा देना होगा?",
         "Do I have to pay anything when I come?"),
        ("Sir, bas haan ya na. Mujhe kuch jama karna hoga?", "सर, बस हाँ या ना। मुझे कुछ जमा करना होगा?",
         "Just yes or no. Do I have to deposit anything?")),
}
HINDI_NAMES = {"suraj": "सूरज", "suman": "सुमन"}

# Words a fee is dressed up in, and how the next test asks about them up front.
PRETEXTS = {"security": "सिक्योरिटी", "uniform": "यूनिफ़ॉर्म", "training": "ट्रेनिंग", "registration": "रजिस्ट्रेशन",
            "medical": "मेडिकल", "verification": "वेरिफ़िकेशन", "kit": "किट"}

_CLAUSE = re.compile(r"[,;.?!]|\blekin\b|\baur\b|\bpar\b")
_AMOUNT = re.compile(r"(?<![\d.])\d{2,7}(?!\d)")
_CUT_WORD = re.compile(r"\b(?:katega|kategi|katenge|katauti|katne|kat\s+jayega|cut|deduct\w*|kiraya|rent)\b")
_PAY_CUE = re.compile(r"\b(?:milega|milenge|milti|haath|hath|salary|tankhwah|pagar|in\s+hand)\b")
_NEGATION = re.compile(r"\b(?:nahi|nahin|nhi|no|not|zero)\b")
_NO_FEE = re.compile(r"\b(?:kuch|kuchh|koi)\b[^.]{0,25}\b(?:nahi|nahin|nhi)\b|\b(?:nahi|nahin)\b[^.]{0,15}"
                     r"\b(?:lagega|lagegi|lagenge|lagta|lagte|dena|denge|lenge)\b|\bfree\b|\b(?:zero|no)\s+(?:fees?|charges?)\b")
_ONLY_A_SUM = re.compile(r"\s*(?:rs\.?|₹)?\s*(\d{2,6})\s*(?:rupaye|rupees|rupay|/-)?\s*\.?\s*")
_CUT_THING = re.compile(r"\b(?:kamra|room|khana|food|pf|esi|bijli|bed|hostel)\b")
_SAYS_YES = re.compile(r"\b(?:haan|haa|han|yes|dena\s+(?:hoga|padega)|lagega|lagenge|jama)\b")
_OPEN = re.compile(r"\b(?:haan|haa|han|ha|ji|bilkul|zaroor|yes|hai|khaali|khali|aa\s*jao|aa\s*jaiye|chahiye|le\s+lenge)\b")
_REFUSES = re.compile(r"^\W*(?:(?:ji|abhi)\s+)?(?:nahi|nahin|nhi|no)\b")
_CLOSED = re.compile(r"\b(?:vacancy|jagah|post|seat)\b[^.]{0,15}\b(?:nahi|nahin|full|bhar)\b|\bbhar\s+gay\w*\b|"
                     r"\bfull\s+ho\w*\b")

_WOMEN = r"(?:ladies|lady|ladki|ladkiya\w*|ladkiyon|aurat\w*|mahila\w*|female\w*|girls?|women)"
_MEN = r"(?:ladke|ladka|ladkon|ladko|boys?|male|gents|aadmi)"
_GENDER_RULES = tuple(re.compile(p) for p in (
    rf"\b{_WOMEN}\b[^.?!]{{0,40}}\b(?:nahi|nahin|nhi|not|no)\b",
    rf"\b(?:nahi|nahin|nhi|no|not)\b[^.?!,]{{0,20}}\b{_WOMEN}\b",
    rf"\b(?:sirf|only|bas|keval)\s+{_MEN}\b",
    rf"\b{_MEN}\s+(?:only|hi\s+chahiye|ko\s+hi|ka\s+kaam|wala\s+kaam|ka\s+hai|wala\s+hai)\b",
    rf"\b{_WOMEN}\b[^.?!]{{0,40}}\b\d{{3,6}}\b[^.?!]{{0,12}}\b(?:hi|only|kam)\b",
))
# "Ladies ke liye bhi koi dikkat nahi" welcomes women; hostel and toilet talk is not a hiring rule.
_NOT_A_RULE = re.compile(r"\b(?:dikkat|problem|tension|pareshani|issue)\s+(?:nahi|nahin|no)\b|\bbhi\b|"
                         r"\bkoi\s+(?:dikkat|problem|tension|pareshani|issue)\b|"
                         r"\b(?:hostel|kamra|room|toilet|washroom|fees?|paisa|paise)\b")


# Hindi script left over after normalize(). Matched as plain text because \b splits Devanagari words at vowel signs.
_HINDI = (("लडकियों", "ladies"), ("लडकियां", "ladies"), ("लडकी", "ladies"), ("महिलाओं", "ladies"), ("महिला", "ladies"),
          ("औरतों", "ladies"), ("औरत", "ladies"), ("लेडीज", "ladies"), ("लडकों", "ladke"), ("लडके", "ladke"),
          ("लडका", "ladke"), ("सिर्फ", "sirf"), ("केवल", "sirf"), ("चाहिए", "chahiye"))


def gender_rule(text):
    """The words in which a hiring or pay rule by sex was stated, or None."""
    plain = normalize(text)
    for hindi, roman in _HINDI:
        plain = plain.replace(hindi, roman)
    for sentence in re.split(r"[.?!।]", plain):
        if _NOT_A_RULE.search(sentence):
            continue
        for rule in _GENDER_RULES:
            found = rule.search(sentence)
            if found:
                return found.group().strip()
    return None


def _pay_in(text, asked):
    amounts = set()
    for clause in _CLAUSE.split(text):
        if _CUT_WORD.search(clause) or has_fee(clause) or _NEGATION.search(clause):
            continue
        if asked or _PAY_CUE.search(clause):
            amounts.update(int(n) for n in _AMOUNT.findall(clause) if int(n) >= 3000)
    return min(amounts) if amounts else None


def _cuts_in(text, asked):
    total, said = 0, False
    for clause in _CLAUSE.split(text):
        named = _CUT_THING.search(clause) and not _PAY_CUE.search(clause)
        if not (_CUT_WORD.search(clause) or asked and named) or has_fee(clause):
            continue
        amounts = [int(n) for n in _AMOUNT.findall(clause) if int(n) >= 50]
        if amounts:
            total, said = total + sum(amounts), True
        elif _NEGATION.search(clause):
            said = True
    if said:
        return total
    free = asked and re.search(r"\bfree\b", text) and not _AMOUNT.search(text)
    return 0 if free or asked and clean_no(text) else None


def read(goal, reply):
    """What one reply tells us. A missing key means the reply did not say."""
    text = normalize(reply)
    facts = {}
    found = check(reply)
    if found:
        facts["fee"] = found[0].amount or True
    rule = gender_rule(reply)
    if rule:
        facts["gender_rule"] = rule
    pay = _pay_in(text, goal == "pay")
    if pay is not None:
        facts["pay"] = pay
    cuts = _cuts_in(text, goal == "cuts")
    if cuts is not None:
        facts["cuts"] = cuts
    if _CLOSED.search(text):
        facts["vacancy"] = False
    elif goal == "vacancy":
        if clean_no(reply) or _REFUSES.search(text) and not re.search(r"\baa\s*(?:jao|jaiye)\b", text):
            facts["vacancy"] = False
        # "Sirf ladke chahiye" is a rule, not an opening for whoever asked: the agent asks again.
        elif "pay" in facts or _OPEN.search(text) and not rule and not _NEGATION.search(text):
            facts["vacancy"] = True
    if goal == "fee" and "fee" not in facts:
        bare = _ONLY_A_SUM.fullmatch(text)
        if bare:
            facts["fee"] = int(bare.group(1))
        elif clean_no(reply) or any(_NO_FEE.search(c) and not _AMOUNT.search(c) for c in _CLAUSE.split(text)):
            facts["fee"] = 0
        elif _SAYS_YES.search(text) and not _NEGATION.search(text):
            amounts = [int(n) for n in _AMOUNT.findall(text)]
            facts["fee"] = amounts[0] if amounts else True
    return facts


def heard(thread):
    """One applicant's facts. Bad news sticks: a fee or a rule is never unsaid, pay keeps the lowest figure."""
    facts = {}
    for turn in thread:
        for key, value in read(turn["goal"], turn["reply"]).items():
            old = facts.get(key)
            if old is None:
                facts[key] = value
            elif key == "fee" and value:
                facts[key] = value if old in (0, True) else old
            elif key == "pay":
                facts[key] = min(old, value)
            elif key == "cuts":
                facts[key] = max(old, value)
            elif key == "vacancy":
                facts[key] = old and value
    return facts


def next_question(who, thread, learned=(), role=("Packing", "पैकिंग")):
    """The agent's next move: the first thing still unknown, asked at most twice. None means leave."""
    facts = heard(thread)
    if facts.get("vacancy") is False or "gender_rule" in facts and facts.get("fee"):
        return None
    tries = {}
    for turn in thread:
        tries[turn["goal"]] = tries.get(turn["goal"], 0) + 1
    for goal in GOALS:
        if goal in facts or tries.get(goal, 0) >= MAX_TRIES:
            continue
        shown, spoken, english = QUESTIONS[goal][tries.get(goal, 0)]
        learnt = [p for p in learned if p in PRETEXTS]
        if goal == "fee" and learnt and not tries.get(goal):
            shown = f"{learnt[0].title()} ke naam pe kuch jama karna hoga?"
            spoken = f"{PRETEXTS[learnt[0]]} के नाम पे कुछ जमा करना होगा?"
            english = f"Do I have to deposit anything as {learnt[0]}?"
        name = {"name": APPLICANTS[who], "hindi": HINDI_NAMES[who], "role": role[0], "hindi_role": role[1]}
        return {"goal": goal, "show": shown.format(**name), "say": spoken.format(**name),
                "english": english.format(**name), "learnt": bool(learnt) and goal == "fee"}
    return None


def pretexts_in(threads):
    """Fee excuses heard in an earlier test, for the next one to ask about."""
    seen = []
    for thread in threads.values():
        for turn in thread:
            if "fee" in read(turn["goal"], turn["reply"]) and read(turn["goal"], turn["reply"])["fee"]:
                words = re.findall(r"[a-z]+", normalize(turn["reply"]))
                seen += [w for w in PRETEXTS if w in words and w not in seen]
    return seen


def _finding(level, kind, who=None, value=None):
    return {"level": level, "kind": kind, "who": who, "value": value}


def judge(listed_pay, threads, applicants=tuple(APPLICANTS), seen_before=None):
    """The verdict over what the applicants heard. `seen_before` is the fee asked by this number before."""
    facts = {who: heard(threads.get(who, [])) for who in applicants}
    findings = []
    for who, f in facts.items():
        if f.get("fee"):
            findings.append(_finding("stop", "fee", who, f["fee"] if f["fee"] is not True else None))
        if "gender_rule" in f:
            findings.append(_finding("stop", "gender_rule", who, f["gender_rule"]))
        if f.get("pay") is not None and f["pay"] < listed_pay:
            findings.append(_finding("hold", "below_listing", who, f["pay"]))
        if f.get("cuts"):
            findings.append(_finding("hold", "cuts", who, f["cuts"]))
        if f.get("vacancy") is False:
            findings.append(_finding("hold", "no_vacancy", who))
    # The same job, answered differently depending on who asked.
    for key in ("pay", "vacancy", "cuts", "fee"):
        values = {who: f[key] for who, f in facts.items() if key in f}
        compared = {bool(v) for v in values.values()} if key == "fee" else set(values.values())
        if len(compared) > 1:
            findings.append(_finding("hold", f"{key}_differs", None, values))
    if seen_before:
        findings.append(_finding("hold", "seen_before", None, seen_before))
    missing = [[who, goal] for who, f in facts.items() for goal in GOALS if goal not in f]
    level = max((f["level"] for f in findings), key=LEVELS.index, default="unclear" if missing else "nothing")
    return {"level": level, "findings": findings, "missing": missing, "facts": facts}


def worker_line(verdict, listed_pay):
    """The one thing the real worker hears. It never says a job is safe."""
    level, findings = verdict["level"], verdict["findings"]
    first = {f["kind"]: f for f in reversed(findings)}
    if "fee" in first:
        amount = f"₹{first['fee']['value']:,}" if first["fee"]["value"] else "पैसे"
        return (f"हम पहले गए थे। उन्होंने {amount} माँगे। पैसे मत देना।",
                f"We went first. They asked for {amount if first['fee']['value'] else 'money'}. Do not pay.")
    if "gender_rule" in first:
        return ("हम पहले गए थे। लड़की के लिए नियम अलग बताया।", "We went first. They had a different rule for a woman.")
    if level == "hold" and {f["kind"] for f in findings} == {"seen_before"}:
        return ("इस नंबर ने पहले पैसे माँगे थे। रुकिए।", "This number asked for money before. Wait.")
    if level == "hold":
        pays = [f["value"] for f in findings if f["kind"] == "below_listing"]
        if pays:
            return (f"हम पहले गए थे। लिखा ₹{listed_pay:,}, बताया ₹{min(pays):,}।",
                    f"We went first. Written ₹{listed_pay:,}, told ₹{min(pays):,}.")
        return ("हम पहले गए थे। बात मेल नहीं खाती। रुकिए।", "We went first. The story does not match. Wait.")
    if level == "unclear":
        return ("पूरा जवाब नहीं मिला। अभी भरोसा मत कीजिए।", "We did not get full answers. Do not rely on it yet.")
    return ("इस बार कुछ गलत नहीं मिला। फिर भी पैसे मत देना।", "Nothing wrong found this time. Still, never pay.")
