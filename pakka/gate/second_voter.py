"""Second voter: character n-gram naive Bayes over normalised text.

Works on misspelt, mixed-language text with no language model and runs offline
(the idea behind the abandoned Stevens deception-detection patent). It only reads
listings the rules passed, and its only output is "hold this for a person".
"""
import math
from collections import Counter

from .normalize import normalize

N = (3, 4, 5)


def _grams(text):
    text = f" {normalize(text)} "
    return [text[i:i + n] for n in N for i in range(len(text) - n + 1)]


class SecondVoter:
    def __init__(self, threshold=0.0):
        self.threshold = threshold
        self._counts = {True: Counter(), False: Counter()}
        self._docs = Counter()
        self._vocabulary = set()

    def train(self, examples):
        """examples: (text, asks_for_money)."""
        for text, label in examples:
            grams = _grams(text)
            self._counts[label].update(grams)
            self._vocabulary.update(grams)
            self._docs[label] += 1
        return self

    def score(self, text):
        """Mean log-odds per gram; above the threshold means suspicious."""
        if not self._docs[True] or not self._docs[False]:
            raise ValueError("train on both classes first")
        grams = [g for g in _grams(text) if g in self._vocabulary]
        if not grams:
            return 0.0
        size = len(self._vocabulary)
        totals = {k: sum(c.values()) for k, c in self._counts.items()}
        odds = sum(math.log((self._counts[True][g] + 1) / (totals[True] + size))
                   - math.log((self._counts[False][g] + 1) / (totals[False] + size)) for g in grams)
        return odds / len(grams)

    def suspicious(self, text):
        return self.score(text) > self.threshold
