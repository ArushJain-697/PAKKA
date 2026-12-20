# Run Pakka with Bolna and Sarvam

Pakka checks a recruiter’s promises before a worker pays or travels. In this demo, a consenting participant plays
the recruiter. They speak freely; Pakka asks follow-up questions, saves the conversation, and produces a call brief.
No real recruiter is dialled. OpenAI is not needed for this path.

For account creation, API keys, every dashboard step and multilingual calling, follow
[the complete setup guide](BOLNA_SARVAM_SETUP.md).

## 1. Create one Bolna agent

Use a dedicated demo agent in the [Bolna dashboard](https://platform.bolna.ai/). Enable browser calls for the account.
The dashboard should have access to Sarvam speech and a custom conversation model. Labels may vary by account.

| Setting | Value |
| --- | --- |
| Agent name | Pakka recruiter check |
| System prompt | The entire contents of `docs/bolna-agent-prompt.txt` |
| Welcome message | `Namaste, main Pakka ka AI assistant hoon. {{applicant_name}} ke liye pooch raha hoon. Kya yeh job abhi available hai?` |
| Speech recognition | Sarvam / Saaras for each configured language; start with Hindi and English |
| Voice | Sarvam / Bulbul; choose and audition a voice for each configured language |
| Conversation model | Custom model / Other |
| Model name | `sarvam-105b-conversations` |
| Custom model base URL | `https://api.sarvam.ai/v2` |
| Custom model API key | Your Sarvam API key, entered privately in Bolna |
| Temperature | 0.2, if available |
| Maximum call duration | 150 seconds, configured at the provider as well as in Pakka |

Bolna appends `/chat/completions` to the custom model base URL. Do not enter that suffix twice.
Do not leave the conversation model on an OpenAI default if using the Sarvam-only setup.
Enable interruption and call transcripts. Set an account spending limit appropriate for the demo.
Do not configure outbound phone numbers, payment tools, external actions or recordings for this rehearsal.
Bolna may retain transcripts and other call data under its account settings; check those settings before using real information.

The server supplies these prompt variables per call:

- `pakka_instructions`: the full roleplay instructions, selected applicant and the job ad.
- `applicant_name`: Suraj or Suman.
- `pakka_call_id`: the local record ID, for finding a call in provider history.

Keep the literal `{{pakka_instructions}}` placeholder in the agent prompt. A test made only inside the Bolna dashboard
will not have Pakka’s variables; start the test from Pakka’s `/call` page.
The second applicant does **not** receive the first applicant’s answers. Only the later review compares the two.

## 2. Add credentials locally

Copy `.env.example` to `.env` if `.env` does not already exist. Fill these settings:

```dotenv
PAKKA_VOICE_PROVIDER=bolna
BOLNA_API_KEY=your_private_bolna_key
BOLNA_AGENT_ID=your_agent_id
SARVAM_API_KEY=your_private_sarvam_key
PAKKA_REVIEW_MODEL=sarvam-105b-conversations
PAKKA_CALL_CODE=a_code_you_choose_for_judges
```

The Bolna API key creates short-lived browser sessions and reads their completed transcripts. The Sarvam key in
Pakka reviews the call afterward; the copy entered in Bolna powers the conversation. The private keys never go to
the browser. `.env` is ignored by Git. Never paste keys into chat, commit them, or share them with judges.

```bash
python3 -m pakka.call.setup
python3 ui/server.py
```

Open http://127.0.0.1:8765/call. Restart the server after changing `.env`.
The setup check only checks local settings. It does not verify account access, credits, agent settings or speech quality.

## 3. Rehearse one real conversation

Use headphones. Speak as a recruiter in Hindi, English, or both. Start with the advertised terms, then invent a
condition such as a refundable seat deposit. Do not read from a prepared answer list.

For more languages, configure each language's prompt, welcome message, transcriber and voice in Bolna.
The local prompt now follows the active call language instead of restricting speech to Hindi or English.
Bolna handles language switching; calls still start in the agent's default language. No extra language setting
is needed in `.env`. The website and review explanation remain English, with original-language quotes.
Test the full conversation and review in each language you plan to demonstrate.

Check that Pakka asks a useful follow-up, understands who pays whom, and does not keep interrogating after a refusal.
End the call. The final transcript can take time to arrive; “Finish the review” fetches it again without another call.
Check the quoted words, download the brief, and reload the saved link. Then try the other applicant.

Try an honest offer and a salary advance **paid to** the worker as well. Neither should become a fee finding.
A refused call must stay incomplete. Two differing offers need a person’s review; they do not prove discrimination.

The local browser checks simulate provider responses. **No real Bolna/Sarvam call has been verified as part of this build.**
Do not present the integration as rehearsed until the steps above pass on the actual accounts.

## 4. Let judges try it

Deploy the reviewed code to an HTTPS host, add the same environment settings there, and use a persistent disk for
`data/demo.sqlite3` if records must survive a redeploy. A free host’s default filesystem may be temporary.
Set `PAKKA_CALL_CODE`; the server refuses public call starts without it. Share `/call` and the code, or use the page’s
invitation button. Each judge gets a separate call record. Anyone with a record link can read it.

For Zoom, use one laptop with headphones and share computer audio, or let the judge open the page themselves.
Browser calls work without a phone number. Test the same network and devices before presenting.
The code limits starts to four per minute and twenty per hour across this prototype; these are not provider spending caps.
The page allows Bolna secure WebSocket connections under `*.bolna.ai`. If your account returns a different host,
verify it with Bolna and update the server’s Content Security Policy to allow that exact trusted host.

## What runs where

1. Python checks consent, the access code, job text and rate limits; creates a SQLite call record; and requests a
   single-use Bolna session. It sends only the short-lived session credentials to the browser.
2. Bolna’s pinned browser SDK handles the microphone, live audio, interruptions and a preview transcript.
3. After the call, Python fetches that exact execution from Bolna. It checks both the call ID and agent ID. The
   browser cannot submit a transcript or a review for this provider.
4. Python sends the final transcript to Sarvam for a structured review, rejects quotes absent from the recruiter’s
   words, and saves the validated result. Model interpretation can still be wrong; quote matching is a validation
   step, not the method that detects the concern.
5. Pakka builds the brief, keeps unanswered questions open and offers another independent applicant call.

Provider failures preserve the record and leave the outcome incomplete. Review retries reuse the saved transcript,
with at most three model attempts. A completed review is reused, not billed again on every page load.
This prototype does not verify employer identity, certify a job, block an external job board, or send messages to workers.

Official contracts used: [Bolna browser sessions](https://www.bolna.ai/docs/developer-resources/sdks/web-call),
[SDK events](https://www.bolna.ai/docs/developer-resources/sdks/web-call-api),
[execution transcripts](https://www.bolna.ai/docs/post-call/execution-payload),
[custom models](https://www.bolna.ai/integrations/custom-llm), and
[Sarvam chat v2](https://docs.sarvam.ai/api-reference/chat/chat-completions-v2).
