"""Fee gate: does any money flow from the worker before the first wage?

Code only. An AI second voter may add a hold later; it can never clear a finding.

How it reads a listing: normalise, split into clauses, find the amounts that are not salary, dates, phone
numbers or counts, then look for an ask (a pay verb, a fee noun beside an amount, a payee). A "free" or
"nahi" only cancels the word it sits next to, so "free training aur uniform charges 500" still blocks.
Rules: F1 payee, F2 ask to pay, F3 fee named, F4 money next to words in a script it cannot read, F5 too long to read.
"""
import re
from dataclasses import dataclass

from .normalize import normalize, thin_script, unread_letters

MAX_CHARS = 20000


@dataclass(frozen=True)
class Finding:
    rule_id: str
    matched_span: str
    normalised_text: str
    amount: int | None


# --- amounts -----------------------------------------------------------------------------------------------

_PHONE = re.compile(r"(?<![\d])(?:\+?91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}(?!\d)")
_DATE = re.compile(r"\b\d{1,2}[/-]\d{1,2}(?:[/-]\d{2,4})?\b")
_NUMBER = re.compile(r"(?<![\d.])(\d{2,7})(?!\d)")
_MARK = r"(?:₹|\brs\b\.?|\binr\b|rupee\w*|rupay\w*|rupaiy\w*|rupiy\w*|rupy\w*|\bruba\b|\broopa\w*|\btanka\b|\btaka\b|/-|\bonly\b)"
_UNIT_AFTER = re.compile(
    r"\s*(?:(?:₹|rs\b|rupee\w*|rupaye|rupay\w*)\s*(?=per\b|har\b|prati\b|/(?!-)))?(?:pay\s+(?:level|band|matrix|scale|grade)|%|percent\b|pc\b|tareekh|tarikh|date\b|baje\b|bje\b|am\b|pm\b|kms?\b|kilomet\w*|meters?\b|din\b|days?\b|"
    r"mahin\w*|month\w*|saal\b|sal\b|years?\b|yrs?\b|ghant\w*|ghnt\w*|hrs?\b|hours?\b|minutes?\b|mins?\b|shift|"
    r"logon|log\b|people|posts?\b|vacanc\w*|openings?|candidates?|seats?|guards?|workers?|helpers?|staff|"
    r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\b|roz\b|daily|rojana|per\b|har\b|prati\b|/(?!-)|\+|tak\b|to\s+\d|wal[ae]\b|wali\b|walon\b|"
    r"th\b|st\b|nd\b|rd\b|kg\b|gm\b|litres?\b|ltr\b|pcs\b|pieces?\b|bags?\b|boxes|parcels?|orders?\b|deliver\w*|"
    r"salary|tankhwah|tankha|pagar|vetan|milega|milegi|milenge|denge|degi|dega|extra|upar\b|plus\b|wala\b|"
    r"gb\b|mb\b|ram\b|ghz\b|mah\b|inch|ctc\b|a\s+(?:month|day|week)\b|on\s+(?:every|each|all)\b|"
    r"for\s+(?:every|each|(?:the\s+)?(?:first|next|initial)\b))")
_NOT_A_FEE_BEFORE = re.compile(
    r"(?:salary|sal|tankhwah|tankha|tankhah|pagar|vetan|wages?|ctc|stipend|bonus|incentive|allowance|bhatta|"
    r"package|income|kamai|earn\w*|upto|up to|minimum|min|starting|pin|pincode|zip|code|ref|id|no|number|timing|timings|"
    r"vacancy|req|room|flat|plot|house|shop|ward|batch|\bmahin\w*|\bmonthly|\bform|\bsector|\bfloor|\bgate|\bbus|\broute|"
    r"\bpay\s*(?::|will\s+be|is|of|scale|range))\W{0,6}(?:₹|\brs\b\.?|\binr\b)?\s*$")
_EMPLOYER_GIVES = re.compile(r"\b(?:milega|milegi|milenge|mil\s+jayega|mil\s+jayegi|denge|degi|dega|dete\s+hain)\b")
_NOT_GIVEN = re.compile(r"\b(?:nahi|nahin|nhi|na|never)\s+(?:milega|milegi|milenge|mil\s+jayega|denge|degi|dega)\b")


_WARNING = re.compile(r"\bif\s+(?:anyone|someone|any\s+one|somebody)\b[^!?]{0,100}\b(?:not\s+us|fake|fraud|scam)\b")
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")


def _masked(text):
    text = _EMAIL.sub(" # ", text)
    text = _PHONE.sub(" # ", text)
    return _DATE.sub(" # ", text)


