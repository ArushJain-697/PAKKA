# Call demo review

20 December 2026. Applies to `/call` and the revised landing-page entry. Direction: the existing paper-and-ink pitch, ENERGY 2 / RHYTHM 2 / MOTION 1.

The interface and local integration checks below passed. **Live voice is not validated:** no API keys were available. Bolna/Sarvam is now the default integration; OpenAI remains optional. Browser checks use explicitly simulated provider events, with the real Python HTTP service and SQLite storage. Provider configuration and a live rehearsal remain required.

## Evidence

- Full Python suite: 316 tests passed in 7.183 seconds. The 16 new provider tests cover server-side transcript retrieval, call ownership, saved secrets, rejected browser submissions, conservative outcomes, retries and model request contracts.
- `tests/browser_bolna.cjs`: editable ad, microphone denial, bad code, mute, late transcript, provider record replacing a deliberately different browser preview, rejected browser verdict, saved brief, recruiter hang-up, and a failed review recovered after reload without another call.
- Bolna flow and landing: six states at 320, 390, 768, 1024 and 1440px, 30 layout checks without overflow. No uncaught browser errors.
- `tests/browser_voice.cjs`: microphone denial, bad access code, mute/unmute, editable ad, saved transcript, review, download, independent second call, dropped connection, saved-link navigation and comparison across applicants.
- Five screen states at 320, 390, 768, 1024 and 1440px: 25 layout checks, no horizontal overflow. No uncaught browser errors.
- The comparison checks require genuine saved quote strings from both fixture conversations. The second live-conversation configuration does not receive the first conversation's answers.
- Desktop and mobile screenshots inspected in `/private/tmp/pakka-ui/voice-*.png` and `bolna-*.png`; logs in `voice-checks.json` and `bolna-checks.json`. All fixture screenshots contain test data, not a real model response.
- Contrast script: soft text on paper 6.95:1, red on paper 5.39:1, white on ink 18.42:1.
- JavaScript syntax and `git diff --check` passed.

## Delivery gate for the interface

| Check | Result and evidence |
| --- | --- |
| R-02 Copy | PASS: plain language and action labels; no em dashes in the added UI |
| R-03 Reflow | PASS: five widths across landing, setup, conversation, hold, incomplete, comparison and review-retry states |
| R-17 Statistics | PASS: no invented usage or accuracy numbers; the timer measures elapsed time |
| R-18 Testimonials | PASS: none added |
| R-23 Assets | PASS: existing branding, local fonts and job slip retained; no invented photos or illustrations |
| R-24 Navigation | PASS: HTTP tests resolve `/call` and all its local assets; actual saved-record links tested |
| R-25 Contrast | PASS: measured text pairs exceed 4.5:1; disabled controls remain explicitly labelled |
| R-26 Controls | PASS: available controls exercised; unavailable voice is disabled and explained, never simulated in the shipped UI |
| R-27 States | PASS: connecting, reviewing, missing key, denied microphone, rejected code, failed connection, pending provider transcript, failed review, retry, empty review and saved record. Failed analysis is not labelled as unanswered recruiter questions. |
| R-28 FAQ | PASS: no filler FAQ |
| R-32 Keyboard | PASS: native inputs, skip link and measured visible focus; heading focus follows screen changes |
| R-33 Source edits | PASS: direct source edits; no runtime style patching |
| R-34 Themes | PASS: one complete theme |
| R-35 Browser checks | PASS for UI: local app run and exercised; live provider behaviour remains explicitly untested |
| R-36 Claims | PASS: roleplay label, consent, quote context and unverified outcome; no claim of fraud detection accuracy |
| R-37 Direction | PASS: existing pitch direction extended in `DESIGN.md` before the call interface was delivered |
| R-38 Content | PASS: invented job and applicants labelled; recruiter speech comes from the call in live operation |
| R-39 Affordances | PASS: native controls, visible labels, selected radio states, mute pressed state, hover/focus/disabled styles |
| R-40 Loading | PASS: local fonts and deferred script; no remote decorative assets or fabricated performance figures |
| Purpose gate | PASS: hard shadow identifies the advertised job; red identifies a concern; large speech is the main call focus; no decorative waveform, gradient or icon collection |
| Liveliness | PASS: the job slip, spoken words and quoted conditions give each phase a distinct purpose and visual emphasis |
| C-1 Craft | PASS: the conversation keeps one current utterance prominent; detailed transcript is optional |
| C-2 Consistency | PASS: Archivo, paper, ink, spacing and buttons match the existing demo |
| C-3 Function | PASS for local integration: SQLite persistence, provider transcript retrieval, rejected client verdicts, quote validation, readable brief, download, comparison and retry exercised |
| C-4 Human use | PASS for checked browser states: readable contrast, responsive layouts, native consent and keyboard controls |
| C-5 Restraint | PASS: one primary action per phase; setup, transcript and earlier call stay in disclosures |

## Remaining live checks

Follow `docs/VOICE_SETUP.md`: configure the Bolna agent with Sarvam speech and conversation model, then add Bolna
and Sarvam keys plus the agent ID. Test actual Hindi/English speech, interruption, Zoom audio,
a disguised joining fee, an honest explanation, a refusal and two different applicant offers. Provider timing,
transcription and model interpretation are not proven by the local tests. Public hosting and a judge access code
are also required before another person can use an invitation link. No deployment was performed.

## Multilingual setup follow-up

Scope: remove the Hindi/English restriction from the conversation prompt, update the call-page hint and write `docs/BOLNA_SARVAM_SETUP.md`. Existing visual direction remains ENERGY 2 / RHYTHM 2 / MOTION 1.

- Copy and evidence PASS: the guide distinguishes provider coverage from rehearsed languages, dashboard settings from local changes, and original-language quotes from English review explanations. No speech-accuracy claim is made.
- Prompt consistency PASS: the guide includes the exact updated Bolna prompt template; the server now asks for the active call language. Provider-managed switching is configured in Bolna.
- Local behaviour PASS: 44 existing Python voice, Bolna and HTTP tests passed in 0.627 seconds. These tests use simulated providers.
- Reflow and interactions PASS: the existing Bolna browser checks passed across six states at five widths, including 320px. No horizontal overflow or uncaught browser errors. Setup screenshots at 390px and 1440px were inspected; the longer hint wraps cleanly.
- Guide delivery PASS: all fourteen numbered sections are present, code fences are paired, the copied prompt matches the project file, and the guide has no em dashes or trailing whitespace. Credentials remain placeholders.
- Purpose, typography, colour and controls N/A for new work: this update adds no visual assets, CSS, controls or animations. Existing interface checks above remain the design baseline.
- Live readiness remains open: no real multilingual call was made by this update. Configure the provider account and rehearse every advertised language. The local server needs a restart; a hosted copy needs the updated code deployed.
