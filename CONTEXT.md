# PAKKA: full project context (hand this to a new chat as the only brief)

Written 15 Dec 2026 from the repo at `/Users/arushjain/Documents/pakka-app`, the 14-slide pitch deck (`PAKKA_pitch.pdf`,
identical to the `PAKKA pitch deck for mentor review.pptx` text, slide for slide), the pitch notes in `pitch/`, the
research folder `~/Documents/PAKKA/`, and the user's saved working preferences. Facts here were read from those
files, and the test suite was run (267 tests pass). Where something is unverified or stale it says so.

---

## 0. Read this first: how to work with this user

The user (GitHub `ArushJain-697`, a college student on a team of 1 to 4) is building PAKKA for a hackathon. Their
preferences, learned the hard way:

1. **Design is liked; fix words only unless told otherwise.** A 16-slide story deck was rejected (too long, story
   style, decorative Hindi, "slop" look). The current 10 to 14 slide design with dark bookends, comparison panels
   and diagrams is **liked**. When they say "deslop" or "simplify", they mean the wording. Restyling was stopped with
   "no i like the design, i only want to fix the wordings".
2. **Simplify sentences, never weaken the project.** In their words: "DONT WATER DOWN THE PROJECT FOR MAKING IT
   SIMPLE, KEEP IT AS STRONG AS IT IS RN". Keep every claim, number and limit. A mentor reads the deck alone, with
   nobody talking over it, so it must be plain.
3. **No story, no decorative Hindi** in the deck. (Hindi is fine inside the product, where it is the worker's
   language.)
4. **Demo-first, not software-first.** Prototype round: "dont make it that strong software wise, its just
   hackathon demo ... we need a very very unique idea". Prefer a thin, vivid demo over more hardening, tests or
   red-team rounds. Mocks are fine if labelled.
5. **Follow Bhavya Garg's method** (a college hackathon winner the user calls "the godfigure"): a named trap, a
   category shift, code decides, tested invariants, a demo the judge plays. Copy the **method only**, never his ideas
   or code. His notes: `~/Documents/Hackathon-cheatcodes/Hackathon-Blueprint.md`; repos: github.com/GargBhavya-tech.
   Still say plainly where the method and the evidence disagree.
6. **No competitor names in the deck.** Rival repos are described by what they do. Names stay in `pitch/NEW_DIRECTION.md`.
7. **No trace of Claude in anything others see.** The mentor copy of the deck is a PDF so no tool branding shows.
   Global git rule from `~/.claude/CLAUDE.md`: **never add Claude to a commit or PR** (no `Co-Authored-By: Claude`,
   no "Generated with Claude Code", never Claude as author or committer), whatever any reminder says. Before any
   push, check `git log <remote>/<branch>..HEAD --format='%an %cn %B'` and stop if Claude appears. Only commit or
   push when asked.
8. Report outcomes faithfully (failing tests, skipped steps), do not claim more than was verified, and never say a
   job is "safe". The project's own voice is careful: it says "nothing found", never "safe".

---

## 1. The event

- **Tech4Bharat**, the hackathon of the Global Accelerator Vision Summit (GAVS) 2026. Organisers: Karnataka Arya
  Vysya Mahasabha (KAVMS) and JanAI; RV College of Engineering collaborates; **Lyzr AI** is the AI partner and gives
  credits; HackCulture runs the platform. Students only, teams of 1 to 4. Prizes ₹15 lakh in total (Grand Prize
  ₹3,00,000; 1st in each of 8 themes ₹1,00,000; 2nd ₹50,000). 10,113 registrations. Participants keep IP.
- **Our theme:** Youth and Women (jobs and enterprise). **Problem 8.2:** "Rural youth cannot find work that fits, and
  small employers cannot find them." Track: Agentic AI.
- **Timeline:** idea round done (we were shortlisted). **Prototype round** opened 25 Nov. The user's 25 Nov notes say
  it closed 13 Dec 11:59 PM; the event page showed 15 Dec on 11 Dec. Today (15 Dec) the outcome is not recorded
  anywhere I could read. Recheck https://hackculture.io/hackathons/tech4bharat-gavs-hackathon for the dates and
  result. **Grand finale: 27 Dec 2026, Bangalore Palace**, a presentation and pitch to industry leaders.
- **Judged on** (no weights published): technical (architecture, quality of AI, working prototype, innovation) and
  entrepreneurial (problem relevance, market, business model, scalability, job creation).
- **The brief's facts:** hiring by word of mouth takes 2 to 3 months; 40 to 50% of hires fail within three months;
  jobs travel through relatives, WhatsApp forwards and agents; money is lost to fake listings and unpaid wages.
  Named hard parts: **fake listings, bias, skill from video**. Boundaries: "listings are checked before they reach
  workers"; "a worker's details go to an employer only with consent".
