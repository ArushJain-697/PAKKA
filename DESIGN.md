# PAKKA design direction

A recruiter-call demo and assisted worker follow-up, in the pitch deck's paper-and-ink language. The older simulated job-to-payday flow remains a secondary prototype.
Dial: ENERGY 2 / RHYTHM 2 / MOTION 1.

## Identity

- Archivo comes from the pitch deck and makes amounts easy to pick out. Fonts are served locally; Hindi uses the device's own typeface.
- Off-white paper (#F7F6F2), white slips, ink (#141414) and readable grey (#55554E). Red (#C4231A) marks a finding that needs attention. Neutral dividers use #DCDBD3 and #ECEBE6.
- The job slip is the main visual: the advertised amount, what each applicant heard, and what changed. Its hard offset shadow distinguishes it from supporting information.
- Amounts are large; labels are quiet. Spacious headings set the pace, and close spacing connects each amount to its meaning.
- No stock illustrations, background patterns, gradients, decorative icons or automatic animations.

## Screen jobs

- Landing: show the product's central idea and lead into playing the recruiter. One primary button.
- Call: one ad, one applicant, one conversation. Use the existing paper job slip and large spoken words; no decorative waveform or fake activity. Consent precedes microphone access. Show only the current utterance; transcripts and setup instructions are disclosures.
- Call result: an actual saved recruiter quote, the condition it raises and a human review action. An interrupted call stays incomplete. A call without findings never certifies a recruiter. The next action tries the other applicant; no preset recruiter replies are sent to the model.
- Your job: one current task beside the saved job slip. Visitors type the terms and answers; the server decides which actions are available. Preserve the actual outcome, including blocked jobs and underpayment.
- Saved record: keep exact answers, payment entries, downloads and implementation details in a disclosure. The primary flow stays about the worker's next decision.
- Job test: the ad, the two applicants, the result, then the visitor's answers. One stage is visible at a time.
- Comparison: show Suraj's answers first. The visitor chooses when Suman asks. On a phone, amounts stay in the table and exact replies sit in a disclosure.
- Visitor's turn: one question, two applicants, and a result from the server. Changing questions preserves replies. A failed request replaces the old result with an explicit unavailable state.
- Locked pay: one current event and one forward action. Saved records, call forms and examples are separate disclosures.
- Proof: compare the four methods on one chart. Keep the limits beside it, including the blind-round errors and the absence of real employer tests.
- Worker: short job choices and one selected job. Show what remains after estimated costs and the next action; costs and reporting tools open when needed.
- Employer: choose a listing, answer its questions, then handle pay. Locked terms cannot be re-called from the UI.
- Board: payments and current jobs first; records and learned questions on request.
- Review desk: jobs and disputed days needing a person's decision, with explicit empty states.
- Helper desk (`/help`): a real saved list with a person's next action. Intake asks about the worker, the offer and permission in three steps. No sample workers or invented activity appear in the list.
- Worker record: four task choices, with one task visible. The paper offer leads to a call; the call returns to this record. A judge invitation exposes the offer and connects the judge's call without opening helper records.
- Tell worker: prepare text in the selected language, retain its source, then make audio or explicitly request a phone callback. Loading and provider failures stay visible. Downloaded audio supports listening later without another synthesis request.
- Follow up: identify a person, action and date. Completed review is an administrative status, never a job-safety stamp. Independent checks and history sit in disclosures.
- After joining: dates first, then one worker question at a time about room, deductions, originals and wages. Exact reported words remain separate from the recruiter's transcript. A concern reopens follow-up.

## Navigation and phone layout

- The landing page leads into the recruiter call. It explains the job ad, the conversation and the saved brief. Earlier job-to-payday and scripted examples sit in a collapsed disclosure; they are separate from the live call.
- Full app starts folded on guided pages and open on app pages at desktop sizes.
- On a phone, the brand and simulated-demo label sit at the top; navigation sits at the bottom. The Full app menu closes with Escape or an outside click.
- The guided forward action stays above phone navigation. The visitor's answer editor uses a normal-flow forward action so it cannot cover the result.
- Layouts reflow at content breakpoints. Worker choices scroll within their own strip on a narrow screen; the page itself must not overflow.
- Preserve horizontal centring of the main content, including the pre-existing centring change.

## Words and evidence

- Use plain words and name each button's action. No claims about real-world accuracy or invented customer trust.
- All sample jobs, applicants and payments are explicitly simulated. `/play` connects the user's job check to work and payday. `/judwa` and `/stage` remain separate examples, not live calls or bank integrations.
- Results use words as well as colour: Blocked, On hold, Incomplete and Nothing found. Passing these replies is not a claim that a job is safe.
- Worker screens open in English, with Hindi one tap away. Read aloud uses a local device voice, with a visible explanation when one is unavailable.
- Worker keypad answers retain their numbers. A disputed day waits for a person rather than being labelled unpaid.
- Promise codes and downloadable receipts remain available. Technical verification instructions belong beside the downloads, not in the main action flow.
- The working demo's pay, reserve, daily wages and shortfall come from the Python service and the visitor's inputs. Example pages use the scripted scenario, `judwa_metrics.json`, `metrics.json` or the documented blind-round result.

## Interaction standards

Native controls, visible keyboard focus, skip links, labelled forms, loading and retry states. Primary controls have at least 44px targets. Selection survives screen updates. Reduced motion disables visual transitions. Check narrow layouts and every revised interaction in a real browser before delivery.
