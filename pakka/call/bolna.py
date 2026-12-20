"""Bolna browser sessions and Sarvam reviews. Provider credentials stay here."""
import json
import os
import urllib.error
import urllib.request

from pakka.call.live import REVIEW_TOOL, VoiceUnavailable, identifier, review_request, session_config


TERMINAL = {"completed", "no-answer", "busy", "failed", "canceled", "stopped", "error", "balance-low"}


def request_json(url, key, body=None, provider="Bolna", *, subscription=False, max_bytes=524288):
    request = urllib.request.Request(url, data=json.dumps(body).encode() if body is not None else None,
                                     headers={("api-subscription-key" if subscription else "Authorization"):
                                              key if subscription else "Bearer " + key,
                                              "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=25) as response:
            raw = response.read(max_bytes + 1)
        if len(raw) > max_bytes:
            raise ValueError("oversized response")
        result = json.loads(raw)
        if not isinstance(result, dict):
            raise ValueError("expected object")
        return result
    except urllib.error.HTTPError as error:
        if error.code in (401, 403):
            message = f"{provider} refused access. The host needs to check the API key and account permissions."
        elif error.code == 429:
            message = f"{provider} is at its usage limit. Check the account balance and try again later."
        else:
            message = f"{provider} could not complete this request. Check the agent or model settings and try again."
        raise VoiceUnavailable(message) from None
    except (urllib.error.URLError, TimeoutError, OSError):
        raise VoiceUnavailable(f"{provider} could not be reached. The saved call can be reviewed later.") from None
    except (ValueError, UnicodeError):
        raise VoiceUnavailable(f"{provider} returned an unreadable response. No conclusion was saved.") from None


def mint(applicant, job, call_id):
    agent = os.environ["BOLNA_AGENT_ID"].strip()
    result = request_json("https://api.bolna.ai/web-call/session", os.environ["BOLNA_API_KEY"], {
        "agent_id": agent,
        "user_data": {"pakka_instructions": session_config(applicant, job)["instructions"],
                      "applicant_name": applicant.title(), "pakka_call_id": call_id},
    })
    required = ("run_id", "agent_id", "sip_username", "sip_password", "sip_domain", "wss_url")
    if any(not isinstance(result.get(key), str) or not result[key] for key in required):
        raise VoiceUnavailable("Bolna did not return a usable browser session. Check that web calling is enabled.")
    if result["agent_id"] != agent or not result["wss_url"].startswith("wss://"):
        raise VoiceUnavailable("Bolna returned a session for an unexpected agent or connection.")
    try:
        identifier(result["run_id"])
    except ValueError:
        raise VoiceUnavailable("Bolna returned an invalid call ID.") from None
    return result


def execution(call):
    result = request_json("https://api.bolna.ai/executions/" + identifier(call["execution_id"]),
                          os.environ.get("BOLNA_API_KEY", ""))
    if result.get("id") != call["execution_id"] or result.get("agent_id") != call["agent_id"]:
        raise VoiceUnavailable("The returned transcript does not belong to this call. No review was saved.")
    return result


def transcript(execution):
    raw = execution.get("transcript") or ""
    if not isinstance(raw, str) or len(raw) > 100000:
        raise VoiceUnavailable("Bolna returned an unsupported transcript. No review was saved.")
    turns = []
    for line in raw.splitlines():
        speaker, separator, words = line.partition(":")
        if separator and speaker.strip() in ("user", "assistant"):
            if not words.strip():
                continue
            turns.append({"id": f"bolna-{len(turns)}", "order": len(turns),
                          "role": "recruiter" if speaker.strip() == "user" else "pakka", "text": words.strip()})
        elif line.strip():
            if not turns:
                raise VoiceUnavailable("The transcript has no speaker labels. No review was saved.")
            turns[-1]["text"] += "\n" + line.strip()
    if len(turns) > 120 or any(len(turn["text"]) > 6000 for turn in turns):
        raise VoiceUnavailable("This transcript exceeds the short demo's review limit.")
    return turns


def review(call, previous=None):
    if not any(turn["role"] == "recruiter" for turn in call["transcript"]):
        return {"answers": [], "findings": []}
    instructions = review_request(call, previous)["response"]["input"][0]["content"][0]["text"]
    instructions = instructions.replace("Use save_call_review.", "Return the review as JSON matching the supplied schema.")
    instructions, transcript_data = instructions.rsplit("\n", 1)
    result = request_json("https://api.sarvam.ai/v2/chat/completions", os.environ.get("SARVAM_API_KEY", ""), {
        "model": os.environ.get("PAKKA_REVIEW_MODEL", "sarvam-105b-conversations"),
        "messages": [{"role": "system", "content": instructions}, {"role": "user", "content": transcript_data}],
        "temperature": 0, "max_tokens": 2200, "stream": False,
        "response_format": {"type": "json_schema", "json_schema": {
            "name": "pakka_call_review", "schema": REVIEW_TOOL["parameters"], "strict": True}},
    }, provider="Sarvam")
    try:
        choice = result["choices"][0]
        if choice.get("finish_reason") != "stop":
            raise ValueError("unfinished review")
        proposed = json.loads(choice["message"]["content"])
        if not isinstance(proposed, dict):
            raise ValueError("invalid review")
        return proposed
    except (KeyError, IndexError, TypeError, ValueError):
        raise VoiceUnavailable("Sarvam did not finish a usable review. The transcript is saved; try reviewing it again.") from None