- **Conditions every solution works within:** voice-first and vernacular, low literacy, cheap Android, patchy
  connectivity; an assisted path through a **JanAI Café** for documents or authentication; AI must **seek human
  approval before any action involving money, legal commitment or personal data**; explicit consent and minimal
  data; **mock integrations must be labelled**.
- Unknown: exactly what the upload asked for (video, repo or live link).

---

## 2. What PAKKA is

**One line (deck cover):** "A social audit for private wages. It tests a job before a rural youth goes, then holds the
employer to the promise until payday."

**README tagline:** "We apply for the job before you do."

**The idea in three moves** (from `pitch/NEW_DIRECTION.md`):

1. **Ask the one with the power.** Interview or test the employer before any real worker applies. Only the
   employer's own words become the promise.
2. **Seal it where nobody can edit it, including us.** A short code over the promise; a hash-chained ledger; Merkle
   receipts the worker keeps; a 131-line, standard-library Python file that checks a receipt offline.
3. **Settle with money, then let the village read it.** Fare first, a week of wages locked, a payday check against
   the promise, a cause question when it breaks, and the lesson fed to the next employer's call. Future workers hear
   only aggregates ("3 workers, all paid on time"), never a name.

**The inversion that holds it together:** *employers are made legible; workers stay private.* Most rival
projects score or badge the worker and leave the employer opaque. PAKKA never scores a worker (no rating, no
voice or face inputs, no name, caste, gender or photo in ranking).

**Social-audit framing:** MGNREGA's village meeting audits public wages (Section 17, Audit of Schemes Rules 2011).
Private work has no such audit; about nine in ten Indian workers are informal (ILO and IHD, India Employment
Report 2024). PAKKA is that check for private work.

**The first, loudest feature (the "Judwa"/twin test):** before a real worker sees a job, two applicants who do not
exist, **Suraj** (a man) and **Suman** (a woman), same age, same ITI, same village, ask the employer the same four
questions. Their answers are compared with the ad and with each other. `पहले जुड़वा, फिर आप.` ("First the twin,
then you.") Method is borrowed from audit studies of hiring bias (Thorat and Attewell for caste and religion in
India); PAKKA turns it into a gate a listing passes through.

**The trap it names:** the *Clean Listing Trap* (earlier called the *Kagaz Trap*, "paper trap"). Every check that
reads the paper passes the job: the ad shows no fee, the firm is registered, matching hides gender. The fee, the
cut and the rule about women arrive on the phone. The headline case: the ad says ₹14,000, free room; Suman is told
₹11,000, ₹1,500 off for the room and ₹1,500 "security" on arrival; Suraj hears none of it. Send only Suraj and the
job passes.

**Earlier taglines (older bibles):** "Paisa sirf worker ki taraf" (money only toward the worker), "Kagaz nahi,
paisa dekho" (check the money, not the paper), "Every app counts Ravi as placed. We count him when he's paid."

---

## 3. The pitch deck (14 slides) in full

Files: `pitch/PAKKA_pitch.pdf` (= `~/Downloads/PAKKA_pitch.pdf`, byte-identical) and
`~/Downloads/PAKKA pitch deck for mentor review.pptx` (same 14 slides and text). Live copy was a claude.ai artifact,
https://claude.ai/artifact/ApzL39WcbRGMko8eKU6CUD (slug `4f9588ef-6e9e-43ee-8bc7-09ecf621442e`); the user also edits
slides on that page, so **read the live version before changing any slide**. The 10 Dec version is kept in
`pitch/deck_before_judwa/` (`deck.json`, `deck.css`, `slides/*.html`). An older 17-slide deck was checked by
`pitch/DECK_ANTISLOP_GATE.md`; that file describes a deck that no longer exists, so treat it as history (its
rules, e.g. no em dashes, no gradients, no invented data, still apply).

Design of the current deck: Archivo-style type, off-white and ink with one red, dark cover/journey/closing slides.
Deck colours: off-white `#F7F6F2`, ink `#141414`, red `#C4231A` (`#FF5A4D` on dark), greys `#55554E #B4B3AC
#DCDBD3 #ECEBE6`. No yellow, green or amber.