def _amounts(text):
    """[(value, start, end)] of numbers that could be a fee: not salary, a count, a time, a date or a phone."""
    found = []
    for match in _NUMBER.finditer(text):
        after = text[match.end():match.end() + 24]
        if after.startswith(("/-", "/=")):
            pass
        elif _UNIT_AFTER.match(after):
            continue
        if _NOT_A_FEE_BEFORE.search(text[max(0, match.start() - 24):match.start()]):
            continue
        found.append((int(match.group(1)), match.start(), match.end()))
    return found


# --- vocabulary --------------------------------------------------------------------------------------------

STRONG = (r"(?:fees?|charges?|deposit|commission|token(?:\s+(?:amount|money))?|guarantee(?:\s+money)?|"
          r"caution(?:\s+money)?|share\s+money|kharcha|amount|payable|premium|loan|shulk|membership|subscription|enrol+ment)")
WEAK = (r"(?:registration|reg|uniform|kit|medical(?:\s+test)?|training|verification|security|processing|courier|"
        r"booking|gate\s+pass|id\s+card|joining|formalit\w*|form|insurance|laptop|documents?|police|file|vardi|interview|"
        r"offer\s+letter|activation|stamp\s+paper|safety|placement|recruitment|enrol\w*|dress|helmet|shoes|"
        r"tools?|gear|visa|ticket|bag|t-?shirt|belt|sticker|gamca|insurance\s+card)")
# Weak nouns that are plausible fees even with no number: "registration jama karo".
NARROW = re.compile(r"\b(?:registration|uniform|kit|training|security|processing|verification|booking|insurance|vardi|"
                    r"activation|placement|recruitment)\b")
RECRUITER = re.compile(r"\b(?:placement|commission|registration|training|agent|agency|recruitment|joining|processing|"
                       r"consultancy|service|interview)\b")
# "security guard", "medical store", "joining bonus": a job title or a date, not a fee.
_TITLE_AFTER = re.compile(
    r"\s*(?:guards?|supervisors?|officers?|helpers?|boys?|girls?|executives?|represent\w*|reps?|stores?|shops?|"
    r"nurses?|assistants?|staff|drivers?|managers?|incharge|team|department|dept|wal\w*|jobs?|vacanc\w*|bharti|"
    r"hiring|required|chahiye|needed|delivery|office|counter|clerk|bonus|date\b|time\b|allowance|stipend|"
    r"incentive|salary|pay\b|paid|free|period|class\w*|centre|center|program\w*|session|duty|room|agent)")

MONEY_WORD = re.compile(r"\b(?:paise|paisa|rupaye|rupees?|rupay\w*|money|cash|nakad)\b|₹")

STRONG_VERB = re.compile(
    r"(?:\bjama\s+(?:kar\w*|do|dijiye|den\w*|karo|karna|karne|karwa\w*)\b|\bbhej\s*(?:o|iye|na|ein|do|den|dijiye|"
    r"dena|diye|dijiyega|en|da|dihi|dihin|deen)\b|\bbhej(?:o|iye|na)\b|\btransfer\b|\bsend\b|\bremit\b|\bdaal\s*(?:do|den\w*|dijiye|na|o|da|dihi)\b|"
    r"\bjoma\s+(?:din|dao|korun|korte|deben|dite)\b|\btaka\s+(?:din|dao|pathaben)\b|"
    r"\binvest\s+(?:karo|kare|karein|kijiye|karna|rs\b|₹|inr|only|just|\d|in\s+our|with\s+us)|"
    r"\b(?:mujhe|mereko|hame|hamein|humein|humko)\s+(?:₹\s*|rs\s*)?\d{3,7}\s*(?:rupaye|rupees|rs\b)?\s*"
    r"(?:do|de\s+do|dijiye|dena)\b|\bgive\s+(?:me|us)\s+(?:₹\s*|rs\s*|inr\s*)?\d{3,7}|"
    r"\bdaalo\b|\bpaa\s*(?:do|den|dijiye|de\w*)\b|\bdeposit\s+(?:kar\w*|inr|rs|₹|\d)|\bmust\s+deposit\b|"
    r"\bpay\s+(?:kar\w*|first|before|now|upfront|rs\b|rupee\w*|₹|inr|\d|at\s+our|to\s+us|us\b|me\b|our\b)|"
    r"\b(?:paytm|gpay|google\s+pay|phonepe|bhim|upi)\s+(?:kar\w*|\d|kijiye)|"
    r"\bpehle\s+(?:do|de\s+do|dijiye|de\s+dijiye)\b|\bmust\s+pay\b|\bshould\s+pay\b|\bneeds?\s+to\s+pay\b|"
    r"\bto\s+be\s+paid\b|\bpayable\b|\bpay\b(?!\s*(?::|will\s+be|is\b|of\b|scale|range|level|band|matrix|grade|slip))(?=[^.]{0,12}\d))")
