# Demo UI review

Reviewed 19 December 2026 using antislop, antislop-ui, antislop-human, antislop-layoutmobile, antislop-copywriting and antislop-code.

The redesign follows `DESIGN.md`: ENERGY 2 / RHYTHM 2 / MOTION 1. It retains the pitch's Archivo, paper and ink, with red for findings. No external assets, UI framework or app dependencies were added.

## Verification

- 282 Python tests passed, including the local HTTP checks and saved-run lifecycle tests.
- `tests/browser_check.cjs` exercises the actual local server, not fixture-only HTML.
- 60 layout checks cover the landing page, new entry form, four two-applicant states, pay, proof, worker, employer, board and desk at 320, 390, 768, 1024 and 1440px.
- Another 40 layout checks cover eight working-demo states at the same widths. No document overflow, duplicate IDs or additional visible main headings.
- Browser checks recorded no uncaught JavaScript errors.
- Changed JavaScript files pass `node --check`; `git diff --check` is clean.
- Desktop and phone screenshots were inspected. Review screenshots and the browser check log are in `/private/tmp/pakka-ui/` on the development machine.

## Working demo follow-up

The original visual review did not make the backend visible enough. `/play` now creates an isolated job from user input and carries it through the existing Python rules. The two-applicant example moved to `/judwa`; the scripted pay story remains at `/stage`.

`pakka/app/runs.py` saves accepted actions in SQLite and rebuilds each run through `Service(seeded=False)`. The UI does not supply the result, allowed next actions, daily pay, reserve or shortfall. Each comes from the server. Retrying a request reuses its action ID; a stale revision returns a conflict instead of overwriting another tab.

| Check | Observed result |
| --- | --- |
| Custom ₹16,900 offer | Server calculates ₹650 per day and a ₹4,500 reserve |
| Typed answers and corrections | Pay, fees and leave require confirmation; reload preserves the pending question |
| Fee in a new job message | Job blocks before the employer check; no acceptance or reserve action is available |
| Lower pay during the check | Job blocks until the offer is corrected to the confirmed terms |
| Work away from home | Fare must be paid before a work day can be recorded |
| Lost response after recording a day | Retry produces one recorded day and one payment |
| Repeated salary request | One salary transfer, including after replay |
| Independent payday answers | Comparison waits for both sides; the first side's amount is not shown to the other |
| ₹1,000 underpayment | Server returns the exact shortfall, holds the job and includes it in the worker record |
| Full payment, worker answers first | Server returns FULL after the employer's matching transfer |
| Cash entry | No bank transfer is invented; a matching verbal report stays unverified |
| Separate runs | Different jobs preserve different outcomes |
| Server process restart | Job, payments, outcome and downloadable record match the pre-restart snapshot |
| Mobile form and keyboard state | Fields stack; focus moves to the current task; role controls expose their selected state |

The working flow stays within a ₹40,000 monthly-pay limit so six days and the fare fit the simulated reserve. Calls are typed, money is simulated, and there are no separate signed-in accounts. Example desks retain their own seeded state. The optional record disclosure explains these boundaries without putting implementation details in the main task.

## Interaction evidence

| Control or flow | Observed result |
| --- | --- |
| Start the job check | Suraj's four replies appear; Suman's replies wait |
| Ask Suman | Her replies appear beside Suraj's; lower pay, room charge and fee are marked |
| Result and additional findings | Blocked result; the remaining findings expand |
| Change company name | Same phone produces an on-hold response |
| Change a saved answer | Server reports that the saved answer no longer matches |
| Reply-language toggle | English/Hindi replies switch; the worker message follows the choice |
| Read aloud | Voice availability is checked; a device without Hindi speech gets readable feedback |
| Select a reply | Actual server returns Nothing found, On hold, Incomplete or Blocked |
| Choose another question | Previous replies remain selected |
| Type a reply | Reply is checked and its question opens |
| Failed answer request | Old verdict is cleared; answers remain; retry succeeds |
| Start over / browser Back | Guided stage and default replies restore correctly |
| Six pay actions | Each advances the state; the final button leads to Proof |
| Pay record disclosure | Employer states and the ₹350 day payment appear |
| Check-call form | Submitted values produce a result and expandable transcript |
| Fee checker | Fee request is flagged; an honest example gets a qualified no-fee result |
| Additional example disclosure | Both example jobs and take-home costs appear |
| Worker job choices | Exactly one job's details are shown |
| Worker costs and Hindi | Costs expand; language and document language change |
| Worker interest | Next step becomes waiting for the employer's wage lock |
| Employer wage lock | Worker can accept; repeat-call control disappears for frozen terms |
| Accept terms / mark day | Worker advances to work; the day payment is recorded |
| Receipt download | Browser receives the named receipt JSON file |
| Board pause / resume | Pressed state and update controls switch |
| Board records | Published-anchor download becomes available |
| Desk queue / reset | Queued messages expand; reset restores demo data |
| Proof disclosures | Method notes and detailed data tables expand |
| Phone menu | Opens; Escape closes it and returns focus |
| Keyboard advance | Enter advances the guided flow; next button has visible focus |
| Reduced motion | New reply cells have no animation |
| Phone reply disclosure | Exact conversation text remains available under the compact comparison |