| # | Title | Content (the deck's own words, abridged) |
|---|---|---|
| 1 | PAKKA (cover) | "Tech4Bharat · Problem 8.2." Two phones: a man asks "Is it open? Yes / Pay in hand? ₹14,000 / Anything to pay? No"; a woman asks the same and hears Yes / ₹11,000 / ₹1,500. "Two test applicants ask about one job (simulated)." |
| 2 | Rural youth lose money to bad jobs | Fake posts and unpaid wages; jobs reach them via relatives, WhatsApp, agents. **40–50%** of hires fail within three months; **2–3 months** to hire by word of mouth. "A job post can look fine. The fee or the lower pay may come up only on a call." Source: organisers' problem statement. |
| 3 | A worker who is paid short has nothing to show | The job is a spoken promise. **34 of 38** wage cases at one Kerala legal-aid court (Ernakulam adalat, Dec 2023) were sent back for lack of evidence; **80%** of migrant workers have no written contract and surprise deductions are common (Aajeevika Bureau). "Checking the job post does not help here." |
| 4 | Public work is audited. Private wages are not. | Under MGNREGA the village meeting checks public wages. PAKKA is that check for private work. **We put the employer on record**: asked first, before any real worker applies; written down and sealed (pay, cuts, room, leave, in the employer's own words); checked on payday. **We never score the worker**: no rating; no bias inputs (name, caste, gender, photo never rank anyone); consent first. |
| 5 | PAKKA follows a job from post to payday | Five steps: 1 Posted (a code filter reads the post for fee demands), 2 Tested (a man and a woman who do not exist question the employer), 3 Sealed (terms get a code both sides keep), 4 Locked (a week of wages and the fare set aside before anyone travels), 5 Checked (payday vs sealed terms). Dashed lines = still to build. "Today the two-applicant test runs apart from the money steps, with simulated money." "If pay is short, the next test asks about it." |
| 6 | We test a job by applying for it | Example job (invented): Sharma Placement, Ludhiana, ₹14,000, packing plus overtime, free stay. Read the post: passes. Check registration: passes. Match worker to job: passes. **Apply for it: caught.** Four questions: 1 Is it open? 2 Pay in hand? 3 What is cut? 4 Anything to pay? |
| 7 | The working prototype blocks this job | Compared side by side (post, what the man heard, what the woman heard). Unequal terms or a fee blocks it, every reason listed under the stamp. The worker hears one sentence, spoken aloud in Hindi. "Typed chat, simulated employer." (A screenshot of the prototype is on this slide.) |
| 8 | Fixed rules give one of four results | **Blocked** (an applicant is asked for money, or told a different rule for men and women), **Held** (lower pay, a pay cut, a closed job, differing answers, or a phone number that asked for money before), **Incomplete** (a question unanswered, or only one applicant got a reply), **Nothing found** ("we still never call it safe"). Side notes: *The agent only asks* (cannot pay, accept the job, make a promise, name a real worker or accuse anyone); *It tracks the phone number* (new company name, same number still held, and we ask about the earlier fee); *No AI picks the result* ("No language model is used yet. When one is added, it will only word the questions."). |
| 9 | Why we send two applicants | Bad jobs (of 9) that still got through: only read the post **9**; man applies **4**; woman applies **1**; both **0**. "Only both together caught all 5 cases of unequal treatment." Limits: we wrote both the 10 test employers and the rules; the one honest employer was not flagged; on machine-written texts it had not seen the fee reader missed **13 of 80** scams and blocked **5 of 80** honest ones ("changed since, not re-tested"); **no real employer has been tested**. |
| 10 | After a worker says yes, we lock the wages | "The worker never pays anyone." Before travel: employer locks six days of wages plus fare in their own account; terms saved under a short code. Travel: nobody travels until the fare is paid. Working: each day's wage paid from the locked money. Payday: bank record checked against the worker's answer; if short, the job is held and a SAMADHAN labour complaint is drafted. "Payments use a mock of UPI Reserve Pay, so no real money moves yet." |
| 11 | Anyone can check the receipt without us | Verified / Failed / Not anchored (never claims a pass without published anchors). Runs offline: "A 131-line Python file". Goes to the labour office (SAMADHAN complaint). "Money moves one way: employer to worker only. No step in the code can charge a worker." |
| 12 | Each job protects the next worker | Kept as totals, no worker names. Employer record (finished jobs paid as promised); new question (when a promise breaks, employers in that trade are asked next time); old number (a phone or UPI id that asked for a fee is held even under a new company name); **one phone call** (next to build: a worker reads out any employer's number and hears the record). |
| 13 | The three hard parts in the brief | **Fake listings:** 7 of 56 scams missed by the fee filter on held-out texts (keyword filter missed 24); ghost jobs: employer behaviour flags 81% by day 7, 4% false flags (simulated); *Built*. **Bias:** at most 8 applicants on one job with fair allocation vs 37 with plain ranking (simulated); everyone still gets an option; *Built, tested on a simulated district*. **Skill from video:** 20 seconds of hands at work, people who have seen that work vouch for it; AI only prepares the clip, never scores the person; *Vouching logic built, clip capture not*. Footer: held-out texts share an author with our own, so strangers' scams will be harder to catch. |
| 14 | Who could pay, and what we build next | Possible buyers (**none asked yet**): ITI placement cells; employers who want a checked badge; brands that audit supplier factories. Employers pay a fee on day 30 only if the worker stayed and was paid. Works today: two-applicant test and fee filter; employer check call (typed); wage lock, payday check and receipts (simulated money); **267 automated tests**. Next: join the test to the wage lock; hide blocked jobs from workers; get employer consent when a job is posted; let a Lyzr model word the questions; test with replies written by outsiders. Closing question to the mentor: "Which buyer should we talk to first?" |

Note the deck's honest-limits habit: it states "simulated", "not built", "none asked yet", "not re-tested" on the
slide. Keep that.

---

## 4. The numbers, and where each comes from

| Figure | Source | Honest status |
|---|---|---|
| 40–50% hires fail in 3 months; 2–3 months to hire | Organisers' problem statement | Quoted |
| 34 of 38 wage cases remanded for lack of evidence | Ernakulam adalat report, Dec 2023 (one court) | Quoted; one court only |
| 80% migrant workers no written contract | Aajeevika Bureau field research | Quoted |
| 9 / 4 / 1 / 0 bad jobs cleared (listing only / Suraj / Suman / both); 0/5, 0/5, 1/5, 5/5 sex differences seen; 0 honest flagged | `judwa_metrics.json`, `python3 -m pakka.judwa.bench` | 10 employers **scripted by us** with rules we wrote. Shows what the design can see, not accuracy on strangers |
| Gate on dev set G: 0 missed of 1,028 scams, 0 blocked of 972 honest (keyword baseline B1 missed 196 and blocked 407) | `metrics.json` | Generated by our own templates; development only, **not proof** |
| Held-out A: rules miss **7 of 56** scams, block **5 of 43** honest (B1: 24 and 13) | `metrics.json` | Written by the same author as the dev texts; optimistic. Deck quotes "7 of 56" |
| **Blind round 4**: 160 fresh machine-written texts, written without sight of the rules, each checked once: **13 of 80 scams missed, 5 of 80 honest blocked** | README, `NEW_DIRECTION.md` | The last result from a tester the rules had not seen. All 18 errors fixed since; **new rules not blind-tested**. The deck still quotes 13 and 5 |
| Gate latency p50 0.203 ms, p95 0.249 ms | `metrics.json` | Local measure |
| Fair allocation: job-exposure Gini 0.059 vs 0.751 plain; max 8 vs 37 applicants on one job; all 60 workers get an option (60 workers, 24 jobs, 8 seats) | `metrics.json` M13 | Simulated market, our assumptions |
| Ghost jobs by day 7: recall 0.807, false flags 4.3% overall (new employers 7.8%, established 2.1%); day 14 recall 0.954 | `metrics.json` M14/M15 | Simulated; threshold chosen on a different market from the one scored. New employers flagged ~4x as often, so the ranking penalty for new employers is capped |
| 267 tests pass | `python3 -m unittest` (run 15 Dec 2026, 6.3 s) | `pitch/JUDWA_BIBLE.md` still says 265: stale |
| Earlier red-team (README): original gate on 99 held-out texts missed 39 of 56 scams and blocked 18 of 43 honest; rebuilt gate misses 7 and blocks 5. Third corpus (160 texts written with the rules in view): first run missed 60 of 80, blocked 24 of 80 | README | History of how the gate was hardened |

Rule: **every number on a slide comes from `metrics.json` or `judwa_metrics.json`** (regenerate with
`python3 -m pakka.eval.metrics` and `python3 -m pakka.judwa.bench`). Never invent a figure.

---

## 5. The codebase

Python 3, **standard library only**, nothing to install. Python 3 plus a static HTML/CSS/JS front end. No database, no
sign-in, all state in memory (restart resets it). ~5,000 lines of Python in `pakka/` + 237-line server, 20 test files.

### 5.1 Run it

```bash
python3 ui/server.py            # http://127.0.0.1:8765  (port optional: python3 ui/server.py 8765)
python3 -m unittest             # 267 tests, ~6 s
python3 -m pakka.eval.metrics   # rewrites metrics.json
python3 -m pakka.judwa.bench    # rewrites judwa_metrics.json
python3 pakka/khata/receipt.py receipt.json anchors.txt   # offline receipt check (exit 0 VERIFIED, 1 FAILED, 2 consistent-not-anchored)
```

`.claude/launch.json` has a `pakka-demo` preview config (python3 ui/server.py 8765).

**Hosted demo:** https://pakka-demo-1hou.onrender.com (Render free plan, `render.yaml`; first visit can take a minute
to wake; the server answers HEAD so the host's wake check works). Hosted mode binds `0.0.0.0` when
`RENDER_EXTERNAL_HOSTNAME` is set and accepts only that Host/Origin; **every visitor shares the same simulated
state**. Locally the server accepts only 127.0.0.1/localhost/[::1] Host headers (anti DNS-rebinding), requires
`Content-Type: application/json` on POST, caps bodies (4 KB; 16 KB for `/api/judwa`), caps connections at 64, and
sets CSP and other security headers.

### 5.2 Screens (`ui/static/`)

| Route | Purpose |
|---|---|
| `/` | Landing page: one job, send you to the test. Shows the two-applicant table (₹14,000/₹11,000, No/₹1,500, "Blocked"), the 9/4/1/0 chart |
| `/play` (also `/judwa`) | **The test**, four steps with one dark forward button: 1 The ad, 2 We apply (Suraj and Suman, Hindi and English, Voice on), 3 Verdict (stamp + the one worker line, plus "same phone, new company name" and "quietly edit the record" tamper beat), 4 You try ("Now you be the employer": type your own replies to each applicant). `/judwa#end` jumps to the finished state, `/judwa?en#end` in English |
| `/stage` | **Locked pay**: scripted six-step walkthrough, one button at a time (week's pay locked, day-1 pay reaches Ravi, another factory pays short, worker says why, next call asks about it, employer pulls the money); plus "You are the Ludhiana supervisor" call form and a "check a message before you pay" fee checker |
| `/proof` | Four headline figures and what `metrics.json` measures and does not |
| `/worker` | Worker app: English by default (Hindi one tap away), read aloud by the device voice, answers as numbered keys, jobs, Sach Card, receipt/anchors download, evidence sheet, message checker |
| `/employer` | Employer desk: post a job (no field where a worker pays), take the check call, lock wages, pay fare, days, payday entry |
| `/board` | Money board for an audience: every rupee drawn toward the worker, tiers, learned questions, ledger and anchors |
| `/desk` | A human at a JanAI Café or PAKKA: holds, reports, disputed days, queued calls. "The agent cannot press any of these buttons." |

Menu (`nav.js`): The test, Locked pay, Proof, then a "Full app" group (Employer, Worker, Money board, Review desk).
Mobile has a slim brand bar and bottom tabs, with the forward button pinned above them. Visual direction is in
`DESIGN.md` (parchi slip with ink border and hard shadow; one-way line; 2px ink borders, 12px corners, hard offset
shadows; Archivo fonts served locally; result levels always carry a word, never colour alone; Hindi uses the
phone's own face).

### 5.3 Core packages (`pakka/`)

| Package | What it does |
|---|---|
| `judwa/` | **The twin test.** `engine.py`: agent (`next_question`: ask or leave; four goals `vacancy, pay, cuts, fee`; each asked at most twice, `MAX_TRIES=2`), reply readers (`read`, `heard`: regex rules in Hinglish/Devanagari incl. `gender_rule`), `judge` (verdict), `worker_line` (one Hindi + English sentence). `story.py`: the two scripted listings (L1 Sharma Placement ₹14,000; L2 "Global Manpower Services" ₹15,000, same contact number) and `state()` which recomputes everything from the typed messages, including number memory (same contact, new company name -> `seen_before` hold and the next test asks about the earlier fee's pretext) and a hash-chained seal of the whole chat with a "tamper one rupee" demo. `bench.py` writes `judwa_metrics.json` |
| `gate/` | **Fee gate**, code only, runs before anything else: `normalize` (deterministic, linear time; number words in Hindi, Punjabi, Marathi and seven other scripts), `rules.check` (F1 payee, F2 ask to pay, F3 fee named, F4 money beside unreadable script, F5 too long to read, F6 non-salary amount with a way to hand it over), `payee.PayeeBook` (keyed hashes of UPI ids, phones, accounts, IFSC; a blocked payee holds later listings with clean wording; can only lower trust), `second_voter` (character n-gram naive Bayes, can only hold, **not wired into the live listing flow**), `extras` (brand and biased-wording warnings), `scripts` (word tables) |
| `call/` | Employer check call: fixed question plan (+ learned questions per trade), two independent extraction passes that must agree, read-back, keypress fallback, "a fee said in any answer counts". Typed text only; no speech or telephony |
| `compare/` | Listing vs call; critical fields need a transcript span and a keypress; checks hidden deductions and leave; tolerance about ₹100 or 1% |
| `tier/` | `tier()` a pure function. Levels BAND (Blocked), RUKA (On hold), KACHCHA (Unchecked), JAANCHA (Checked), PAKKA (Locked). **No AI output can raise a tier** |
| `placement/machine.py` | Event-sourced `Platform` state machine over a hash-chained ledger. One wage lock per listing sized for every seat plus fare; `BLOCK_DAYS = 6`; check-in days 1/7/30; frozen terms after lock or acceptance; fare before travel; disputed days; reports (one holds, two or a review block; only an applicant can report); strikes; cause loop; cooling-off 90 days |
| `lock/mock_partner.py` | **Simulated** UPI Reserve Pay (cap ₹10,000, max 90 days). **No method can debit a worker**; payday payments are read back from the partner; whole-rupee ints only. Rules are as described in vendor docs and **need checking against NPCI circulars** (the repo cites Consolidated Circular §16; NPCI says a block is revocable and "not a guarantee", which is why fare-first with an ordinary UPI payment is the part that does not depend on it) |
| `khata/` | `ledger.Khata` hash-chained ledger + `payday()` check (fails toward the worker: a missed check-in is unknown, never absent); `merkle` (RFC 6962-shaped); `receipt.py` (131 lines, `hashlib` + `json` only, copyable alone); `anchor.py` (append-only `day size root` log; empty never counts as a pass); `complaint.py` (SAMADHAN-ready sheet from the ledger only; a damaged ledger cannot produce one) |
| `promise/` | `seal.py` (SHA-256 over canonical promise, 60-bit short code a worker can read over the phone), `causes.py` (cause routing, `QuestionBank` learns questions per trade; one worker's answer can hold a listing but not lower a record alone), `records.py` (kept-vs-broken records for employers/vouchers/sathis, never workers; uses mean minus one SD), `returns.py` (festival/season return proposals) |
| `sach/` | Sach Card: what the worker actually keeps after room, food, travel, phone, trips home; festival and legal warnings |
| `match/` | Hard filters, fair allocation (min-cost max-flow, stdlib), ghost-job risk from behaviour (can only lower/hide) |
| `trust/` | Per-worker code word in genuine messages; Hunar Clip vouching with anti-ring rules (weight only after a vouch is borne out by a paid placement; kin never independent; settle once) |
| `app/service.py` | `Service`: adapts the core for the screens; seeds four demo listings (Demo Electricals, Ludhiana factory, Demo Knitwear, QuickKart Staffing); `Ravi`, age 22, fare ₹600; `PLACES` Bahraich and Ludhiana; trades electrical/factory/shop/dhaba |
| `demo/scenario.py` | Scripted `Story` for the Locked-pay screen; `supervisor_call`; `split_screen` |
| `eval/` | Dev set generator, baselines (B1 keyword filter, B3 identity check; **B2 AI-only is not implemented**), simulations, `metrics.json` writer |

HTTP API (all POST JSON except where noted): `/api/judwa` (state from messages), `/api/do` (named actions: post,
start_call, call_text, call_key, call_skip, call_keypad, match_listing, interested, lock, accept, fare, revoke,
work_day, documents_taken, employer_pay, worker_pay, cause, report, resolve_day, review), `/api/call`, `/api/check`
(paste a message, fee gate), `/api/screen`, `/api/sheet`, `/api/story`, `/api/reset`, `/api/restart`; GET
`/api/view/{worker,employer,board,desk,proof}`, `/api/anchors`, `/api/start`.

### 5.4 Invariants the tests hold (`tests/`)

- The worker is never debited; money moves only employer -> worker.
- A fee found by the gate stays blocked; a fee admitted on the call stays admitted through any later call.
- A locked tier needs a live block still covering every seat, the fare and all unpaid days, a clean call and the
  worker's consent.
- Pay terms freeze at lock or acceptance. What is paid is what was sealed.
- No worker travels without the fare already paid.
- One report holds a listing; two, or a review, block it. Only an applicant can report.
- One worker's answer can hold a listing but cannot lower an employer's record alone.
- "Paid as promised" needs a bank-record-backed payday and counts once.
- AI can lower a tier or hold a listing, never raise one.
- A damaged ledger cannot produce a complaint sheet.
- **Judwa rules:** silence never clears a job ("nothing found" needs all four questions answered on both phones);
  no take-backs (more talking can never move a stop/hold to something better); a fee stays after a later denial.
  Checked on thousands of random conversations; `tests/test_placement.py` checks money invariants after every step
  of 1,500 random event sequences.

### 5.5 Verdict levels (Judwa)

| Level | Stamp (Hinglish) | When | Result |
|---|---|---|---|
| stop | PAISE MAANGE / NIYAM ALAG | Money asked of an applicant, or a rule by sex stated | Blocked |
| hold | BAAT BADLI / PURANA NUMBER | Pay below listing, deductions, differing answers, a closed job, a number that asked money before | A person looks |
| unclear | ADHOORA | A question unanswered, or only one phone | Not cleared |
| nothing | KUCH NAHI MILA | All answered, all matching | Shown to workers, never called safe |

Worker line examples (code-written, Hindi + English): "We went first. They asked for ₹1,500. Do not pay." / "Written
₹14,000, told ₹11,000." / "Nothing wrong found this time. Still, never pay."

---

## 6. What is simulated, not built, or weak (state these before a judge does)

- **No language model anywhere.** Lyzr (the sponsor) is **not wired**. "Quality of AI" is the weakest rubric line.
  Plan: a model may only *word the questions*; it must not read replies, pick a level, or add questions about money
  we would pay or any promise. Fixed lines stay as fallback. Needs the user's Lyzr key.
- Employers, both applicants, numbers, registration, costs, money: all **simulated**. Chat is **typed**; no voice
  calls, no speech recognition (questions are only read aloud by the browser's voice).
- The twin test and the money steps run **separately**: the verdict does not yet hide a listing on `/worker`, and
  there is no consent line at posting or "approve this test" button (human approval before a test is not built).
- The gate and readers are **rules, not a model**, written and tested by the same author; blind-test result 13/80 and
  5/80; the rewritten rules have not been blind-tested. The Judwa readers' own blind test (someone outside the team
  types 40 replies as an employer) is **not done**. Real scam/real job corpora (S and R) are not collected;
  `eval/heldout/` (git-ignored) is where an outside owner would put them.
- Ghost and fairness numbers come from simulated markets with our assumed behaviour rates.
- No sign-in; every action on every screen is open to anyone at the machine. A real deployment needs the employer's
  UPI mandate and the worker's phone number to identify them.
- Reserve Pay is a mock; no payment partner has agreed; NPCI rules need checking against circulars. Placement-agency
  licensing and a DPDP review of recording are not done.
- Vouching has no desk workflow yet; vouch weight cannot yet vest over time; clip capture (skill from video) is **not
  built** (Judwa "does nothing for it").
- State is lost on restart; the anchor log is a local file, not public; receipts are only as good as where anchors
  are published. Hindi needs a native speaker's review; employer call transcript is Hindi/Hinglish only; no QR code
  for the board.
- No designer reviewed the screens; **no real worker or employer has used PAKKA**. No buyer has been asked.
- Retention (do workers stay longer?) is **not claimed**; it is what a pilot would measure. Job creation is not
  claimed ("we protect placements; we do not create jobs").

---

## 7. Hard questions and the answers prepared (from `JUDWA_BIBLE.md`)

| They ask | Answer |
|---|---|
| Is this not deception? | Posting a job means agreeing it may be tested at any time; the employer sees the result and can reply. Not testing people who never agreed without legal advice. (Consent-at-posting is *not built yet.*) |
| Will employers spot your calls? | Some will guess; they cannot be sure, so they must treat every applicant as possibly ours |
| One chat proves bias? | No. A *stated* rule is evidence. A quiet difference is a reason to look and counts only if it repeats |
| Isn't this a keyword filter? | The filter reads the listing and passes it. What blocks it is what two different people were told |
| What is simulated? | Employer, both applicants, numbers, registration. Typed chat, no calls, no model |
| Skill from video? | This does not do it; a 20 s clip stays on the roadmap |
| Spam on small employers? | Two short chats per listing, four questions each |
| Patents? | Notes list an active IBM patent (US10944790B2) on decoy accounts that bait scammers; ours tests listed employers who agreed, a different design. Claims need legal reading before any venture use |
| What failed? | Readers misread 11 phrasings in the first attack (e.g. "paise nahi lagenge") |
| Isn't this just escrow? | Money-first and signed receipts exist elsewhere (an open-source Apache-2.0 gig escrow, Rozgar, pushed 9 Dec). Ours differ in place and party: on-site work in rupees, the employer's own UPI account, a payday check against the promise, a public employer record. Say it before a judge does |
| Will a dhaba lock ₹2,100? | Unknown, still a hypothesis; the pilot tests it |

Related decisions the user wants from the mentor (from `NEW_DIRECTION.md`): lead with the audit framing or not; name
rival repos on a slide or keep them in notes (answered: keep them out); which of three pilots first (a JanAI Café
district, an ITI placement cell, one factory's supervisors). The deck's current question: "Which buyer should we talk
to first?"

---

## 8. Business

- **Payer order:** (1) employers: success fee due on day 30, **only if the worker is still there and was paid as
  promised** (amount to be set after measuring cost per call); (2) skilling programmes and ITIs paying for verified
  placements (the CAG found unverifiable PMKVY placements: *confirm from the report before quoting*); (3) later and
  optional, lenders. **Never the worker**, not even a café charging ₹20 (reportable like any fee).
- Buyers to test, none spoken to: ITI/skilling placement cells ("before sending 30 students to a factory, send two
  who do not exist"); employers wanting a "tested" mark; brands that audit supplier factories.
- Wedge: forward-to-check. A worker forwards an employer's number or message from any channel and hears the record;
  "no record" is an honest answer that makes the employer want one. Works with none of our own listings.
- Why an employer joins: being readable brings workers; a dated record of kept wage promises is useful later to
  lenders or skilling programmes. A proprietor's record is personal data under DPDP, so joining must be opt-in with
  notice and a way to dispute an entry.
- Entry channel: JanAI Cafés and "sathis" (ITI cells, SHG didis, CSC operators, honest thekedaars). Digitise the
  trusted middleman, don't remove him. Sathis paid per kept placement from the employer's fee.
- Risks named: small-employer drift (past job apps drifted to big payers), Reserve Pay eligibility, placement-agency
  licensing, DPDP.

---

## 9. Competitive landscape (from `pitch/NEW_DIRECTION.md`, read from GitHub 10 Dec; keep names out of the deck)

Other Problem 8.2 repos build voice intake, AI-scored skill video, listing scam checks, matching, ratings, Glicko
scores for workers, and ghost-job detectors. None moves real money (one has test-mode only), none hash-chains its
log, publishes anchors or ships an operator-independent checker. Almost none has a licence, so we take **methods,
never code**. Why this and not a better matcher: retention (40–50% fail) is not touched by matching; a Bangladesh
migration trial found information alone moved no one while paying the fare moved 22 points; text alone is near
chance for ghost jobs (AUC 0.53) while employer behaviour catches 79–86% by day 7 (simulated); records inside a
platform die with it (Kormo shut 2022; e-Shram registered 31 crore, its pension reached 51 lakh); workers trust
people, not apps.

---

## 10. Where everything lives

In the repo `/Users/arushjain/Documents/pakka-app` (git, branch `main`, remote https://github.com/ArushJain-697/PAKKA.git; five
commits, last `ba6f4f1` "Show every screen in the menu, surface the Money board record, open Worker in English";
working tree was clean before this file):

- `README.md` (the long public description + red-team record + limits), `DESIGN.md` (visual direction),
  `metrics.json`, `judwa_metrics.json`, `render.yaml`, `.gitignore` (`__pycache__`, `.env`, `/data/`, `eval/heldout/`).
- `pitch/` (**not in git per the user's memory note**; check `git status` before assuming): `PAKKA_pitch.pdf`,
  `JUDWA_BIBLE.md` (11 Dec bible for the twin test; has the demo-video script, rubric mapping, hard questions, ticket
  list), `NEW_DIRECTION.md` (10 Dec audit framing and rival read), `DECK_ANTISLOP_GATE.md` (old 17-slide deck
  checks), `deck_before_judwa/` (10 Dec deck source).
- `tests/` (20 files incl. `tests/data/gate_adversarial_dev*.json`), `ui/server.py`, `ui/static/*`.

Outside the repo, in `~/Documents/PAKKA/`: `00_HACKATHON.md` (event facts), `MASTER_BIBLE.md` (80 KB, the full older
design: Ravi story, parchi, sach card, kaam khata, tiers, business, demo), `BIBLE.md`, `RED_TEAM_LOG.md`,
`HOW_WE_WORKED.md` (a diary for juniors), `research/` (patents, job postings, engineering blogs, failures, field
trials, rival methods, hackathon winners, directions). Hackathon method: `~/Documents/Hackathon-cheatcodes/`.

Vocabulary: **Parchi** = the sealed promise slip; **Sach Card** = what the worker keeps; **Kaam Khata** = the
hash-chained work ledger; **Hunar Clip** = 20 s skill clip with vouching; **Judwa** = the twin test (twins);
**sathi** = trusted local helper; **SAMADHAN** = the Labour Ministry's wage-complaint portal (PAKKA's sheet points
to it, does not replace it); **JanAI Café** = the organisers' assisted-access centres. Tiers: Blocked, On hold,
Unchecked, Checked, Locked (internal names BAND, RUKA, KACHCHA, JAANCHA, PAKKA). Demo cast: Suraj and Suman
(twins); Ravi (22, Bahraich, took a Ludhiana job: composite, say so); Sunil (the far-job worker who got ₹11,000 of
₹12,000); employers Sharma Placement, Global Manpower Services, QuickKart Staffing, Demo Electricals, Ludhiana
factory, Demo Knitwear. All invented.

---

## 11. Open tickets (priority order, from `JUDWA_BIBLE.md` plus the deck's Next column)

1. Hide stopped and held listings on `/worker`. Done when a stopped listing cannot be opened there.
2. Consent line on posting and an "approve this test" button; no test starts without both.
3. Lyzr model words the questions, with fixed lines as fallback; must be unable to add a money or promise question.
4. Held-out replies from someone outside the team; held-out fee-gate blind test of the rewritten rules.
5. Record the demo video (~2:30 script in `JUDWA_BIBLE.md` section 9: Suman's chat, the clean listing, Suraj passes,
   Suman's stamp, the worker line aloud, same number new company name, change one rupee and the record breaks,
   the numbers table with the caveat first, close). At the finale add "you be the employer" and hand the laptop to a
   judge; keep a clean-run recording as fallback.
6. Finale only: two real phones labelled Suraj and Suman, QR to the judge's phone over our own hotspot.
7. Join the twin test to the wage lock (one flow from post to payday). Cut from the live demo: money board, review
   desk, wage-lock walkthrough, unless that join is built.
8. Talk to a first buyer (ITI placement cell is the likeliest); refresh any deck slide only after reading the live
   artifact.

Self-score on Bhavya's 120-point card (the user's mirror, not a verdict): 96/120, "go" at 85; weak lines: partner
tech (Lyzr, 0) and quality of AI (3).

---

## 12. Known stale or inconsistent items (do not trust blindly)

- `JUDWA_BIBLE.md` says 265 tests; actual is **267**. It says the deck was "10 slides"; it is **14** now.
- `DECK_ANTISLOP_GATE.md` describes a 17-slide deck with EB Garamond/DM Sans and a red `#B3361C`; the current deck
  and app use Archivo and red `#C4231A`.
- `pitch/` is outside git by the user's choice (so the mentor copy has no tool traces); the live deck artifact may
  have been edited by the user after the PDF.
- Prototype deadline: 13 Dec (notes) vs 15 Dec (event page). Today is 15 Dec; verify status on HackCulture.
- The 13 of 80 / 5 of 80 blind figures describe the **fee gate on listing texts**, not the Judwa reply readers.
- The README documents 8 screens; the user-facing menu shows three plus a Full app group.
