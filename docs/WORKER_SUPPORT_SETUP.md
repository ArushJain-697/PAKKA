# Worker support: setup and rehearsal

The new entry point is **`/help`**. All six additions are implemented: assisted intake, spoken updates, assigned follow-up, post-joining reports, ordinary-phone callbacks, and an official NCS checking route.

Local tests use simulated providers. No live telephone delivery, speech quality or government connection is established by those tests. Use invented worker details for the hackathon.

## 1. Start the existing voice setup

Follow [the complete Bolna and Sarvam guide](BOLNA_SARVAM_SETUP.md) first. The recruiter agent still uses `BOLNA_AGENT_ID`. It asks questions in a consenting roleplay; it does not call a real employer listed in an offer.

The helper can save offers, assign follow-up, record independent checks and record worker reports without provider keys. Calling and speech require provider configuration.

## 2. Keep the helper desk separate

Add a different private code to the project's `.env`:

```dotenv
PAKKA_DESK_CODE=CHOOSE_A_HELPER_ONLY_CODE
```

Use your own value. `PAKKA_CALL_CODE` is for recruiter participants; `PAKKA_DESK_CODE` opens worker records. Never give judges the helper code just to let them answer a call. On a public host the helper desk refuses access until its code is set. Locally, a configured code is also required.

Restart the Python server after editing `.env`. The helper code stays in that browser tab's session storage. **Lock desk** removes it from the tab. Shared codes are prototype access control, not staff accounts. Keep real personal records out of the hackathon demo.

## 3. Spoken updates in the worker's language

At intake choose Hindi, English, Bengali, Gujarati, Kannada, Malayalam, Marathi, Odia, Punjabi, Tamil or Telugu. The helper interface remains English.

After a call review is saved, open **Tell worker → Prepare the worker's message**. The source is the saved review, including an actual recruiter quote when a finding exists, the next step and the remaining uncertainty. Sarvam translates this message. A helper should compare it with **Original message**, with a speaker of the selected language where needed.

Choose **Make spoken message**, then play or download the audio. Pakka uses the existing `SARVAM_API_KEY`, Mayura translation and the Bulbul v3 text-to-speech API. Generated text and MP3 audio are cached in SQLite. An audio failure preserves the text for retry. A new call has its own message; it does not reuse the earlier call's result.

No second Sarvam agent is needed for these messages. Downloading audio supports listening later, but the helper desk is not an offline app. Rehearse every language you intend to demonstrate; configured coverage is not measured dialect accuracy.

