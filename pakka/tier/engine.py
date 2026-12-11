"""Tier engine. A pure function: no AI output is an input that can raise a tier."""
from dataclasses import dataclass

BAND, RUKA, KACHCHA, JAANCHA, PAKKA = "BAND", "RUKA", "KACHCHA", "JAANCHA", "PAKKA"
RANK = {BAND: 0, RUKA: 1, KACHCHA: 2, JAANCHA: 3, PAKKA: 4}
LABEL = {PAKKA: "Locked", JAANCHA: "Checked", KACHCHA: "Unchecked", RUKA: "On hold", BAND: "Blocked"}


@dataclass(frozen=True)
class Facts:
    gate_fee: bool = False
    call_done: bool = False
    recording_consent: bool = True
    compare: object = None
    block_live: bool = False
    block_revoked: bool = False
    share_consent: bool = False
    second_voter_flag: bool = False
    open_reports: int = 0
    reviewed_report_upheld: bool = False
    checkin_mismatch: bool = False
    safety_alert: bool = False


def tier(f):
    c = f.compare
    if f.gate_fee or (c and c.pre_wage_payment):
        return BAND
    if c and c.contradictions:
        return BAND
    if f.block_revoked:
        return BAND
    if f.reviewed_report_upheld or f.open_reports >= 2:
        return BAND
    if (f.second_voter_flag or f.open_reports or f.checkin_mismatch or f.safety_alert
            or (c and c.cuts_over_half)):
        return RUKA
    if not f.call_done or not f.recording_consent or c is None or c.unclear:
        return KACHCHA
    if not (f.block_live and f.share_consent):
        return JAANCHA
    return PAKKA
