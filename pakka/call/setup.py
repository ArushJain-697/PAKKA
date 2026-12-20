"""Local voice setup check. Does not make calls or print credential values."""
import pathlib
import os

from pakka.call.live import availability, load_env
from pakka.call.outreach import readiness


def main():
    root = pathlib.Path(__file__).resolve().parents[2]
    load_env(root / ".env")
    status = availability()
    print("Voice provider:", status["provider"])
    for setting in status["missing"]:
        print("Missing:", setting)
    print("Public access code:", "set" if status["requires_code"] else "not set (required before sharing)")
    print("Local settings:", "present" if status["ready"] else "incomplete")
    print("Agent setup: docs/VOICE_SETUP.md")
    worker = readiness()
    print("Helper desk code:", "set" if os.environ.get("PAKKA_DESK_CODE", "").strip() else "not set (required on a public host)")
    print("Worker speech settings:", "present" if worker["speech_ready"] else "missing SARVAM_API_KEY")
    print("Phone callback settings:", "present" if worker["phone_ready"] else "missing " + ", ".join(worker["phone_missing"]))
    print("Worker setup: docs/WORKER_SUPPORT_SETUP.md")
    print("Account access, credits and a real conversation still need a live rehearsal.")
    return 0 if status["ready"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
