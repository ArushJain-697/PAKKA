# PAKKA

**Pakka asks recruiters about a job before a worker pays or travels.** It follows up on hidden charges,
changed promises and joining conditions, then saves a brief that a worker or placement officer can act on.
A second applicant can reveal different terms. A refusal leaves the check incomplete; a clean call does not certify the job.

This is a Tech4Bharat prototype. The primary demo is an unscripted, opt-in voice roleplay: a judge plays the recruiter.
Pakka identifies itself as an AI assistant asking for an invented applicant. Worker phone callbacks can be explicitly requested for consenting participants once configured; the app does not dial the employer in the offer.

## Start here

```bash
python3 ui/server.py
```

Open http://127.0.0.1:8765/call. Python uses only the standard library; the pinned Bolna browser SDK is included locally.
Without provider settings, the UI explains that calling is not connected. It does not substitute a scripted conversation.

**Bolna + Sarvam is the default. OpenAI is optional.** Follow [the voice setup guide](docs/VOICE_SETUP.md), which includes
the exact agent prompt and model settings. Add `BOLNA_API_KEY`, `BOLNA_AGENT_ID` and `SARVAM_API_KEY` to the local `.env`.
Public demos also require `PAKKA_CALL_CODE`. `python3 -m pakka.call.setup` reports missing names without printing secrets.

No live Bolna/Sarvam conversation has been validated in this build. Provider access, configured agent settings and a
real rehearsal are required. The previously hosted demo is an older build; these changes have not been deployed.

## The judge's demo

1. Play the recruiter. Keep or edit the invented ad, select an applicant, and agree to audio processing.
2. Speak in a language configured on the Bolna agent. Introduce a condition that is absent from the ad, explain an honest offer, or refuse.
3. End the call. Pakka reviews the recorded conversation and produces a saved brief with quotes, concerns and missing answers.
4. Download the readable brief or reopen its saved link. Try the other applicant to compare their offers.

The goal is to uncover conditions before someone commits money or travel, not to interrogate a recruiter or guess
whether they are a fraudster. A hidden deposit is worth checking even when both applicants hear the same story.
The demo should be judged on its follow-up question and its handling of uncertainty, not on matching two salary numbers.

## What the software does

- Python checks consent, access and rate limits, creates a SQLite record, and mints a single-use Bolna browser session.
- Bolna runs the live conversation with the configured Sarvam speech and conversation models.
- Python retrieves the completed call directly from Bolna. It rejects a mismatched call or agent ID and does not accept
  browser-submitted transcripts or verdicts for this provider.
- Sarvam interprets the transcript, including the ad and the earlier applicant's call when supplied. Python validates
  the review against the saved recruiter quotes, sets a conservative outcome and builds the brief. Quote validation
  prevents unsupported citations; it does not establish that the model's interpretation is correct.
- SQLite preserves the call, transcript and review. Pending transcripts can be fetched again, failures remain incomplete,
  completed reviews are reused, and rejected model output never becomes a finding.

Call records are private by link, not by sign-in. Helper records require a separate code on a public host. A person must check transcription and interpretation errors. This prototype
does not verify employer identity or block an external job board. Provider-side spending and
duration limits, durable hosted storage and a Zoom rehearsal are covered in [VOICE_SETUP.md](docs/VOICE_SETUP.md).

The optional OpenAI adapter remains available with `PAKKA_VOICE_PROVIDER=openai` and `OPENAI_API_KEY`. It uses the older
browser-relayed transcript route, rather than fetching a Bolna call record. Its model settings are in `.env.example`.

## Help a worker through joining

Open `/help`. A placement officer, CSC operator or community volunteer can:

1. Save an offer, preferred spoken language and permission without creating a worker account.
2. Start a recruiter roleplay from that offer, or copy a judge invitation. The call returns to the same worker record.
3. Prepare a translated update from the reviewed call, synthesize it through Sarvam and download the audio. Eleven language choices are wired; each needs a real language rehearsal.
4. Request a Bolna callback to a consenting Indian mobile number. This uses a separate worker agent and never starts automatically. The saved provider transcript is available to the helper.
5. Assign a person, next action and date; record independent checks, including the official NCS route when affiliation is claimed.
6. Schedule joining and first-payday check-ins, then record the worker's own words about accommodation, deductions, original documents and wages. A concern reopens follow-up.

See [worker support setup](docs/WORKER_SUPPORT_SETUP.md) and the [ten-minute pitch](docs/PITCH_SCRIPT.md).
Add `PAKKA_DESK_CODE` before public use. Phone callbacks also need `BOLNA_WORKER_AGENT_ID` and a usable outbound number in the Bolna account; `BOLNA_FROM_NUMBER` is optional when its default works.
Reminders are due-date entries for the helper, not an automatic dialler or SMS service. This build does not provide inbound IVR or missed-call intake. Audio can be downloaded for later; the helper desk itself requires connectivity.
The shared helper code is prototype access control, not staff accounts, roles or a government deployment. Use invented personal details in the demo and durable SQLite storage on any public host.