# The worker is told to buy something: a fee framed as a purchase.
PURCHASE = (r"\bkh(?:a|aa)r(?:i|ee)d(?:na|ni|ne)\s+(?:hoga|hogi|honge|padega|padegi|padenge|hai)\b|"
            r"\bkhud\s+kh(?:a|aa)r(?:i|ee)d\w*|\b(?:must|have\s+to|has\s+to|need\s+to|needs\s+to|should)\s+(?:buy|purchase)\b|"
            r"\b(?:buy|purchase)\s+(?:the\s+|a\s+|our\s+|your\s+)?(?:[a-z]+\s+){0,2}(?:kit|pack|uniform|package|machine|tools?)\b")
_BUYING = re.compile(r"lena|lene|leni|r(?:i|ee)d|buy|purchase")
WEAK_VERB = re.compile(
    r"(?:\bdena\s+(?:hoga|padega|hai|hogi|padegi)\b|\bdene\s+(?:honge|padenge|hain)\b|\bdeni\s+(?:hogi|padegi)\b|"
    r"\bbhar(?:na|ne|ni|o|ein|ave|ava|avu|va|vu)\b|\bbhar\s*do\b|\bde\s+(?:dena|do|dijiye|den|dein)\b|\bdijiye\b|"
    r"\bintez(?:aa|a)m\s+(?:aap\s+|khud\s+)?(?:karna|kar\w*|rakho|rakhna)\b|\barrange\b|\bpaid\s+by\s+you\b|\blena\s+(?:hoga|padega|hai)\b|\ble\s*(?:kar|ke)?\s*aa\w*|\blekar\s+aa\w*|\blaa?na\b|" + PURCHASE + ")")
# Hand-over verbs in the regional forms an ask is written in. Alone they prove nothing; with a non-salary amount
# and a person, a payment app or cash they are the ask.
HANDOVER = re.compile(
    r"\b(?:pahunch\w*\s+d\w+|daal\s*d\w+|daalke|daalo|daal\s*dihi|dalwa\w*|dilwa\w*|pakda\w*\s*d\w+|thama\s+d\w+|"
    r"pharra\s+d\w+|add\s+kar\w*|complete\s+kar\w*|kar\s+(?:de\w*|do|dena|dein|lo|lena)|karwana\s+hai|clear\s+(?:the\s+)?|"
    r"settle\w*|pannunga|pannu|cheyyandi|cheyyuka|cheyyi|haaki|pathiye|pathantu|pathao|anuppu\w*|dena|den\b|dihi|"
    r"drop\s+the\s+screenshot|send\s+payment)\b")
CHANNEL = re.compile(
    r"\b(?:gpay|google\s+pay|phone\s*pe|phonepe|paytm|bhim|upi|wallet|scanner|screenshot|utr|neft|imps|rtgs|dd|"
    r"demand\s+draft|cheque|check\s+no|receipt\s+(?:nahi|nahin|na|nahi\s+milegi)|no\s+receipt|"
    r"account\s+(?:me|mein|number|details|no)|number\s+(?:pe|par)|(?:bank|personal)\s+account)\b")
PERSON = re.compile(
    r"\b(?:agent|supervisor|manager|storekeeper|bhai|bhaiya|madam|sir|sahab|saab|sahib|peon|clerk|principal|officer|"
    r"constable|vendor|cousin|relative|office\s+boy|ji)\w*\s+(?:ko|ke|ka|ki|nu|ku)\b|"
    r"\b(?:agent|supervisor|manager|storekeeper|principal|vendor|cousin)\b")
CASH_HAND = re.compile(r"\bcash\b|\bhath\b|\bhaath\b|\bnakad\b")
BEARS = re.compile(r"\baap\s+ka\b|\baapka\b|\baap\s+ke\s+zimme\b|\bzimme\b|\bapne\s+(?:taraf|pocket|paise)\b|"
                   r"\bkhud\s+(?:se\s+)?(?:karwana|bharna|dena)\b|\baap\s*(?:ko\s+)?(?:khud|apne)\b|\bapni\s+taraf\b")
COST_VERB = re.compile(r"\blag(?:ega|enge|egi|te|ta|ti|til|el)\b|\bpad(?:se|el|shil)\b")
BEFORE_CUE = re.compile(r"(?:\bjoining\s+(?:ke\s+|ma\s+|madhe\s+)?(?:time|se\s+pehle|pehle|pehla|par|pe)\b|\bpehle\b|\bpehla\b|\babhi\b|"
                        r"\bbefore\s+(?:the\s+)?(?:first|your)\s+(?:shift|day|duty|salary)\b|"
                        r"\badhi\b|\bpehlan\b|\bpahile\b|\bmunnadi\b|\bmundhu\b|\bmundu\b|\bmunche\b|\bmodalu\b|\bmunpu\b|\bagey\b|\baagey\b|"
                        r"\bbefore\s+(?:getting|receiving|you\s+get)\b|"
                        r"\bbefore\s+(?:joining|start|salary)\b|\badvance\s+mein\b|\bwapas\b|\brefund\w*)")
