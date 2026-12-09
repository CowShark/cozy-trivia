"""Mixes questions from every source and makes sure none is shown twice.

Repeats are prevented on the device: every question shown is recorded in the Store,
both by id and by a fingerprint of its wording, so the same question coming from two
different sources is also caught.
"""

import random
import threading
import time
from collections import deque

from opentdb import OpenTDBProvider
from storage import DIFFICULTIES, Store
from trivia_api import OutOfQuestions, Question, TriviaAPIProvider, TriviaError

MAX_EMPTY_FETCHES = 12   # a source with nothing new this many times in a row is used up
LOW_WATER = 10           # start fetching more in the background below this many ready
TOP_UP_TO = 20           # ...and aim to have at least this many ready


class QuestionSource:
    """Hands out unseen questions for one set of settings, fetching more as needed."""

    def __init__(self, store: Store, categories: list[str], difficulty: str,
                 family_friendly: bool, use_opentdb: bool):
        self.store = store
        self.settings = (list(categories), difficulty, family_friendly, use_opentdb)
        difficulties = DIFFICULTIES if difficulty == "mixed" else [difficulty]
        # The Trivia API comes first: it answers fastest, so it serves the first question.
        self.providers = [TriviaAPIProvider(store, list(categories), difficulties, family_friendly)]
        if use_opentdb:
            self.providers.append(OpenTDBProvider(store, list(categories), difficulties))
        self._empty = {p: 0 for p in self.providers}
        self._fetched: set = set()  # sources asked at least once
        self.buffer: deque[Question] = deque()
        self._lock = threading.Lock()  # one fetch at a time

    def matches(self, categories, difficulty, family_friendly, use_opentdb) -> bool:
        """True if this source was made for the same settings, so its buffer can be reused."""
        return self.settings == (list(categories), difficulty, family_friendly, use_opentdb)

    def ready(self) -> bool:
        """True if a question can be handed out right away, with no network wait."""
        return bool(self.buffer)

    def _refill(self, want: int):
        failed: set = set()
        last_error: TriviaError | None = None
        while len(self.buffer) < want:
            buffered_ids = {q.id for q in self.buffer}
            live = []
            for p in self.providers:
                if p in failed:
                    continue
                try:
                    if p.has_more(buffered_ids):
                        live.append(p)
                except TriviaError as e:
                    failed.add(p)
                    last_error = e
            if not live:
                if self.buffer:
                    return  # take what we have
                if last_error and failed:
                    raise last_error
                raise OutOfQuestions()

            # Nothing ready yet: use the quickest source. Otherwise bring in any source
            # not asked yet, so the mix starts early, then pick at random.
            if not self.buffer:
                p = live[0]
            else:
                p = next((x for x in live if x not in self._fetched), None) or random.choice(live)
            try:
                batch = p.fetch()
            except TriviaError as e:
                failed.add(p)
                last_error = e
                continue
            self._fetched.add(p)

            buffered_keys = {q.key for q in self.buffer}
            added = 0
            for q in batch:
                if (q.id in self.store.seen or q.id in buffered_ids
                        or q.key in self.store.seen_keys or q.key in buffered_keys):
                    continue
                self.buffer.append(q)
                buffered_ids.add(q.id)
                buffered_keys.add(q.key)
                added += 1

            if added:
                self._empty[p] = 0
                mixed = list(self.buffer)
                random.shuffle(mixed)
                self.buffer = deque(mixed)
            else:
                self._empty[p] += 1
                if self._empty[p] >= MAX_EMPTY_FETCHES:
                    p.dry = True
                time.sleep(0.3)

    def top_up(self):
        """Blocking, meant for a background thread: fetch more once the buffer runs low.

        Problems are ignored here; if they persist, next() will hit and report them.
        """
        low = len(self.buffer) < LOW_WATER
        unasked = any(p not in self._fetched and not p.dry for p in self.providers)
        if not (low or unasked) or not self._lock.acquire(blocking=False):
            return  # plenty left from every source, or a fetch is already under way
        try:
            # Running low: fill up. Otherwise just one batch from a source not asked yet.
            self._refill(want=TOP_UP_TO if low else len(self.buffer) + 1)
        except (TriviaError, OutOfQuestions):
            pass
        finally:
            self._lock.release()

    def next(self) -> Question:
        """Blocking: returns the next unseen question and records it as seen."""
        if not self.buffer:
            with self._lock:  # waits for a background top-up if one is running
                if not self.buffer:
                    self._refill(want=10)
        q = self.buffer.popleft()
        self.store.mark_seen(q.id, q.category, q.difficulty, q.key)
        return q
