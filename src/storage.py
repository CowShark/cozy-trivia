"""Saves settings and the list of questions already seen, as a JSON file on the device."""

import json
import os
import threading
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

DEFAULT_SETTINGS = {
    "mode": "endless",        # "round" (scored) or "endless" (no score)
    "difficulty": "mixed",    # "easy", "medium", "hard" or "mixed"
    "categories": list(CATEGORIES),  # categories left switched on
    "round_length": 10,
    "family_friendly": True,
    "theme": "oatmeal",       # colour theme, see THEMES in themes.py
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
        # question id -> [category, difficulty]; kept so we can tell how much of
        # a filter's pool has been used up.
        self.seen: dict[str, list[str]] = {}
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
        self.seen = {k: v for k, v in data.get("seen", {}).items() if isinstance(v, list)}

    def save(self):
        # One save at a time: questions can be marked seen from a background thread.
        with _save_lock:
            data = json.dumps({"settings": self.settings, "seen": dict(self.seen)})
            tmp = self.path.with_name(f"{self.path.stem}.{os.getpid()}.{threading.get_ident()}.tmp")
            tmp.write_text(data, encoding="utf-8")
            os.replace(tmp, self.path)

    def mark_seen(self, question_id: str, category: str, difficulty: str):
        self.seen[question_id] = [category, difficulty]
        self.save()

    def seen_matching(self, categories: list[str], difficulties: list[str]) -> int:
        cats, diffs = set(categories), set(difficulties)
        return sum(1 for c, d in self.seen.values() if c in cats and d in diffs)

    def forget_history(self):
        self.seen.clear()
        self.save()