ADDRESSED = re.compile(r"\b(?:aapko|aap|tumhe|tumko|candidates?|workers?|applicants?)\b")
DEDUCTION = re.compile(r"\b(?:katega|katenge|katauti|kaatenge|deduct\w*|salary\s+se\s+kat\w*|kat\s+jayega)\b")
COLLECTING = re.compile(r"\b(?:customers?|clients?|grahako?n?|students?|employer|company|party)\s+se\b")
_FROM_EMPLOYER = re.compile(r"\b(?:employers?|compan(?:y|ies)|part(?:y|ies))\s+se\b")
_OWN_ACCOUNT = re.compile(r"\bcompany\s+(?:ke|ka|ki)\s+(?:bank\s+)?(?:account|khata)\b")
FREE_CLAUSE = re.compile(r"\bfree\s+of\s+(?:cost|charge)s?\b|\b(?:given|provided)\s+free\b|\bcomplimentary\b|\bat\s+no\s+cost\b")
_EARNING_BEFORE = re.compile(r"(?:incentive|bonus|payout|reward|cashback|stipend|salary|earning|wage|service|gate|counter)s?\W+(?:\w+\W+){0,2}$")
_GET_BEFORE = re.compile(r"\b(?:get|receive|collect|take|milega|milegi)\s+(?:a\s+|your\s+)?$")
EMPLOYER_PAYS = re.compile(
    r"\b(?:hum|company|employer|management|firm|owner)\s+(?:(?!ko\b)[a-z]+\s+){0,2}"
    r"(?:bhar(?:egi|enge|ega|te\s+hain|ti\s+hai|ta\s+hai)|de(?:nge|gi|ga|te\s+hain|ti\s+hai)|karegi|karenge|"
    r"bear\w*|sponsor\w*|will\s+pay|pays|covers?|gives?|provides?|offers?|will\s+give|will\s+provide)\b"
    r"|\b(?:paid|borne|covered|sponsored|provided|given|arranged)\s+by\s+(?:the\s+)?(?:company|employer|management|us|firm)\b")
REFUNDABLE = re.compile(r"\b(?:refundable|wapas\s+mil\w*|refund\w*|returned?\b|adjust\s+(?:ho|kar)\w*)")
NEGATOR = re.compile(r"\b(?:no|koi|kisi|nahi|nahin|nhi|not|zero|nil|free|without|bina|mat|never|nothing)\b|"
                     r"₹\s*0\b|\brs\s*0\b|\b0\s*(?:rs|rupee\w*|rupaye|charges?|fees?)\b")
# "no refund", "wapas nahi", "non-refundable" say something about money back, not about the fee itself.
_NOT_A_NEGATION = re.compile(
    r"(?:\b(?:wapas|refund\w*|return\w*|adjust\w*|deduct\w*|katega|milega|milegi|milenge)\s+(?:nahi|nahin|nhi|no|not)\b|"
    r"\bno\s+(?:refund\w*|return\w*|exit)|\bnon[\s-]?(?:refundable|deductible)\b|\bnot\s+(?:refund\w*|deduct\w*))")
THREAT = re.compile(r"\b(?:nahi|nahin|nhi|not)\s+(?:to|toh)\b|\b(?:warna|varna|otherwise|or\s+else)\b")
_FILLER = {"ka", "ki", "ke", "ko", "for", "of", "liye", "sathi", "is", "hai", "naam", "par", "pe", "fee", "fees", "charge",
           "charges", "amount", "money", "deposit", "rs", "inr", "only", "rupees", "rupaye", "rupay", "rupiya", "payable",
           "=", "pehle", "pehla", "adhi", "advance", "total", "bas", "sirf", "just", "mein", "me", "ma", "se", "first",
           "upfront", "payment", "jama", "extra", "will", "be", "ek", "baar", "one", "time",
           "the", "to", "ku", "kku", "ge", "layi", "laagi", "pain", "er", "jonyo", "jonno", "kosam", "kaaga", "together", "all",
           "print", "set", "as", "towards", "paisa", "paise", "rupees", "ruba", "roopa", "taka", "tanka", "kul", "nominal", "a", "an"}