Sources: [Sarvam translation API](https://docs.sarvam.ai/api-reference/text/translate-text), [Sarvam speech API](https://docs.sarvam.ai/api-reference/text-to-speech/convert).

## 4. Create a separate Bolna agent for worker callbacks

Do not reuse the recruiter agent. Its opening asks about vacancies, which is wrong for a worker receiving an update.

1. Open [Bolna](https://platform.bolna.ai/) and create another agent named `Pakka worker update`.
2. Configure the Sarvam conversation model and speech providers as in the main setup guide. Use a model/voice available in your account for each language.
3. Replace its system prompt with the entire contents of `docs/bolna-worker-agent-prompt.txt`. Preserve `{{pakka_instructions}}` exactly. Pakka fills that variable for each callback.
4. For the English welcome message, use: “Hello, this is Pakka's AI assistant. Did you ask for a job-check update, and is now a private time to talk?”
5. For Hindi, use: “नमस्ते, मैं पक्का की एआई सहायक हूँ। क्या आपने नौकरी की जानकारी के लिए कॉल माँगी थी? क्या अभी निजी तौर पर बात करना ठीक रहेगा?”
6. Enable the languages you will demonstrate in the agent's language settings. Give each its own reviewed welcome message and supported speech configuration. The app sends that worker's selected language code when requesting a callback.
7. Configure a short maximum duration, about 150 seconds. Keep calling-hour restrictions enabled. Do not configure automatic retries for this demo.
8. Save/publish the agent's live version. Copy its agent ID into `.env` as `BOLNA_WORKER_AGENT_ID`.

The application passes the prepared message through `pakka_instructions`. The agent asks permission before sharing it and is instructed to end for a wrong recipient, refusal or voicemail. This behavior still needs a real rehearsal; the prompt alone is not evidence that it always works.

## 5. Enable an ordinary-phone callback

Your Bolna account needs outbound telephone access and credits. Use an account-owned outbound number, or its available default. Put these settings in `.env`:

```dotenv
BOLNA_WORKER_AGENT_ID=PASTE_THE_WORKER_UPDATE_AGENT_ID
# Optional; leave blank to use the account's default outbound number.
BOLNA_FROM_NUMBER=
```

If specifying the sender, use the number assigned to your Bolna account in international format, such as a `+91` number. Do not use an arbitrary personal number as the caller ID. The app accepts an Indian recipient mobile number with or without `+91`.

Pakka uses Bolna's outbound call API and saves its returned execution ID. **Check call status** retrieves that execution and, when finished, its transcript. “Completed” means the call ended, not that the worker understood the advice. Queued, busy, failed and unanswered calls remain distinguishable. A request with an uncertain network outcome is not automatically dialled again; check Bolna's call log first.

Source: [Bolna outbound call API](https://www.bolna.ai/docs/api-reference/calls/make).

## 6. Rehearse the full journey

1. Run `python3 -m pakka.call.setup`. It lists missing settings without printing key values.
2. Start `python3 ui/server.py`, then open `http://127.0.0.1:8765/help`.
3. Choose **Help someone check a job**. Enter an invented name, language and offer. Record the helper and permission. A phone number is optional.
4. From **Check offer**, run the recruiter roleplay. End it and finish the review. Use **Return to the worker record**.
5. For a judge on another device, expand **Let a judge take the call in their browser** and copy the invitation from your public host. Share the recruiter access code separately. The invitation exposes only the offer. When the judge finishes, choose **Refresh this worker record**. A localhost link does not work on their machine.
6. Open **Tell worker**, prepare the message and check its wording. Make/download the audio.
7. For a telephone rehearsal, use a presenter-owned number with explicit consent. Open **Call an ordinary phone**. Save the number and permission, check the message, then explicitly choose **Call this number now**. This is a real, billable call. Check its status and saved conversation afterward.
8. Open **Follow up**. Assign a person, action and date. Save and reload to prove persistence. A review cannot be completed without a recorded independent check and explicit confirmation that open questions were addressed.
9. Open **After joining → Plan check-ins**. Enter joining and first-payday dates with permission. The desk shows due tasks; there is no background SMS or automatic dialler.
10. Choose **Record the worker's answers**. Enter their actual words, one topic at a time. A concern or missing answer reopens follow-up. These are helper-recorded worker reports, not automatically verified facts or AI-extracted phone answers.

To show a time jump on stage, say it is an acted post-joining scenario. Do not claim the worker really joined during the pitch. A report's conversation date cannot be in the future.

## 7. NCS claims

Tick the NCS claim only when that is part of the invented offer. The record then points the helper to [the official NCS website](https://www.ncs.gov.in/) and 1514. NCS states that its services are free and warns about people claiming affiliation. Record what was actually checked and what remains unanswered.

Opening a link is not verification. Pakka has no NCS API connection, partnership or authority to certify employers. Do not call a public helpline merely to perform the hackathon demo.

## 8. What still needs real-world work

- Provider access, credits, supported language settings, outbound telephone access and a successful Zoom rehearsal.
- A public deployment with persistent SQLite storage before remote judges use invitations. The old hosted build has not been updated by this work.
- Individual staff accounts, permissions, data retention and operational safeguarding before real worker use.
- An operating partner and tested escalation process before claiming any government rollout. CSC and placement roles in the interface describe possible helpers, not partnerships.
- Inbound IVR, missed-call intake, automatic reminders and SMS delivery are not implemented. An ordinary phone can receive the callback; a helper still requests it in the web desk.
