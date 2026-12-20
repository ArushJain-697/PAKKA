# Worker support review

20 December 2026. Scope: `/help`, worker-linked calls, judge invitations, provider adapters and the updated pitch. Existing direction retained: Archivo, paper and ink, red only for findings. ENERGY 2 / RHYTHM 2 / MOTION 1.

## Evidence

- Full Python suite: **338 tests passed**. The worker-support tests exercise consent, helper access, saved offers, invitations, call ownership, stale writes, idempotent retries, unresolved reviews, independent checks, due dates, worker quotes, reopened follow-up, message/audio caching, provider contracts and uncertain callback delivery.
- `tests/browser_support.cjs`: intake, saved offer, recruiter call attached to the case, separate judge invitation without helper access, translated text, audio download, explicit callback, provider transcript, saved follow-up, NCS notes, check-in dates, worker reports, download and desk lock. Providers and audio bytes are fixtures; no real phone was dialled.
- Eight helper states checked at 320, 390, 768, 1024 and 1440px: **40 layout checks**, no horizontal overflow or uncaught browser errors.
- Existing `tests/browser_bolna.cjs` passed: six states at five widths, including microphone denial, wrong code, pending transcript, refusal, saved review and retry. **30 further layout checks**.
- Desktop and mobile screenshots inspected under `/private/tmp/pakka-ui/support-*.png`. The skip link remains keyboard-accessible and no longer appears in scrolled full-page captures while unfocused.
- Text contrast: grey on page 6.95:1; red on page 5.39:1; white on ink 18.42:1. Native controls retain visible focus, labels and at least 44px main targets.
- JavaScript syntax and `git diff --check` passed. Pitch and setup Markdown have balanced code fences and no trailing whitespace.

## Delivery gate

| Gate | Result |
| --- | --- |
| Copy and claims | PASS: plain actions, no government partnership or verified-job badge, no invented usage figures. Prototype data is explicitly requested. |
| Direction and composition | PASS: intake has three steps; the record has four tasks with one visible; worker questions appear one at a time. No stat cards or decorative charts. |
| Purpose of treatment | PASS: hard-shadow offer slip distinguishes the promise; quoted speech carries evidence; red is reserved for an actual saved concern. |
| Navigation and controls | PASS: real API actions, real save/reload behavior, working downloads, judge invitation, back links, native disclosures and clear current task. |
| Loading and failures | PASS: missing configuration, locked desk, provider failure, incomplete review, uncertain callback, stale edit and pending phone status remain explicit. No simulated provider response is shipped as a fallback. |
| Keyboard and focus | PASS: native labelled forms, skip link, keyboard-visible focus and focus transfer between steps. |
| Mobile and resilience | PASS: eight helper states across five widths, including 320px; long worker answers wrap. |
| Data provenance | PASS: employer roleplay, model review, independent helper check and worker report stay distinct. Reported concerns reopen follow-up. |
| Privacy and intent | PASS for prototype scope: separate helper code on a public host, role-limited judge invitation, explicit contact permission and callback confirmation. No provider keys in downloads or browser code. |
| Assets, motion and performance | PASS: existing local font and CSS only; no new raster assets, autoplay, animations or third-party UI scripts. Audio is generated on request and cached. No invented performance metrics. |
| Craftsmanship | PASS for checked local flows: consistent paper/ink theme, functional controls, sparse empty state, saved next action and durable records. |
| Themes / decorative media | N/A: one existing theme; no new imagery or media decoration. |
| Live service delivery | OPEN: API credentials are absent locally. Live transcription, language quality, call latency, ordinary-phone delivery and Zoom routing remain unrehearsed. |

## Pitch changes

The ten-minute script keeps two presenters and the fictional “Ticket kar loon?” opening. One recruiter conversation leads to a spoken message, a named human action and an explicitly acted post-joining report. The six additions are demonstrated through this story. Browser audio and a phone callback are alternate delivery beats, not two extra live calls competing for time.

The script includes a refusal, honest offer, misinterpretation, delayed review and provider-failure branch. Replays and scripted examples are labelled before use. NCS links are a referral route, not an API integration. No government helpline should be called simply to stage the pitch.

## Limits retained

The helper requests callbacks; there is no inbound IVR, missed-call intake, background dialler or SMS service. Check-in dates are reminders in the helper's list. Worker reports are entered by a person, not automatically extracted from callback speech. Audio is downloadable; the desk itself needs connectivity. Public hosting still needs deployment, persistent storage and live provider configuration. Shared helper access is a prototype, not production staff authorization.