# Money that is somebody else's to pay. None of these excuses an ask addressed to the worker.
_CUSTOMER_PAYS = re.compile(
    r"\b(?:paid|payable|borne|deposited)\s+by\s+(?:the\s+)?(?:customers?|clients?)\b|"
    r"\breturned\s+to\s+(?:the\s+)?(?:customers?|clients?)\b|"
    r"\b(?:customers?|clients?|grahako?n?)\s+se\b[^.]{0,40}\b(?:liya|liye|vasul\w*)\b")
_THIRD_PARTY_FEE = re.compile(
    r"\b(?:students?|patients?|parents?|visitors?)(?:['’]s|s['’])?\s+(?:ka\s+|ki\s+|ke\s+)?"
    r"(?:monthly\s+|annual\s+|admission\s+|tuition\s+)?(?:fees?|charges?)\b")
_SALARY_CREDIT = re.compile(
    r"\b(?:salary|tankhwah|tankha|pagar|vetan|wages?)\b[^.]{0,30}\b(?:account|bank)\b[^.]{0,30}"
    r"\b(?:aayeg\w|aati|aata|milegi|milega|credit\w*|jayegi|jati)\b|"
    r"\b(?:salary|wages?)\b[^.]{0,20}\b(?:credit\w*|paid|transferred)\b[^.]{0,20}\b(?:account|bank)\b")
# A price on its own after a comma or stop: "tool kit lena padega, 2200 ka".
_PRICE_FRAGMENT = re.compile(r"(?:₹\s*|rs\s*)?\d{2,7}\s*(?:rs|rupaye|rupees|/-)?\s*(?:ka|ki|ke|only|sirf|hai)?")

# Two asks that only show up across a whole sentence.
_PROOF = re.compile(r"\b(?:screenshot|utr|receipt|proof|slip)\b[^!?]{0,40}\bpayment\b|"
                    r"\bpayment\b[^!?]{0,15}\b(?:screenshot|proof|receipt|slip|utr)\b")
_SEND = re.compile(r"\b(?:send|share|bhej\w*|whatsapp|submit|upload|drop|forward|dikha\w*)\b")
_FOR_THE_JOB = re.compile(r"\b(?:candidates?|applicants?|selected|selection|appointment|offer\s+letter|joining|"
                          r"interview|seat|slot|naukri)\b")
_INSTALMENT = re.compile(
    r"\b(?:balance|baaki|baki|remaining|bacha\s+hua)\b[^.!?]{0,30}\b(?:(?:after|on)\s+(?:your\s+)?"
    r"(?:posting|selection|appointment|visa|placement|offer\s+letter|joining\s+letter)\b|"
    r"(?:posting|selection|appointment|visa|offer\s+letter|joining\s+letter)\s+(?:(?:lagne|aane|milne)\s+)?"
    r"(?:ke\s+)?baad\b)")
_ADVANCE = re.compile(r"\b(?:advance|token|pehle|half|aadha)\b[^.!?]{0,20}\d{3,7}|\d{3,7}[^.!?]{0,12}\b(?:advance|token)\b")

SPLIT = re.compile(r"\.(?=\s|$)|[!?;\n।|]+|,|\s[-–—]+\s|\b(?:phir|uske\s+baad|lekin|but|then)\b")

PAYEE = re.compile(
    r"(?:(?<![\w.])[a-z0-9][a-z0-9._-]{1,}@[a-z][a-z0-9]{1,}\b(?!\.[a-z])"
    r"|\b[a-z0-9._-]{2,}\s*@\s*(?:ybl|ibl|axl|apl|upi|paytm|ptyes|ptsbi|oksbi|okaxis|okhdfcbank|okicici|airtel|"
    r"kotak|sbi|icici|hdfcbank|axisbank|pnb)\b(?!\.[a-z])"
    r"|\b(?:phonepe|phone\s+pe|paytm|gpay|google\s+pay|bhim|amazon\s+pay)\s*(?:no\.?|number|num|:|-|pe|par|at)?\s*"
    r"(?:\+?91[\s-]?)?\d{10}\b"
    r"|\b(?:phonepe|phone\s+pe|paytm|gpay|google\s+pay)\W+(?:[a-z]+\W+){0,3}(?:\+?91[\s-]?)?\d{10}\b"
    r"|\bpay\s+(?:on|at|to)\s+(?:\+?91[\s-]?)?[6-9]\d{9}\b"
    r"|\b(?:\+?91[\s-]?)?\d{10}\s*(?:pe|par|on)?\s*(?:phonepe|phone\s+pe|paytm|gpay|google\s+pay)\b"
    r"|\b(?:a/c|acct?|account|khata)\s*(?:no\.?|number|num|#)?\s*[:\-]?\s*\d{9,18}\b"
    r"|\b[a-z]{4}0[a-z0-9]{6}\b"
    r"|\bpersonal\s+(?:account|a/c|khat[ae]|bank|upi)\b"
    r"|\bupi\s*(?:id|:)\s*\S)")
