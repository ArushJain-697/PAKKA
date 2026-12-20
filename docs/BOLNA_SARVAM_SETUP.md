# Pakka setup: Bolna, Sarvam and multilingual calls

For the two-presenter Zoom demo. Provider instructions checked on 20 December 2026. Dashboard labels and account access can change.

## What has already been changed in Pakka

The old server prompt explicitly limited speech to Hindi or English. That restriction has now been removed from the local project. The Bolna prompt template follows the active call language, and the call page no longer advertises a Hindi/English-only limit.

**For the setup below, adding languages is now a Bolna configuration task. You do not need another API key or another code change for each language.** Restart the local server to load the changed prompt. If you use a hosted copy, deploy the updated code there too; local edits do not update the hosted app.

Bolna handles switching among the languages you enable. Pakka currently starts in the agent's default language; there is no language picker in Pakka. The website and review explanations remain English. Supporting quotes retain the original transcript language.

These changes do not prove speech quality or review accuracy in every language. Rehearse a complete call and review in each language you intend to show.

## 1. Know what each service does

The new helper desk and worker callbacks are covered in **[Worker support setup](WORKER_SUPPORT_SETUP.md)**. The browser recruiter call below still uses the original agent. For an ordinary-phone worker update, create a separate worker agent and add `BOLNA_WORKER_AGENT_ID`. Public helper records also need a separate `PAKKA_DESK_CODE`.

| Service | Its job | What you need |
| --- | --- | --- |
| Sarvam | Supplies the conversation model and the model Pakka uses to review the finished call. Its speech models can also listen and speak through Bolna. | One Sarvam API key and usable account credits |
| Bolna | Runs the browser voice conversation, microphone/audio connection and language switching. Makes the completed transcript available to Pakka. | One Bolna API key, one configured agent and its agent ID |
| Pakka | Sends the job and applicant context, retrieves the transcript, validates the review's quotes and saves a brief. | The credentials in the project's `.env` file |

You do not need to create a separate voice agent on Sarvam's website. Use Sarvam's API account and create the voice agent in Bolna. This browser-call route does not require an OpenAI account or a purchased telephone number. The optional worker phone callback needs outbound telephone access in Bolna.

## 2. Create the Sarvam API key

