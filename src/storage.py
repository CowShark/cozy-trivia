"""Saves settings, the questions already seen and the ones starred to keep, as a JSON file on the device."""

import json
import os
import threading
import time
from pathlib import Path

_save_lock = threading.Lock()

CATEGORIES = {
    "general_knowledge": "General Knowledge",
    "history": "History",
    "geography": "Geography",
    "science": "Science",
    "arts_and_literature": "Arts & Literature",
    "music": "Music",
    "film_and_tv": "Film & TV",
    "food_and_drink": "Food & Drink",
    "society_and_culture": "Society & Culture",
    "sport_and_leisure": "Sport & Leisure",
}

DIFFICULTIES = ["easy", "medium", "hard"]


def category_label(category: str) -> str:
    """The Trivia API sends keys like "film_and_tv"; Open Trivia DB questions carry their name."""
    if category in CATEGORIES:
        return CATEGORIES[category]
    return category.replace("_", " ").title() if "_" in category else category

DEFAULT_SETTINGS = {
    "mode": "endless",        # "round" (scored) or "endless" (no score)
    "difficulty": "mixed",    # "easy", "medium", "hard" or "mixed"
    "categories": list(CATEGORIES),  # categories left switched on
    "round_length": 10,
    "family_friendly": True,
    "source": "trivia_api",   # "trivia_api" (The Trivia API) or "opentdb" (Open Trivia DB)
    "opentdb_category": 9,    # the one Open Trivia DB category to play (9 = General Knowledge)
    "theme": "oatmeal",       # colour theme, see THEMES in themes.py
    "save_button": False,     # show "Save this question" after answering (off until switched on)
}


def _data_dir() -> Path:
    # Flet sets this to the app's private storage folder on Android and in `flet run`.
    base = os.environ.get("FLET_APP_STORAGE_DATA")
    path = Path(base) if base else Path(__file__).resolve().parent.parent / ".appdata"
    path.mkdir(parents=True, exist_ok=True)
    return path


class Store:
    def __init__(self, path: Path | None = None):
        self.path = path or (_data_dir() / "cozy_trivia.json")
        self.settings = dict(DEFAULT_SETTINGS)
        # question id -> [category, difficulty, wording fingerprint]; kept so we can tell
        # how much of a filter's pool has been used up, and to catch the same question
        # arriving from a second source. (Older entries have no fingerprint.)
        self.seen: dict[str, list[str]] = {}
        self.seen_keys: set[str] = set()
        # small bits of state for the question sources, e.g. Open Trivia DB's token
        self.state: dict = {}
        # questions starred to keep, oldest first: id, text, correct, category, difficulty,
        # explanation, saved_at. "Forget my history" leaves these alone.
        self.saved: list[dict] = []
        self._load()

    def _load(self):
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return
        saved = data.get("settings", {})
        for key in DEFAULT_SETTINGS:
            if key in saved:
                self.settings[key] = saved[key]
        self.settings["categories"] = [c for c in self.settings["categories"] if c in CATEGORIES]
        self.seen = {k: v for k, v in data.get("seen", {}).items() if isinstance(v, list) and len(v) >= 2}
        self.seen_keys = {v[2] for v in self.seen.values() if len(v) >= 3}
        self.state = data.get("state", {}) if isinstance(data.get("state"), dict) else {}
        saved = data.get("saved", [])
        self.saved = [d for d in saved if isinstance(d, dict) and {"id", "text", "correct"} <= set(d)] \
            if isinstance(saved, list) else []

    def save(self):
        # One save at a time: questions can be marked seen from a background thread.
        with _save_lock:
            data = json.dumps({"settings": self.settings, "seen": dict(self.seen),
                               "state": dict(self.state), "saved": list(self.saved)})
            tmp = self.path.with_name(f"{self.path.stem}.{os.getpid()}.{threading.get_ident()}.tmp")
            tmp.write_text(data, encoding="utf-8")
            os.replace(tmp, self.path)

    def mark_seen(self, question_id: str, category: str, difficulty: str, key: str):
        self.seen[question_id] = [category, difficulty, key]
        self.seen_keys.add(key)
        self.save()

    def is_saved(self, question_id: str) -> bool:
        return any(d["id"] == question_id for d in self.saved)

    def save_question(self, q):
        """Star a question (a trivia_api.Question) to find it again later."""
        if not self.is_saved(q.id):
            self.saved.append({
                "id": q.id, "text": q.text, "correct": q.correct, "category": q.category,
                "difficulty": q.difficulty, "explanation": q.explanation, "saved_at": int(time.time()),
            })
            self.save()

    def unsave_question(self, question_id: str):
        self.saved = [d for d in self.saved if d["id"] != question_id]
        self.save()

    def seen_matching(self, categories: list[str], difficulties: list[str], owns=lambda qid: True) -> int:
        """How many seen questions match these filters, counting only ids `owns` accepts."""
        cats, diffs = set(categories), set(difficulties)
        return sum(1 for qid, v in self.seen.items() if owns(qid) and v[0] in cats and v[1] in diffs)

    def forget_history(self):
        self.seen.clear()
        self.seen_keys.clear()
        # A fresh Open Trivia DB token, so it sends everything again too.
        self.state.pop("opentdb_token", None)
        self.save()