## Delivery gate

### Hard gate

| Rule | Status and evidence |
| --- | --- |
| R-02 Natural copy | PASS: no em dashes or marketing buzzwords in the revised UI; buttons use direct action labels |
| R-03 Responsive layout | PASS: 100 viewport/state checks across both browser scripts; mobile fields stack and do not clip |
| R-17 Real figures | PASS: live-run amounts come from the server and submitted inputs; example charts use their existing metric files |
| R-18 Testimonials | PASS: no testimonials or customer claims added |
| R-23 Assets and authority | PASS: user authorised the redesign; existing wordmark/fonts retained; no invented people images or new logo |
| R-24 Navigation | PASS: every page and linked asset resolves; saved-run URLs, guided hash routes, Back and example navigation remain functional |
| R-25 Text contrast | PASS: muted text on paper 6.95:1; red on white 5.83:1; red on paper 5.39:1; muted text on neutral panel 6.29:1 |
| R-26 Functional controls | PASS: revised controls have real browser-tested actions, as recorded above; remaining business rules retain Python coverage |
| R-27 States | PASS: empty app views, disabled loading actions, explicit failed-verdict state, preserved answers and working retry |
| R-28 FAQ | PASS: no filler FAQ |
| R-32 Keyboard | PASS: native controls, skip link, visible focus, Enter activation and Escape focus return |
| R-33 Source edits | PASS: styles and behaviour edited in their source files; no runtime CSS patcher |
| R-34 Themes | PASS: one intentional paper theme matching the pitch; no incomplete theme toggle |
| R-35 Run and inspect | PASS: local app run, interaction checks, screenshots and console checks recorded above |
| R-36 Claims | PASS: simulation label remains visible; no performance, compliance or real-world accuracy claim added |
| R-37 Direction | PASS: existing pitch direction refined and recorded in `DESIGN.md` before implementation |
| R-38 Honest content | PASS: examples remain labelled simulated; proof puts test limitations beside the chart |
| R-39 Semantics | PASS: named native controls, labels, header/nav/main/footer landmarks, current states and reduced-motion handling |
| R-40 Loading mechanisms | PASS: local fonts, deferred scripts and no external media or third-party rendering dependency |

### Purpose gate

| Rule | Status and reason |
| --- | --- |
| R-01 Colour | PASS: red is reserved for a problematic amount or blocked result; no coloured background panels |
| R-04 Icons | PASS: no decorative icon library; existing initial wordmark retained |
| R-06 Type | PASS: locally served Archivo matches the pitch; amounts are larger than labels |
| R-07 Background | PASS: plain paper background; dot pattern removed |
| R-08 Arrows | PASS: arrows remain in money flows to show the payer and recipient |
| R-09 Badges | PASS: small status labels communicate actual server state |
| R-10 Glass | PASS: no blur or glass surfaces |
| R-12 Shadows | PASS: hard shadow identifies a job/pay slip; controls and supporting panels stay flat |
| R-13 Glow | PASS: no decorative glows |
| R-14 Cards | PASS: slips represent individual records; supporting material uses rows and disclosures |
| R-19 Motion | PASS: visitor advances the comparison; only a short reply-state transition remains, disabled under reduced motion |
| R-22 Illustration | PASS: the actual example job is the visual; no unrelated illustration |

### Liveliness and craftsmanship

| Check | Status and evidence |
| --- | --- |
| Dials and direction | PASS: ENERGY 2 / RHYTHM 2 / MOTION 1 documented in `DESIGN.md` |
| Focal point | PASS: advertised amount, comparison, result, current pay event or selected job leads each screen |
| Space and rhythm | PASS: headings, slips, comparisons and disclosure lists have different roles and spacing |
| Accent | PASS: restrained red identifies the consequential findings |
| Identity | PASS: the job slip and two-applicant comparison belong to PAKKA's actual product |
| C-1 Intentionality | PASS: decisions and reasons recorded in `DESIGN.md` |
| C-2 Completeness | PASS: current flows remain connected to the Python server; no static stand-in for results |
| C-3 Content | PASS: removed template landing sections and repeated totals; detail is available on request |
| C-4 Resilience | PASS: responsive, keyboard, request-failure and reduced-motion checks |
| C-5 Evidence | PASS: prototype limits remain explicit; no invented results |
| R-05 Structure | PASS: each screen follows its task rather than a generic dashboard layout |
| R-11 Shape | PASS: square slips, small-radius controls, round markers only for actual steps/selections |
| R-15 Actions | PASS: specific labels such as “Let Suraj apply first” and “Set aside Ravi's first week” |
| R-16 Words | PASS: no added sales language or technical setup instructions in the main UI |
| R-20 Identity | PASS: pitch typography, job slips and comparison layout retained |
| R-21 Theme | PASS: fixed light theme reflects the pitch and readable printed evidence |
| R-29 Palette | PASS: neutrals and one red accent |
| R-30 Originality | PASS: product-specific composition; no copied product template |
| R-31 Reasons | PASS: palette, type, spacing, layout, shapes and interaction decisions documented |

No performance score or real-device accessibility certification is claimed. Browser checks used headless Chromium; physical phone keyboards and installed speech voices still depend on the device. No real employers, payments or telephony were introduced.