IFSC_WORD = re.compile(r"\bifsc\b")
QR = re.compile(r"\bqr\b|\bscan\s+(?:karke|and\s+pay|to\s+pay)\b")
QR_INNOCENT = re.compile(r"\b(?:customers?|grahak\w*|clients?|attendance|hazri|check\s*in|check-in|punch|login|log\s*in|duty|entry|gate|visitor|"
                         r"parking|menu|stock|inventory|sticker|timing|shift)\b")
QR_PAY = re.compile(r"\b(?:pay\w*|fees?|charges?|registration|deposit|bhej\w*|transfer|amount|scan\s+(?:kijiye|karo|karein|kare))\b")


def _near(text, start, end):
    """Is a negator within three words of this span (and no threat in the clause)?"""
    left = re.findall(r"\S+", text[max(0, start - 40):start])[-3:]
    right = re.findall(r"\S+", text[end:end + 40])[:3]
    window = " ".join(left + right)
    window = _NOT_A_NEGATION.sub(" ", window)
    return bool(NEGATOR.search(window))


def _adjacent(text, first_end, second_start):
    """Only filler words between a fee word and the amount next to it, in that reading order."""
    if second_start < first_end:
        return False
    gap = re.sub(r"\([^)]{0,40}\)", " ", text[first_end:second_start])
    if len(gap) > 40:
        return False
    return all(word in _FILLER or re.fullmatch(r"[:\-=₹.]+|\(.*", word) for word in re.findall(r"[^\s]+", gap))


def _with_title(clause, match):
    return bool(_TITLE_AFTER.match(clause, match.end()))


_SHARE_BEFORE = re.compile(r"(?:share|portion|part)\s+of\s+(?:the\s+)?(?:service\s+)?$")


def _earned(clause, match):
    """Words that make a fee-looking noun something the worker is paid: incentive amount, token at the gate,
    a share of the service charge."""
    before = clause[max(0, match.start() - 40):match.start()]
    if _SHARE_BEFORE.search(before) or _EARNING_BEFORE.search(before):
        return True
    return match.group().startswith("token") and bool(_GET_BEFORE.search(before))


def _amount_for(amounts, clause, previous_amount=None):
    return amounts[0][0] if amounts else previous_amount


def _clauses(text):
    return [c.strip() for c in SPLIT.split(text) if c and c.strip()]


_CUSTOMERS = re.compile(r"\b(?:customers?|grahak\w*|clients?)\b")
_QR_ASK = re.compile(r"\b(?:registration|fees?|charges?|deposit|bhej\w*|transfer|pay\s+(?:karo|kar|now|first)|"
                     r"scan\s+(?:and|to)\s+pay)\b")


def _qr_finding(norm):
    found = QR.search(norm)
    if not found or _CUSTOMERS.search(norm):
        return None
    if QR_INNOCENT.search(norm.replace("registration", "")) and not _QR_ASK.search(norm):
        return None
    if QR_PAY.search(norm) or not QR_INNOCENT.search(norm):
        return Finding("F1_PAYEE_HANDLE", found.group(), norm, None)
    return None


def _overlaps(inner, outer):
    return outer is not None and inner.start() >= outer.start() and inner.end() <= outer.end()


