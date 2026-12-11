"""A personal phrase in every genuine message, so a fake "PAKKA" message stands out.

The phrase is derived from a secret key, the worker and a rotation number, so nothing about it is stored per
worker and a worker who suspects it leaked can have it changed. Four words from a list of 64 are about
16 million phrases; a message must start with the whole phrase in brackets and a space.
"""
import hashlib
import hmac
import secrets

WORDS = ("aam", "neem", "ganga", "kamal", "sooraj", "chand", "peepal", "mor", "gulab", "sitar",
         "diya", "pahad", "nadi", "titli", "bansuri", "kheti", "barish", "koyal", "tulsi", "machhli",
         "tara", "badal", "jungle", "mitti", "dhan", "gehun", "chai", "sarson", "ghoda", "hathi",
         "sher", "tota", "mayur", "kabootar", "billi", "kutta", "gaay", "bakri", "chidiya", "madhu",
         "nimbu", "anaar", "kela", "angoor", "seb", "amrud", "papita", "tarbooz", "pyaz", "mirch",
         "haldi", "jeera", "lauki", "bhindi", "palak", "gobhi", "matar", "chana", "moong", "arhar",
         "ghee", "dahi", "makhan", "shehad")
WORD_COUNT = 4


class CodeWords:
    def __init__(self, key=None):
        self._key = key or secrets.token_bytes(32)
        self._rotation = {}

    def _phrase(self, worker):
        material = f"{worker}|{self._rotation.get(worker, 0)}".encode()
        digest = hmac.new(self._key, material, hashlib.sha256).digest()
        return " ".join(WORDS[digest[i] % len(WORDS)] for i in range(WORD_COUNT))

    def issue(self, worker):
        return self._phrase(str(worker))

    def rotate(self, worker):
        """A new phrase for this worker; the old one stops being genuine."""
        worker = str(worker)
        self._rotation[worker] = self._rotation.get(worker, 0) + 1
        return self._phrase(worker)

    def stamp(self, worker, message):
        return f"[{self.issue(worker)}] {message}"

    def genuine(self, worker, message):
        if not isinstance(message, str):
            return False
        head = f"[{self.issue(worker)}]"
        start = message[: len(head)]
        rest = message[len(head): len(head) + 1]
        return hmac.compare_digest(start.encode(), head.encode()) and rest in ("", " ")
