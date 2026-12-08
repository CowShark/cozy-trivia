"""Talks to The Trivia API (https://the-trivia-api.com/v2) and makes sure no question repeats.

The API's own no-repeat "sessions" need a paid key, so repeats are prevented on the
device instead: every question shown is recorded in the Store, and fetched questions
that were already seen are thrown away.
"""

import json
import random
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import deque
from dataclasses import dataclass

from storage import DIFFICULTIES, Store

BASE_URL = "https://the-trivia-api.com/v2"
BATCH_SIZE = 50          # the free API's maximum per request
MAX_EMPTY_FETCHES = 12   # give up after this many batches with nothing new in a row

try:
    import certifi
    _SSL = ssl.create_default_context(cafile=certifi.where())
except ImportError:  # pragma: no cover
    _SSL = ssl.create_default_context()


class TriviaError(Exception):
    """Network or server trouble."""


class OutOfQuestions(Exception):
    """Every question matching the current filters has already been seen."""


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

    @classmethod
    def from_json(cls, d: dict) -> "Question":
        answers = [d["correctAnswer"], *d["incorrectAnswers"]]
        random.shuffle(answers)
        return cls(
            id=d["id"],
            text=d["question"]["text"],
            category=d.get("category", ""),
            difficulty=d.get("difficulty", ""),
            correct=d["correctAnswer"],
            answers=answers,
            hint=d.get("hint") or None,
            explanation=d.get("explanation") or None,
        )


def _get(path: str, params: dict) -> object:
    url = f"{BASE_URL}{path}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers={"User-Agent": "CozyTrivia/1.0"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=15, context=_SSL) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < 2:  # rate limited: 20 requests per 5 seconds
                time.sleep(2 + attempt * 2)
                continue
            raise TriviaError(f"The trivia server answered with error {e.code}.") from e
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            raise TriviaError("Couldn't reach the trivia server. Check your connection.") from e
    raise TriviaError("The trivia server is busy. Try again in a moment.")


class QuestionSource:
    """Hands out unseen questions for one set of filters, fetching more as needed."""

    def __init__(self, store: Store, categories: list[str], difficulty: str, family_friendly: bool):
        self.store = store
        self.categories = list(categories)
        self.difficulties = DIFFICULTIES if difficulty == "mixed" else [difficulty]
        self.family_friendly = family_friendly
        self.buffer: deque[Question] = deque()
        self._total: int | None = None

    def _params(self) -> dict:
        p = {
            "categories": ",".join(self.categories),
            "difficulties": ",".join(self.difficulties),
            "types": "text_choice",
        }
        if self.family_friendly:
            p["contentFilter"] = "family"
        return p

    def total_available(self) -> int:
        if self._total is None:
            data = _get("/questions/count", self._params())
            self._total = int(data.get("count", 0)) if isinstance(data, dict) else 0
        return self._total

    def remaining(self) -> int:
        seen = self.store.seen_matching(self.categories, self.difficulties)
        return max(0, self.total_available() - seen)

    def _refill(self, want: int):
        if self.remaining() == 0:
            raise OutOfQuestions()
        buffered = {q.id for q in self.buffer}
        empty = 0
        while len(self.buffer) < want:
            batch = _get("/questions", {**self._params(), "limit": BATCH_SIZE})
            added = 0
            for d in batch if isinstance(batch, list) else []:
                qid = d.get("id")
                if not qid or qid in self.store.seen or qid in buffered:
                    continue
                try:
                    q = Question.from_json(d)
                except (KeyError, TypeError):
                    continue
                self.buffer.append(q)
                buffered.add(qid)
                added += 1
            if added:
                empty = 0
                # Few unseen left: take what we have rather than hunting for the last ones.
                if len(self.buffer) >= min(want, self.remaining()):
                    break
            else:
                empty += 1
                if empty >= MAX_EMPTY_FETCHES:
                    if self.buffer:
                        break
                    raise OutOfQuestions()
                time.sleep(0.3)

    def next(self) -> Question:
        """Blocking: returns the next unseen question and records it as seen."""
        if not self.buffer:
            self._refill(want=10)
        q = self.buffer.popleft()
        self.store.mark_seen(q.id, q.category, q.difficulty)
        return q