def check(text):
    """Return a list of findings. An empty list means the rules found no fee."""
    if not isinstance(text, str):
        raise ValueError("listing text must be text")
    if len(text) > MAX_CHARS:
        return [Finding("F5_TOO_LONG", text[:60], text[:60], None)]
    norm = normalize(text)
    findings = []

    payee = PAYEE.search(_EMAIL.sub(" # ", norm))
    if payee and _WARNING.search(norm):
        payee = None
    if payee:
        findings.append(Finding("F1_PAYEE_HANDLE", payee.group(), norm, None))
    else:
        qr = _qr_finding(norm)
        if qr:
            findings.append(qr)

    masked = _masked(norm)
    clauses = _clauses(masked)
    # (amount, why it counts) from the last two clauses, so "Kharcha: 500. Jama kar do." joins up.
    carried = []
    for index, clause in enumerate(clauses):
        amounts = _amounts(clause)
        threat = bool(THREAT.search(clause))
        if EMPLOYER_PAYS.search(clause) or (_CUSTOMER_PAYS.search(clause) and not ADDRESSED.search(clause)):
            carried = (carried + [(None, False)])[-2:]
            continue
        gives = bool(_EMPLOYER_GIVES.search(_NOT_GIVEN.sub(" ", clause))) or bool(FREE_CLAUSE.search(clause))
        if gives and not REFUNDABLE.search(clause):
            amounts = []
        deduction = bool(DEDUCTION.search(clause)) and not BEFORE_CUE.search(clause)
        customer = bool(_CUSTOMERS.search(clause))
        collecting = bool(COLLECTING.search(clause)) or customer

        def live(match):
            return threat or not _near(clause, match.start(), match.end())

        def first_live(pattern):
            return next((m for m in pattern.finditer(clause) if live(m)), None)

        strong_verb, weak_verb, cost_verb = first_live(STRONG_VERB), first_live(WEAK_VERB), first_live(COST_VERB)
        strong = [m for m in re.finditer(STRONG, clause)
                  if live(m) and not _with_title(clause, m) and not _overlaps(m, strong_verb) and not _earned(clause, m)]
        weak = [m for m in re.finditer(WEAK, clause) if live(m) and not _with_title(clause, m)]
        money = first_live(MONEY_WORD)
        before = bool(BEFORE_CUE.search(clause))
        addressed = bool(ADDRESSED.search(clause))

        def neighbours(i):
            """Amounts and payment cues from the clauses either side, so an ask split at a comma still joins up."""
            found, channel, cued, payback = [], False, False, []
            for j in (i - 1, i + 1):
                if 0 <= j < len(clauses) and not EMPLOYER_PAYS.search(clauses[j]) and (
                        not _EMPLOYER_GIVES.search(clauses[j]) or REFUNDABLE.search(clauses[j])):
                    mine = [a for a, _, _ in _amounts(clauses[j])]
                    found += mine
                    if REFUNDABLE.search(clauses[j]):
                        payback += mine
                    # a payment app named while serving a customer, or where the salary lands, is not the worker's cue
                    if not _CUSTOMERS.search(clauses[j]):
                        channel = channel or bool(CHANNEL.search(_SALARY_CREDIT.sub(" ", clauses[j])))
                    cued = cued or bool(mine and (BEFORE_CUE.search(clauses[j]) or re.search(_MARK, clauses[j])))
            return found, channel, cued, payback

        own_account = bool(_OWN_ACCOUNT.search(clause)) and not amounts
        evidence_amount = amounts[0][0] if amounts else None
        borrowed = None
        if evidence_amount is None:
            borrowed = next((a for a, counts in reversed(carried) if a and counts), None)
        ahead = price = None
        if index + 1 < len(clauses):
            following = clauses[index + 1]
            nxt = _amounts(following)
            if nxt and (MONEY_WORD.search(following) or re.search(_MARK, following)):
                ahead = nxt[0][0]
            if nxt and _PRICE_FRAGMENT.fullmatch(following):
                price = nxt[0][0]
        if not (weak_verb and _BUYING.search(weak_verb.group())):
            price = None

        hit = None
        if not collecting:
            if strong_verb and (amounts or (money and (before or addressed) and not own_account) or strong
                                or any(NARROW.search(m.group()) for m in weak) or borrowed or ahead):
                hit = ("F2_PRE_WAGE_PAYMENT", strong_verb.group(), evidence_amount or borrowed or ahead)
            elif weak_verb and (amounts or strong or price or (money and (before or addressed) and not own_account)):
                hit = ("F2_PRE_WAGE_PAYMENT", weak_verb.group(), evidence_amount or price)
            elif cost_verb and amounts and not gives:
                hit = ("F3_FEE_NAMED", cost_verb.group(), evidence_amount)
        if hit is None and not gives and not _FROM_EMPLOYER.search(clause):
            theirs = [] if ADDRESSED.search(clause) else [m.span() for m in _THIRD_PARTY_FEE.finditer(clause)]

            def mine(nouns):
                return [m for m in nouns if not any(a <= m.start() < b for a, b in theirs)]

            hit = _fee_named(clause, amounts, mine(strong), mine(weak), deduction, evidence_amount, customer)
        if hit is None and not gives and not collecting:
            hit = _ask(clause, amounts, neighbours(index), first_live, before, money)
        if hit:
            findings.append(Finding(hit[0], hit[1], norm, hit[2]))
        counts = bool(strong) or any(NARROW.search(m.group()) for m in weak) or bool(re.search(_MARK, clause)) \
            or bool(money)
        carried = (carried + [(amounts[0][0] if amounts else None, counts and not gives)])[-2:]

    if not findings:
        whole = _across_sentences(masked)
        if whole:
            findings.append(Finding("F2_PRE_WAGE_PAYMENT", whole[0], norm, whole[1]))

    if not findings and unread_letters(norm):
        for clause in clauses:
            amounts = _amounts(clause)
            if not amounts or not unread_letters(clause):
                continue
            if _EMPLOYER_GIVES.search(_NOT_GIVEN.sub(" ", clause)) and not REFUNDABLE.search(clause):
                continue
            big = any(a >= 100 for a, _, _ in amounts)
            if (thin_script(clause) and big) or re.search(_MARK, clause) or CHANNEL.search(clause):
                findings.append(Finding("F4_UNREADABLE_SCRIPT", clause[:60], norm, amounts[0][0]))
                break
    return findings


