"""Talks to The Trivia API (https://the-trivia-api.com/v2), and holds what every source shares.

The API's own no-repeat "sessions" need a paid key, so repeats are prevented on the
device instead: every question shown is recorded in the Store, and fetched questions
that were already seen are thrown away (see questions.py).
"""

import hashlib
import json
import random
import re
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass

from storage import Store

BASE_URL = "https://the-trivia-api.com/v2"
BATCH_SIZE = 50          # the free API's maximum per request
USER_AGENT = "CozyTrivia/1.0"

try:
    import certifi
    SSL_CONTEXT = ssl.create_default_context(cafile=certifi.where())
except ImportError:  # pragma: no cover
    SSL_CONTEXT = ssl.create_default_context()


class TriviaError(Exception):
    """Network or server trouble."""


class OutOfQuestions(Exception):
    """Every question matching the current filters has already been seen."""


def text_key(text: str) -> str:
    """A short fingerprint of a question's wording, to spot the same question from two sources."""
    plain = re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()
    return hashlib.sha1(plain.encode("utf-8")).hexdigest()[:16]


@dataclass
class Question:
    id: str
    text: str
    category: str
    difficulty: str
    correct: str
    answers: list[str]
    hint: str | None
    explanation: str | None
    offline: bool = False  # came from the pack saved on the phone (see offline.py)

    @property
    def key(self) -> str:
        return text_key(self.text)

    @classmethod
    def make(cls, id, text, category, difficulty, correct, wrong, hint=None, explanation=None):
        answers = [correct, *wrong]
        random.shuffle(answers)
        return cls(id, text, category, difficulty, correct, answers, hint or None, explanation or None)


def get_json(url: str) -> object:
    """GET a URL and decode its JSON, retrying briefly if rate limited."""
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=15, context=SSL_CONTEXT) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < 2:
                time.sleep(2 + attempt * 2)
                continue
            raise TriviaError(f"The trivia server answered with error {e.code}.") from e
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as e:
            raise TriviaError("Couldn't reach the trivia server. Check your connection.") from e
    raise TriviaError("The trivia server is busy. Try again in a moment.")


def _get(path: str, params: dict) -> object:
    return get_json(f"{BASE_URL}{path}?{urllib.parse.urlencode(params)}")


class TriviaAPIProvider:
    """Batches of questions from The Trivia API for one set of filters."""

    name = "The Trivia API"

    def __init__(self, store: Store, categories: list[str], difficulties: list[str], family_friendly: bool):
        self.store = store
        self.categories = categories
        self.difficulties = difficulties
        self.family_friendly = family_friendly
        self._total: int | None = None
        self.dry = False   # set once nothing new is left here

    @staticmethod
    def owns(question_id: str) -> bool:
        return not question_id.startswith("otdb:")

    def _params(self) -> dict:
        p = {
            "categories": ",".join(self.categories),
            "difficulties": ",".join(self.difficulties),
            "types": "text_choice",
        }
        if self.family_friendly:
            p["contentFilter"] = "family"
        return p

    def has_more(self, buffered_ids: set[str]) -> bool:
        """False once every matching question is either seen or already waiting in the buffer."""
        if self.dry:
            return False
        if self._total is None:
            data = _get("/questions/count", self._params())
            self._total = int(data.get("count", 0)) if isinstance(data, dict) else 0
        seen = self.store.seen_matching(self.categories, self.difficulties, self.owns)
        waiting = sum(1 for qid in buffered_ids if self.owns(qid))
        return self._total - seen - waiting > 0

    def fetch(self) -> list[Question]:
        batch = _get("/questions", {**self._params(), "limit": BATCH_SIZE})
        out = []
        for d in batch if isinstance(batch, list) else []:
            try:
                out.append(Question.make(
                    id=d["id"],
                    text=d["question"]["text"],
                    category=d.get("category", ""),
                    difficulty=d.get("difficulty", ""),
                    correct=d["correctAnswer"],
                    wrong=d["incorrectAnswers"],
                    hint=d.get("hint"),
                    explanation=d.get("explanation"),
                ))
            except (KeyError, TypeError):
                continue
        return out
