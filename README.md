# PAKKA

Checks a job by where the money goes, then follows what the job promised until the worker is paid.

This is the build for Tech4Bharat problem 8.2.
Everything runs on Python 3 with the standard library. Nothing needs installing.

## Judwa test (the lead demo)

Two applicants who do not exist, Suraj and Suman, ask a job the same four questions before a real worker sees it.
A fee or a rule by sex blocks the job; different answers hold it; an unanswered question never clears it.

```bash
python3 ui/server.py
```

Open http://127.0.0.1:8765/judwa and press Play the story, or clear it and answer as the employer yourself.
`python3 -m pakka.judwa.bench` shows what one applicant misses. The employer and replies are simulated, the chat is
typed, and no language model is used yet.

## Where it sits

Most anti-scam tools for job seekers check who the recruiter is, or what the listing says, and then ask the worker
to trust the answer. Apna's [Apna Safety](https://www.businesstoday.in/technology/news/story/apnaco-launches-ai-powered-tool-apna-safety-to-curb-job-scams-in-india-during-festive-hiring-495735-2025-09-25)
lets a candidate look up a recruiter by phone number and flags common scam patterns such as fee requests; its
reported pilot results are the company's own. [Vahan](https://frontiertech.niti.gov.in/story/how-ai-is-solving-indias-blue-collar-hiring-crisis-one-call-at-a-time/)
screens candidates with an AI recruiter that phones them. [Contratados](https://www.epi.org/blog/website-contratados-org-brings-transparency/)
lets migrant workers review recruiters and employers without an account, and asks whether a fee was charged and
whether pay came as promised. The [ILO's definition of recruitment fees](https://www.ilo.org/resource/ilos-2016-general-principles-and-operational-guidelines-fair-recruitment)
says workers should not be charged at all, which is the rule the gate enforces.

PAKKA does not try to be a smarter judge. It tries to leave behind evidence that nobody, including PAKKA, can quietly
change afterwards:

- Every ledger row can be handed to the worker as a receipt with a Merkle proof. A labour officer, an NGO or a
  cousin can check it offline with one file of standard-library Python. Without published anchors the checker says
  "consistent, not anchored" and never "verified".
- The promise is sealed when the wages are locked: pay, room, leave and the other terms, hashed, with a short code
  the worker keeps. If the employer later says something else, the difference is on the sheet.
- Payees are remembered. UPI ids, phone numbers, accounts and IFSC codes that appear in a blocked listing are stored
  as keyed hashes, so a new listing that names the same payee is held even when its wording is clean.

The complaint sheet points to [SAMADHAN](https://samadhan.labour.gov.in), the Labour Ministry's portal for wage
complaints. PAKKA does not replace it; the sheet is what a worker carries there.

## Run it

```bash
python3 ui/server.py
```

Then open http://127.0.0.1:8765. Employers, workers, costs and money are simulated.

| Screen | Who it is for |
|---|---|
| `/worker` | The worker: Hindi first, read aloud by the device, answers as numbered keys, receipt download |
| `/employer` | The employer: post, take the check call, lock wages, pay fare, days and payday |
| `/board` | The audience: every rupee drawn towards the worker, tiers, learned questions, ledger and anchors |
| `/desk` | A person at a JanAI Café or PAKKA: holds, reports, disputed days and queued calls |
| `/proof` | What `metrics.json` measures, and what it does not |
| `/stage` | The scripted three-minute walkthrough |
| `/judwa` | The audience: the two-applicant test, played or answered live |

The home page lists the steps for one job from start to finish. There is no sign-in and nothing is saved:
restarting the server resets everything. `DESIGN.md` holds the visual direction.

```bash
python3 -m unittest
```

```bash
python3 -m pakka.eval.metrics
```

The last command writes `metrics.json`. Numbers on slides come from that file.

## Check a receipt offline

On the worker screen, open the evidence sheet and download the receipt and the published anchors. Then:

```bash
python3 pakka/khata/receipt.py receipt.json anchors.txt
```

`receipt.py` uses only `hashlib` and `json`, so it can be copied on its own. It exits 0 for VERIFIED, 1 for FAILED
(an entry was changed, or a proof does not lead to its root) and 2 for "consistent, not anchored".

## What is where

| Folder | What it does |
|---|---|
| `pakka/gate` | Fee rules before any model: clause splitting, amount classification, local negation, Hindi and Punjabi word tables, evasion handling, payee memory, brand and bias warnings, a second voter that can only hold |
| `pakka/call` | Question plan (with learned questions), two-pass extraction, read-back, keypress fallback; a fee said in any answer counts |
| `pakka/compare` | Listing against call; critical fields need a transcript span and a keypress; hidden deductions and leave are checked |
| `pakka/tier` | Tier as a pure function |
| `pakka/placement` | Event-sourced state machine: one lock per listing sized for every seat and the fare, frozen terms, days, disputed days, reports, strikes, cause loop |
| `pakka/lock` | Mock of UPI Reserve Pay rules. No method can debit a worker; a payday payment is read back from the partner |
| `pakka/sach` | What the worker keeps, festival and legal warnings |
| `pakka/khata` | Hash-chained ledger, Merkle receipts, published anchors, payday check, complaint sheet |
| `pakka/promise` | Sealed parchi, cause routing, learned questions, kept-promise records, return planning |
| `pakka/match` | Hard filters, fair allocation, ghost-job signals |
| `pakka/trust` | Code word, Hunar Clip vouching |
| `pakka/app` | Adapts the core for the screens. Rules stay in the core |
| `pakka/eval` | Generated development set, baselines, simulations, `metrics.json` |

## Rules the tests hold

- The worker is never debited, and money only moves from an employer to a worker.
- A fee found by the gate stays blocked, and a fee admitted on the call stays admitted through any later call.
- A locked tier needs a live block that still covers every seat, the fare and all unpaid days, a clean call and the
  worker's consent.
- Pay terms freeze once wages are locked or a worker has accepted. What is paid is what was sealed.
- No worker travels without a fare already paid.
- One report holds a listing; it takes two, or a review, to block it. Only someone who applied can report.
- One worker's answer can hold a listing but cannot lower an employer's record alone.
- "Paid as promised" needs a payday backed by a bank record, and counts once.
- AI can lower a tier or hold a listing, and cannot raise one.
- A damaged ledger cannot produce a complaint sheet.

`tests/test_placement.py` checks these after every step of 1,500 random event sequences.

## Red-team record

The hardening came from separate automated attack passes, each aimed at breaking one area and keeping its proofs
of concept. Their findings are the regression tests in `tests/test_ledger_hardening.py`,
`tests/test_gate_adversarial.py`, `tests/test_call_hardening.py`, `tests/test_money_core.py` and
`tests/test_trust_match_hardening.py`.

The gate was rebuilt after the first held-out round. On 99 texts that nobody fixing rules had read, the original gate
missed 39 of 56 scams and blocked 18 of 43 honest listings. The rebuilt gate now misses 7 and blocks 5.

A third corpus (160 texts) was machine-generated with the rules in view, so it is an adversarial figure, not a
blind one. On its first run the rebuilt gate missed 60 of 80 scams and blocked 24 of 80 honest texts. The misses
were mostly amounts with no fee word beside a payment app, cash or a person, regional hand-over verbs, and amounts
written in words in scripts the tables did not cover. The false blocks were mostly pay, commission, insurance
and token amounts the worker receives. All three corpora now score zero errors, which shows only that they were
fixed. The fixes are rules for general patterns (an amount that is not pay, beside a way to hand it over), but a
tester who has not seen them is the only fair check.

That check was then run: a fourth corpus of 160 texts, machine-generated without sight of the rules, each text
checked once. The gate missed 13 of 80 scams and blocked 5 of 80 honest texts. The misses were purchase framings
("starter pack khareedna hai"), crypto-style "invest" asks, share-money wording, spaced-out letters, and amounts in
Bengali, Bhojpuri, Tamil-romanised and Gurmukhi text. The false blocks were a government "pay level" read as a demand
to pay, a deposit paid by a customer, a school's student fee, a salary credited to an account read as a payment cue,
and a customer's service charge in Hindi words the tables did not know.

All 18 have since been fixed, as rules for general patterns, and checked on other wordings in
`tests/test_gate_adversarial.py`. The fourth corpus is now a development set, so its zero errors prove nothing, and
the held-out figure did not move (7 and 5). The 13 and 5 are still the last result from a tester the rules had not
seen. The rules as they stand now have not been blind-tested.

## Limits

- There is no sign-in. Every action on every screen is open to whoever sits at the machine. A real deployment needs
  the employer's UPI mandate to identify them and the worker's phone number to identify the worker before the desk
  and employer actions are exposed.
- The call takes typed text. There is no speech or telephony.
- `pakka/lock/mock_partner.py` follows published UPI Reserve Pay rules as described in vendor documents. Those need
  checking against NPCI's circulars before anyone relies on them.
- The gate is rules, not a model, and has measurable error rates. The held-out texts were written by the same author as
  the development texts, so the 7 and 5 above are optimistic. Amounts written in words are read only in the number
  words the tables list for Hindi, Punjabi, Marathi and the seven other scripts; a word outside them is not a number. Real scams (S) and real jobs (R) have not been collected;
  the numbers are not a claim about scams written by strangers. A held-out owner who does not write gate rules should
  put new sets in `eval/heldout/`.
- Matching and ghost numbers come from simulated markets whose behaviour rates are our assumptions. The ghost
  threshold is now chosen on a different market from the one scored. At day 7 it flags about 8% of new honest employers
  against about 2% of established ones, so a new employer is flagged four times as often, and the ranking penalty for
  new employers is capped for that reason.
- Vouching has no desk workflow yet, and a vouch's weight cannot yet be vested over time.
- State lives in memory and is lost on restart. The anchor log is a local file, not a public one. Receipts are only as
  good as where the anchors are published.
- The second voter is a character n-gram classifier trained on generated text, and it is not wired into the live
  listing flow. There is no AI-only baseline (B2) until a model is chosen.
- The design direction was inferred from the bible, not chosen by a designer. The Hindi needs a native speaker to check
  it, and the employer call transcript is Hindi and Hinglish only. Read aloud uses only voices installed on the
  device. There is no QR code for the board yet.