def _across_sentences(text):
    """(span, amount) for a request to prove a payment to get the job, or the rest of a price due after it."""
    for sentence in re.split(r"\.(?=\s|$)|[!?\n।|]+", text):
        if _CUSTOMERS.search(sentence) or re.search(r"\bbuyers?\b", sentence):
            continue
        amounts = _amounts(sentence)
        amount = amounts[0][0] if amounts else None
        proof = _PROOF.search(sentence)
        if proof and _SEND.search(sentence) and _FOR_THE_JOB.search(sentence) \
                and not _near(sentence, proof.start(), proof.end()):
            return proof.group(), amount
        rest = _INSTALMENT.search(sentence)
        if rest and not _near(sentence, rest.start(), rest.end()) \
                and (re.search(r"\d{3,7}", rest.group()) or _ADVANCE.search(sentence)):
            return rest.group(), amount
    return None


def _ask(clause, amounts, near, first_live, before, money):
    """F6: a non-salary amount with a way to hand it over: a payment app, cash, a person, 'aap ka', 'before joining'."""
    around, channel_near, cued_near, payback = near
    amount = amounts[0][0] if amounts else (around[0] if around else None)
    if amount is None:
        return None
    marked = bool(re.search(_MARK, clause)) or bool(money)
    channel = None if _SALARY_CREDIT.search(clause) else first_live(CHANNEL)
    handover, person = first_live(HANDOVER), PERSON.search(clause)
    cash, bears = CASH_HAND.search(clause), BEARS.search(clause)
    if channel or channel_near:
        return ("F6_AMOUNT_WITH_PAYMENT_CUE", (channel.group() if channel else "payment cue"), amount)
    if handover and (person or cash or bears or before):
        return ("F6_AMOUNT_WITH_PAYMENT_CUE", handover.group(), amount)
    if amounts and person and marked:
        return ("F6_AMOUNT_WITH_PAYMENT_CUE", person.group(), amount)
    if amounts and bears:
        return ("F6_AMOUNT_WITH_PAYMENT_CUE", bears.group(), amount)
    if amounts and before and marked:
        return ("F6_AMOUNT_WITH_PAYMENT_CUE", "before joining", amount)
    if amounts and payback and (handover or first_live(STRONG_VERB) or first_live(WEAK_VERB)) \
            and any(b > amounts[0][0] for b in payback):  # "1000 add karo, 1300 wapas milega": a pay-in that pays back more
        return ("F6_AMOUNT_WITH_PAYMENT_CUE", "pays back more", amount)
    back = first_live(REFUNDABLE)
    if back and not amounts and cued_near:  # "5k abhi. Wo salary me adjust ho jayega", "299 only, non refundable"
        return ("F6_AMOUNT_WITH_PAYMENT_CUE", back.group(), amount)
    return None


def _fee_named(clause, amounts, strong, weak, deduction, evidence_amount, customer=False):
    """F3: a fee word with an amount beside it, in either order."""
    recruiter = bool(RECRUITER.search(clause))
    for noun in strong:
        if deduction and not recruiter:
            continue
        for amount, start, end in amounts:
            if _adjacent(clause, noun.end(), start) or _adjacent(clause, end, noun.start()):
                return ("F3_FEE_NAMED", noun.group(), amount)
    for noun in weak:
        if deduction and not RECRUITER.search(noun.group()):
            continue
        for amount, start, end in amounts:
            if amount < 100:  # "Form 16", "Form 11": a form number, not a fee
                continue
            if _adjacent(clause, noun.end(), start) or _adjacent(clause, end, noun.start()):
                return ("F3_FEE_NAMED", noun.group(), amount)
    if not deduction:
        # "registration fee", "uniform charges": a fee word right after a noun, with no negation near it
        for noun in weak:
            nxt = re.findall(r"[a-z]+", clause[noun.end():noun.end() + 14])[:1]
            if nxt and re.fullmatch(STRONG, nxt[0]):
                return ("F3_FEE_NAMED", noun.group(), evidence_amount)
    if amounts and REFUNDABLE.search(clause) and not customer:
        return ("F3_FEE_NAMED", REFUNDABLE.search(clause).group(), amounts[0][0])
    if amounts and deduction and RECRUITER.search(clause) and re.search(
            r"\b(?:fee|fees|charges?|loan|commission)\b", clause):
        return ("F3_FEE_NAMED", "recruiter fee from salary", amounts[0][0])
    return None


def has_fee(text):
    return bool(check(text))