1. Open [Sarvam key management](https://indus.sarvam.ai/key-management).
2. Sign up or sign in and complete the account's required verification.
3. Create an API key. If a name is requested, use `Pakka demo`.
4. Save the key privately. Do not paste it into chat or a shared document.
5. Check the account's credits or billing area. Use available trial credits if your account has them; otherwise add enough for rehearsal. Trial availability and minimum purchases depend on the account.

You will enter this key in two places: Bolna's custom model configuration and Pakka's local `.env`. If Bolna separately asks for a Sarvam key when connecting its speech provider, use this key there as well.

The model used by this project is `sarvam-105b-conversations`. Do not change it to a different model while following this guide.

Sources: [Sarvam quickstart](https://docs.sarvam.ai/api/getting-started/quickstart) and [chat model API](https://docs.sarvam.ai/api-reference/chat/chat-completions-v2).

## 3. Create the Bolna API key

1. Open the [Bolna dashboard](https://platform.bolna.ai/) and sign up or sign in.
2. In the sidebar, open **Developers**, then **API Keys**.
3. Choose **Create a new API Key**. Pick an expiry that covers rehearsal and the demo, then create it.
4. Copy the displayed key and save it privately. Bolna only displays the new key once.
5. Check that the account has usable credits. Bolna and Sarvam have separate balances; credit on one does not fund the other.

This is the value for `BOLNA_API_KEY`. It is not the agent ID.

Source: [Bolna API-key instructions](https://www.bolna.ai/docs/api-reference/introduction).

## 4. Add Sarvam as Bolna's conversation model

In Bolna, open **Settings > Integrations**, filter by **LLM**, find **Custom LLM**, and choose **Add model**. An agent's Intelligence tab may also offer **+ Add custom LLM**.

| Field | Enter |
| --- | --- |
| Provider | `Other (OpenAI-compatible)` |
| Model name | `sarvam-105b-conversations` |
| Endpoint URL / Base URL | `https://api.sarvam.ai/v2` |
| API key | Your Sarvam API key |
| Family, if presented as a free-text field | `sarvam` |

The family entry labels this custom model. If your dashboard instead requires a fixed family choice and Sarvam is absent, check the available options before choosing an unrelated family.

Save the model. The provider option describes the request format; it does not mean OpenAI runs the call. Bolna sends requests to the Sarvam URL you entered.

Do not add `/chat/completions` to the base URL, and do not substitute `/v1` for `/v2`. Bolna appends `/chat/completions` itself. Keep extra request parameters empty for the initial setup.

If saving reports an invalid key or model, check the copied key, exact model spelling and base URL. A successful save still needs a real call test.

Sources: [Bolna custom model setup](https://www.bolna.ai/docs/custom-llm-inference) and [Sarvam chat API](https://docs.sarvam.ai/api-reference/chat/chat-completions-v2).

## 5. Create one Bolna agent

In **Agent Studio > Your Agents**, choose **New Agent**. If the dashboard offers a manual or blank agent, use it. If it opens **Auto Build**, fill its required fields as follows, then replace its generated prompt in the next section.

### Auto Build identity and goal

| Field | Suggested entry |
| --- | --- |
| Agent name | `Pakka recruiter check` |
| Industry | Employment / Recruitment if offered; otherwise Other |
| Agent designation | Job-offer checking assistant |
| Company name | Pakka |
| Company description | A prototype helping workers clarify a recruiter's job conditions before paying or travelling. |
| Languages | Hindi and English to start; set Hindi as the primary/default language |
| Gender / voice preference | Your preference; audition the resulting voice |
| Tone | Warm and professional |
| Call goal | Ask a consenting participant playing a recruiter about an invented job's availability, take-home pay, deductions and joining conditions. Ask short follow-ups when a condition is unclear. |

### Auto Build conversation and closing

For the welcome message, use the Hindi message in section 6. For guardrails, paste:

```text
Identify yourself as an AI assistant. This is an agreed roleplay with invented applicants. Ask the recruiter about the job, not a candidate about their qualifications. Ask one short question at a time. Do not accuse anyone of fraud or declare a job safe. If the participant declines, thank them and stop. Do not contact another person, take payment, book an appointment or promise a follow-up message.
```

For conversation flow, paste:

```text
1. Ask whether the job is available.
2. Clarify monthly take-home pay and deductions, including accommodation.
3. Ask what the applicant must pay or hand over before starting.
4. Follow up on unclear conditions, including who pays whom and when.
5. Briefly recap the answers and finish politely. Stop early if the participant declines.
```

For the closing line, use:

```text
Thank you. We have finished this roleplay. You can end the call now.
```

Wait for agent creation to finish. Auto Build's output is only a starting point. Review it and apply the exact prompt and provider settings below before testing Pakka.

Source: [Bolna Agent Studio](https://www.bolna.ai/docs/agent-setup/studio).

## 6. Set the exact prompt and welcome messages

Open the created agent's **Agent** tab or prompt editor. Replace the generated main/system prompt with this entire block:

```text
{{pakka_instructions}}

The welcome message already introduced you and asked whether the vacancy is available. Listen for the reply;
do not repeat the introduction. Keep each turn short and use the active call language. The participant is
playing a recruiter in an agreed demonstration. Never contact anyone outside this call or claim a real applicant
has applied. If the participant declines, thank them and stop asking. Do not announce a fraud score or a verdict.
The call will be reviewed separately after it ends; do not narrate internal analysis, review instructions or JSON.
```

The matching project file is `/Users/arushjain/Documents/pakka-app/docs/bolna-agent-prompt.txt`.

Keep `{{pakka_instructions}}` exactly as written, including both pairs of braces. Pakka fills it with the applicant, job and conversation rules when a call starts. Do not paste a fixed list of recruiter answers into the agent.

Set the Hindi welcome message to:

```text
नमस्ते, मैं पक्का का एआई असिस्टेंट हूँ। {{applicant_name}} के लिए पूछ रहा हूँ। क्या यह नौकरी अभी उपलब्ध है?
```

Set the English welcome message to:

```text
Hello, I'm Pakka's AI assistant, asking for {{applicant_name}}. Is this job still available?
```

Use Bolna's per-language welcome-message controls or its Translations option. Preserve `{{applicant_name}}` in every translation. Check the Hindi wording against your chosen voice and adjust grammatical gender if needed.

For separate language prompt tabs, put the complete prompt block above in each enabled language's main prompt. If using Bolna's shared Single Prompt view, keep it there and verify it applies to every enabled language. Do not let automatic translation rename either placeholder or replace the prompt with generic recruitment-interview instructions.

Test from Pakka's `/call` page. A standalone dashboard test may not receive `pakka_instructions` or `applicant_name`, so it cannot verify the complete integration.

## 7. Configure the model, speech and call controls

On the agent's **Intelligence** tab, select **custom** as the conversation-model provider, then select the Sarvam model registered in section 4. Confirm it is actually selected after saving.

Set temperature to `0.2` if that control is available. Leave extra model parameters at their defaults for the first rehearsal.

In **Languages**, select Hindi and configure its speech settings, then repeat for English:

| Setting | What to choose |
| --- | --- |
| Transcription / speech recognition | Sarvam; choose an offered Saaras model supporting that language |
| Voice / speech synthesis | Sarvam; choose a Bulbul model and a voice supporting that language |
| Voice preview | Listen to a full job-related sentence and a spoken amount |
| Language switching | `requested or auto detected` |

Each language has separate settings. Choosing Sarvam for Hindi does not automatically choose it for English. If a Sarvam integration requires credentials, connect your Sarvam key there too.

Enable interruptions and transcript capture. Set the maximum call duration to **150 seconds**, or **2.5 minutes** if the control uses minutes. Use browser/Web Call mode for this demo. No outbound phone setup is needed.

Do not add payment, calendar, call-transfer or messaging tools. Pakka's demo needs the conversation and transcript. If Auto Build added unrelated tools, remove those from this dedicated demo agent. Check any recording/retention controls before rehearsing with personal information; use invented details for the demo.

Save the agent. Copy its agent ID from its settings or URL. This value goes in `BOLNA_AGENT_ID`.

Sources: [Bolna language configuration](https://www.bolna.ai/docs/customizations/multilingual-languages-support), [agent IDs](https://www.bolna.ai/docs/quickstarts/api) and [browser calls](https://www.bolna.ai/docs/developer-resources/sdks/web-call).

## 8. Put the keys in the local project

Open Terminal on this Mac and run:

```bash
cd /Users/arushjain/Documents/pakka-app
cp -n .env.example .env
open -e .env
```

`cp -n` leaves an existing `.env` alone. The last command opens the file in TextEdit. Edit the existing settings instead of adding duplicate lines. Keep it as plain text named exactly `.env`, not `.env.txt` or an RTF document.

Fill these settings with your own values:

```dotenv
PAKKA_VOICE_PROVIDER=bolna
BOLNA_API_KEY=PASTE_YOUR_BOLNA_API_KEY_HERE
BOLNA_AGENT_ID=PASTE_YOUR_BOLNA_AGENT_ID_HERE
SARVAM_API_KEY=PASTE_YOUR_SARVAM_API_KEY_HERE
PAKKA_REVIEW_MODEL=sarvam-105b-conversations
PAKKA_CALL_CODE=CHOOSE_A_PRIVATE_DEMO_CODE
PAKKA_DESK_CODE=CHOOSE_A_DIFFERENT_HELPER_CODE
```

Replace every uppercase placeholder on the right of `=`. Paste the raw API keys without a `Bearer ` prefix. Keep one setting per line, save the file and close it.

The Sarvam key in Bolna powers the conversation. The Sarvam key in this file lets Pakka review the transcript after the call. Both are needed. The demo code is different from either API key; judges may receive the demo code, never the API keys.

The same local Sarvam key also powers translated worker updates and speech in `/help`. Keep the helper code private; a recruiter invitation does not require access to worker records.

The project's `.env` is ignored by Git. Do not put keys in the browser JavaScript, this guide, a screenshot, the pitch or chat. In Finder, Command + Shift + Period toggles hidden files if you need to locate `.env` manually.

## 9. Start Pakka and check configuration

In Terminal, from the project folder:

```bash
python3 -m pakka.call.setup
```

The desired output includes:

```text
Voice provider: bolna
Public access code: set
Local settings: present
```

This command only checks that local values exist. It does not contact the providers, test the keys, verify credits or confirm the agent settings.

If an old Pakka server is running in another Terminal window, stop that server with Control + C. Then start the updated server:

```bash
python3 ui/server.py
```

Open [Pakka's local call page](http://127.0.0.1:8765/call). Restart the server whenever you change `.env` or the Python prompt. Refresh the page after changing its text. The existing setup reads host environment variables before `.env`; old exported values in the shell can take precedence, so use a fresh Terminal if the wrong provider keeps appearing.

## 10. Complete one Hindi/English rehearsal first

1. Wear headphones. Open `/call`, select Suman or Suraj and keep the invented ad.
2. Enter your demo code when requested and agree to the roleplay.
3. Start the call and allow microphone access. The agent should identify itself as AI and ask about the job for the selected applicant.
4. Answer as the recruiter. Invent a condition such as a refundable seat deposit. Let Pakka ask its own follow-up.
5. End the call and wait for the final transcript and review. If the transcript is still arriving, use **Finish the review** when offered.
6. Check that the transcript contains what you actually said and that the review cites the right words. Download the call brief, then reload the saved link.
7. Repeat with an honest offer and with an early refusal. An honest answer should not become a false fee allegation; a refusal should leave the check incomplete.

The local automated tests simulate provider replies. They do not replace this rehearsal with your real accounts.

## 11. Add more Indian languages in Bolna

Start with Hindi, English and one regional language that someone on the team can check. Add more after those calls work.

Bolna's documented Sarvam combinations cover these languages. Codes below are Bolna's codes, not environment variables you need to add to Pakka.

| Language | Bolna code | Speech setup note |
| --- | --- | --- |
| Hindi | `hi` | Sarvam recognition and a compatible Bulbul voice |
| English | `en` | Configure its recognition and voice separately |
| Bengali | `bn` | Sarvam recognition and a compatible Bulbul voice |
| Tamil | `ta` | Sarvam recognition and a compatible Bulbul voice |
| Telugu | `te` | Sarvam recognition and a compatible Bulbul voice |
| Marathi | `mr` | Sarvam recognition and a compatible Bulbul voice |
| Gujarati | `gu` | Sarvam recognition and a compatible Bulbul voice |
| Kannada | `kn` | Sarvam recognition and a compatible Bulbul voice |
| Malayalam | `ml` | Use Bulbul v3 for the voice; v4 Flash is not listed for this language |
| Punjabi | `pa` | Sarvam recognition and a compatible Bulbul voice |
| Odia | `od` | Use Bulbul v3 for the voice; v4 Flash is not listed for this language |

For each added language:

1. Open the agent's **Agent** tab and add the language. Keep Hindi as the default for the first demo, or deliberately select another default.
2. Check that the language's prompt contains the complete section 6 prompt, including `{{pakka_instructions}}`.
3. Add a welcome-message translation in that language. Keep the AI disclosure, applicant placeholder and vacancy question. Have a fluent speaker check the wording and use the native script.
4. Open **Languages**, select the new language and configure Sarvam recognition plus a compatible Bulbul voice. Preview it. Check the name and language-transition greeting if the dashboard exposes those fields.
5. Keep language switching set to **requested or auto detected**. Do not choose **never / language locked** for the switching demonstration.
6. Save the agent and start a new call from Pakka.
7. Ask to continue in the new language, then give several full replies in it. A single borrowed English word is not a useful switching test.
8. Let the conversation reach a real condition and follow-up. End it and inspect the original-language transcript, quotes and English review.

You use the same agent ID and API keys. No additional `.env` language setting is required. Enabling a language in Bolna does not translate Pakka's interface or guarantee that Sarvam will interpret every dialect or mixed-language sentence correctly.

Do not advertise all 22 scheduled Indian languages for this setup. In the checked Bolna documentation, Assamese lacks a confirmed Sarvam voice and Urdu is not supported by its Sarvam transcription integration. Speech recognition, voice output and conversation quality all need to work together.

Sources: [Bolna multilingual setup and provider coverage](https://www.bolna.ai/docs/customizations/multilingual-languages-support) and [Sarvam speech output](https://docs.sarvam.ai/api/api-guides-tutorials/text-to-speech/overview).

## 12. Rehearse the multilingual judge challenge

Use only languages successfully rehearsed with someone who understands them. Tell the judge which languages are ready rather than offering any language unconditionally.

The presenter says:

> Pick one of these languages. Play the recruiter and invent a joining condition. Let Pakka ask you about it.

The useful moment is a relevant follow-up in that language, followed by the judge's own words in the saved brief. A translated greeting alone does not demonstrate that the job conversation worked.

For each demo language, check a required deposit, an honest no-fee offer, a salary advance paid **to** the worker and an early refusal. These are separate rehearsal cases, not answers for a judge to memorise. Confirm amounts and who pays whom with a fluent speaker.

If a language fails this check, remove it from tomorrow's advertised choices. Keep a saved real rehearsal record or recording as a clearly labelled replay.

## 13. Make the Zoom audio and judge access work

Rehearse on the actual devices. The person playing the recruiter uses headphones, allows browser microphone access, shares the browser screen with computer audio and keeps their Zoom microphone on for their own speech. The computer-audio share carries Pakka's voice. Everyone else stays muted during the exchange. Confirm that Zoom and the browser can use the microphone together on that device.

The `127.0.0.1` address works only on your own computer. For a judge to open Pakka on their device, deploy the updated app to an HTTPS host and add the same environment settings in that host's private configuration. Set `PAKKA_CALL_CODE` there. Use persistent storage if saved call records must survive a restart or redeploy.

Share the hosted `/call` link and demo code. A saved record can be read by anyone who has its link, so use invented personal details. Do not assume an older hosted build includes these local changes.

Arrange judge screen sharing before the timed pitch. If that is impractical, Presenter B hosts the browser call and plays the recruiter using a condition suggested by a judge.

## 14. Troubleshooting

| What happens | What to check |
| --- | --- |
| Local setup lists missing values | Save `.env` in the project root, with the exact names in section 8. Restart the server. |
| It still says the provider is OpenAI | Set `PAKKA_VOICE_PROVIDER=bolna`. Check for an old exported value in the shell or host configuration. |
| Bolna model registration rejects the endpoint | Use `https://api.sarvam.ai/v2`, the exact model ID and the Sarvam key. Do not enter the Bolna key here. |
| The call starts but Pakka is silent | Confirm the custom Sarvam model is selected on the agent, both accounts have credits and every active language has recognition and voice settings. Check the provider's call logs without exposing keys. |
| The agent speaks the literal placeholder | Start from Pakka, verify both braces in each variable and check that every language uses the required prompt. |
| It introduces itself twice | Replace the generated prompt with the complete section 6 block; remove any conflicting generated introduction. |
| It stays in Hindi | Confirm the other language was added and saved, its prompt/audio settings exist and switching is enabled. Restart the local server if it still has the old Hindi/English-only prompt. |
| Recognition works but there is no voice in the new language | Choose a voice that supports that language. Malayalam and Odia need Bulbul v3 in the documented Bolna setup. |
| A provider refuses access | Check the relevant key, its expiry and account permissions. Do not paste the key into chat to debug it. |
| Browser calling is unavailable | Check Bolna's Web Call access and account status. If it needs account activation, resolve that in Bolna; phone-number configuration is a different feature. |
| Microphone access was denied | Allow it in the browser's site permissions and retry with headphones. |
| The transcript or review is pending | Wait for Bolna's completed record, then use Finish the review. Do not launch another call just to retrieve this transcript. |
| The review fails | Keep the saved record. Check Sarvam access and credits, then retry. The prototype caps model attempts per record, so fix the cause before repeated retries. |
| The transcript or interpretation is wrong | Check the voice/language settings and actual words with a fluent speaker. Do not present the wrong finding as evidence. |
| Port 8765 is already in use | Stop the previous Pakka server you started, then run the command again. Do not kill an unknown process. |
| A judge cannot open the localhost link | Use the deployed HTTPS URL; localhost points to each person's own machine. |

## Ready for the demo

- [ ] The local setup check reports Bolna and present settings.
- [ ] The correct agent has the Sarvam conversation model and the required prompt variables.
- [ ] A real call completes, with a final transcript, review and downloadable brief.
- [ ] A saved call reopens after refreshing the page.
- [ ] Each advertised language has passed the complete conversation and review rehearsal.
- [ ] An honest offer and a refusal do not produce unsupported fraud claims.
- [ ] Zoom participants can hear both the recruiter and Pakka.
- [ ] A judge's hosted link works, or Presenter B is ready to play the recruiter.
- [ ] The fallback is a labelled real rehearsal replay or a clearly identified scripted example.