The job-to-payday workflow and scripted two-applicant comparison below are **separate earlier experiments**.
All their payments are simulated. They are not part of the voice-call flow.

## Try the job-to-payday flow

```bash
python3 ui/server.py
```

Open http://127.0.0.1:8765/play. Create a job with your own pay and terms, then type the employer's answers.
A fee blocks the job. A lower confirmed wage blocks it until the offer is corrected. On a checked job,
show interest, reserve the first six days' pay, accept, record work, and enter both sides' payday answers.
Try paying ₹1,000 less than the remaining salary: the server calculates the shortfall, holds the job,
and includes it in the downloadable worker record. Cash reports remain unverified.

Each run is isolated and saved in `data/demo.sqlite3`. Refreshing or restarting the server keeps it.
`PAKKA_DEMO_DB` changes the database path. The browser remembers a link to the most recent run.
The server checks which actions are allowed, rejects stale updates, and deduplicates retried actions.
SQLite stores commands; the server replays them through the existing rules and simulated partner.
Replay must not be connected to a real payment provider.

The two-applicant example is at `/judwa`: the ad, two applicants, result, then editable replies.
`python3 -m pakka.judwa.bench` shows what one applicant misses. The employer and replies are simulated, the chat is
typed, and that example does not use a language model.

## Where it sits

Most anti-scam tools for job seekers check who the recruiter is, or what the listing says, and then ask the worker to
trust the answer. The [ILO's definition of recruitment fees](https://www.ilo.org/resource/ilos-2016-general-principles-and-operational-guidelines-fair-recruitment)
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
| `/` | The landing page: what PAKKA does, in one screen, and the way into the demo |
| `/call` | Play the recruiter in an unscripted browser voice roleplay; API access required |
| `/play` | Create a job and follow its saved check, agreement, daily wages and payday |
| `/judwa` | The separate two-applicant example with editable replies |
| `/worker` | The worker: English or Hindi, read aloud by the device, answers as numbered keys, receipt download |
| `/employer` | The employer: post, take the check call, lock wages, pay fare, days and payday |
| `/board` | The audience: every rupee drawn towards the worker, tiers, learned questions, ledger and anchors |
| `/desk` | A person at a JanAI Café or PAKKA: holds, reports, disputed days and queued calls |
| `/proof` | The four ways of checking a job, the limits of the tests, and detailed results |
| `/stage` | Locked pay: the scripted walkthrough, one button at a time |

The main demo leads into the recruiter call, with earlier examples in a separate disclosure. The other desks contain seeded
examples and keep their own in-memory state; restarting resets those examples. They do not show saved `/play`
runs. There is no sign-in; anyone with a run's URL on this server can read or change it. Use invented data.
`DESIGN.md` holds the visual direction.

The worker view shows one selected job at a time. The pay walkthrough shows the current event, with payment
records and additional examples in expandable sections. The prototype uses the pitch's Archivo font,
off-white background and ink text, with red reserved for findings.

Browser regression checks are in `tests/browser_check.cjs`. They use an existing `playwright-core` installation
and Chromium, separately from the app's standard-library runtime. Start the demo, then run
`node tests/browser_check.cjs`; set `PLAYWRIGHT_MODULE` and `BROWSER_PATH` if those tools are installed elsewhere.
`node tests/browser_journey.cjs` checks custom runs, changed wages, fees, both payday outcomes, response-loss retries,
downloads and responsive states. It uses the same environment variables. The example-screen checks reset example
data; the journey checks create saved test runs. The design review is in `anti-slop/UI_REVIEW.md`.

`tests/browser_bolna.cjs` checks the primary call flow with simulated Bolna/Sarvam responses and real HTTP/SQLite:
late transcripts, server-only review, refusal, retry after failure, readable downloads and responsive layouts.
`tests/browser_voice.cjs` checks the optional OpenAI adapter. Both use the same Playwright settings, start isolated
local fixture servers, and never call a real provider. Voice UI evidence is in `anti-slop/CALL_REVIEW.md`.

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
- The original job-to-payday call takes typed text. `/call` adds a browser voice integration, pending live API testing. There is no telephone/PSTN integration.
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
- Saved `/play` runs survive process restarts in SQLite; example desks still use memory. A host with an ephemeral
  filesystem can lose the database when redeployed unless `PAKKA_DEMO_DB` points to a persistent disk.
  The anchor log is local, not publicly published. Receipts are only as good as where the anchors are published.
- The second voter is a character n-gram classifier trained on generated text, and it is not wired into the live
  listing flow. There is no AI-only baseline (B2) until a model is chosen.
- No designer has reviewed the screens and no real worker has used them. The Hindi needs a native speaker to check
  it, and the employer call transcript is Hindi and Hinglish only. Read aloud uses only voices installed on the
  device. There is no QR code for the board yet.
