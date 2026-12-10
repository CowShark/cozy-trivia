"""A pack of questions saved on the phone, so the app still works with no connection.

While online, the pack is quietly filled from The Trivia API with questions from every
category and difficulty (family-friendly only, so it suits any settings). When the
network can't be reached, questions come from the pack instead: ones that match the
current settings if there are any, otherwise any question in the pack.

The pack lives in its own file, so the frequent saves of the seen list stay small.
"""

import json
import os
import random
import threading
import time
from dataclasses import asdict
from pathlib import Path

from storage import CATEGORIES, DIFFICULTIES, Store
from trivia_api import Question, TriviaAPIProvider, TriviaError

PACK_SIZE = 400       # questions to keep saved
REFILL_BELOW = 300    # top the pack up once it drops below this
RETRY_AFTER = 600     # seconds to wait after a failed fill before trying again
MAX_FETCHES = 12      # most requests in one fill
FETCH_GAP = 1.0       # seconds between requests, to go easy on the server


class OfflinePack:
    def __init__(self, store: Store, path: Path | None = None):
        self.store = store
        self.path = path or store.path.with_name("offline_questions.json")
        self.questions: list[dict] = []
        self._lock = threading.Lock()       # guards self.questions and the file
        self._fill_lock = threading.Lock()  # one fill at a time
        self._failed_at = 0.0
        self._load()

    def _load(self):
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            fields = set(Question.__dataclass_fields__)
            self.questions = [d for d in data if isinstance(d, dict) and fields >= set(d) >= {"id", "text", "correct", "answers"}]
        except (OSError, ValueError, TypeError):
            self.questions = []

    def _save(self):
        tmp = self.path.with_name(f"{self.path.stem}.{os.getpid()}.{threading.get_ident()}.tmp")
        tmp.write_text(json.dumps(self.questions), encoding="utf-8")
        os.replace(tmp, self.path)

    def _is_seen(self, d: dict) -> bool:
        return d["id"] in self.store.seen or Question(**d).key in self.store.seen_keys

    def _prune(self) -> bool:
        """Drop questions seen since they were saved. True if any were dropped."""
        before = len(self.questions)
        self.questions = [d for d in self.questions if not self._is_seen(d)]
        return len(self.questions) != before

    def __len__(self) -> int:
        return len(self.questions)

    def take(self, categories: list[str], difficulties: list[str]) -> Question | None:
        """Removes and returns one unseen question, preferring ones matching the filters."""
        with self._lock:
            self._prune()
            if not self.questions:
                return None
            cats, diffs = set(categories), set(difficulties)
            matching = [i for i, d in enumerate(self.questions)
                        if d.get("category") in cats and d.get("difficulty") in diffs]
            i = random.choice(matching) if matching else random.randrange(len(self.questions))
            d = self.questions.pop(i)
            self._save()
        q = Question(**{**d, "offline": True})
        random.shuffle(q.answers)
        return q

    def fill(self):
        """Blocking, meant for a background thread: top the pack up while online."""
        if len(self.questions) >= REFILL_BELOW or time.monotonic() - self._failed_at < RETRY_AFTER:
            return
        if not self._fill_lock.acquire(blocking=False):
            return
        try:
            # One difficulty per request, in turn, so the pack has plenty of each.
            providers = [TriviaAPIProvider(self.store, list(CATEGORIES), [d], family_friendly=True)
                         for d in DIFFICULTIES]
            stale = 0
            for n in range(MAX_FETCHES):
                provider = providers[n % len(providers)]
                if len(self.questions) >= PACK_SIZE or stale >= 3:
                    break
                try:
                    batch = provider.fetch()
                except TriviaError:
                    self._failed_at = time.monotonic()
                    break
                with self._lock:
                    self._prune()
                    ids = {d["id"] for d in self.questions}
                    keys = {Question(**d).key for d in self.questions}
                    added = 0
                    for q in batch:
                        if len(self.questions) >= PACK_SIZE:
                            break
                        if (q.id in ids or q.key in keys
                                or q.id in self.store.seen or q.key in self.store.seen_keys):
                            continue
                        self.questions.append(asdict(q))
                        ids.add(q.id)
                        keys.add(q.key)
                        added += 1
                    if added:
                        self._save()
                stale = 0 if added else stale + 1
                time.sleep(FETCH_GAP)
        finally:
            self._fill_lock.release()
