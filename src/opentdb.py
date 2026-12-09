"""Talks to Open Trivia DB (https://opentdb.com), a second free source of questions.

Its questions are under the Creative Commons Attribution-ShareAlike 4.0 licence,
credited on the settings page. They have no hints or explanations, and Open Trivia DB
has no family-friendly filter.

Open Trivia DB's "session tokens" remember what each token has been sent, so asking
with the same token never returns a question twice. The token is kept in the Store so
it lasts between app launches (the server forgets it after 6 hours unused).
"""

import random
import threading
import time
import urllib.parse

from storage import Store
from trivia_api import Question, TriviaError, get_json, text_key

BASE_URL = "https://opentdb.com"
BATCH_SIZE = 20  # each request covers one category, so smaller batches mix topics better
MIN_GAP = 5.2  # seconds between requests: the server allows one every 5 seconds per IP

# Open Trivia DB category id -> the app's category
CATEGORY_MAP = {
    9: "general_knowledge",       # General Knowledge
    10: "arts_and_literature",    # Entertainment: Books
    11: "film_and_tv",            # Entertainment: Film
    12: "music",                  # Entertainment: Music
    13: "arts_and_literature",    # Entertainment: Musicals & Theatres
    14: "film_and_tv",            # Entertainment: Television
    15: "sport_and_leisure",      # Entertainment: Video Games
    16: "sport_and_leisure",      # Entertainment: Board Games
    17: "science",                # Science & Nature
    18: "science",                # Science: Computers
    19: "science",                # Science: Mathematics
    20: "society_and_culture",    # Mythology
    21: "sport_and_leisure",      # Sports
    22: "geography",              # Geography
    23: "history",                # History
    24: "society_and_culture",    # Politics
    25: "arts_and_literature",    # Art
    26: "society_and_culture",    # Celebrities
    27: "science",                # Animals
    28: "general_knowledge",      # Vehicles
    29: "arts_and_literature",    # Entertainment: Comics
    30: "science",                # Science: Gadgets
    31: "film_and_tv",            # Entertainment: Japanese Anime & Manga
    32: "film_and_tv",            # Entertainment: Cartoon & Animations
}

_last_call = 0.0
_call_lock = threading.Lock()


def _call(path: str, params: dict) -> dict:
    """One request, spaced out to respect the server's rate limit."""
    global _last_call
    with _call_lock:
        wait = _last_call + MIN_GAP - time.monotonic()
        if wait > 0:
            time.sleep(wait)
        try:
            data = get_json(f"{BASE_URL}{path}?{urllib.parse.urlencode(params)}")
        finally:
            _last_call = time.monotonic()
    if not isinstance(data, dict):
        raise TriviaError("Open Trivia DB sent something unexpected.")
    return data


def _unquote(s: str) -> str:
    # Most text is UTF-8, but a few older questions use Windows-1252 for quote marks.
    raw = urllib.parse.unquote_to_bytes(s)
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        text = raw.decode("cp1252", errors="replace")
    return " ".join(text.split())


class OpenTDBProvider:
    """Batches of multiple-choice questions from Open Trivia DB for one set of filters."""

    name = "Open Trivia DB"

    def __init__(self, store: Store, categories: list[str], difficulties: list[str]):
        self.store = store
        wanted = set(categories)
        # Ask by difficulty only when one is picked; "mixed" asks for any difficulty.
        diff = difficulties[0] if len(difficulties) == 1 else None
        # (category id, difficulty) -> batch size to ask for; dropped once used up
        self.live = {(cid, diff): BATCH_SIZE for cid, cat in CATEGORY_MAP.items() if cat in wanted}

    @property
    def dry(self) -> bool:
        return not self.live

    @dry.setter
    def dry(self, value: bool):
        if value:
            self.live.clear()

    @staticmethod
    def owns(question_id: str) -> bool:
        return question_id.startswith("otdb:")

    def has_more(self, buffered_ids: set[str]) -> bool:
        return bool(self.live)

    def _token(self, renew: bool = False) -> str:
        token = self.store.state.get("opentdb_token")
        if renew or not token:
            data = _call("/api_token.php", {"command": "request"})
            token = data.get("token")
            if not token:
                raise TriviaError("Open Trivia DB didn't hand out a session token.")
            self.store.state["opentdb_token"] = token
            self.store.save()
        return token

    def fetch(self) -> list[Question]:
        combo = random.choice(list(self.live))
        cid, diff = combo
        params = {"amount": self.live[combo], "category": cid, "type": "multiple", "encode": "url3986"}
        if diff:
            params["difficulty"] = diff

        data = _call("/api.php", {**params, "token": self._token()})
        code = data.get("response_code")
        if code == 3:  # token unknown or expired: get a new one and ask again
            data = _call("/api.php", {**params, "token": self._token(renew=True)})
            code = data.get("response_code")

        if code == 1:  # fewer left than asked for: ask for fewer next time
            smaller = {BATCH_SIZE: 5, 5: 1}.get(self.live[combo])
            if smaller:
                self.live[combo] = smaller
            else:
                del self.live[combo]
            return []
        if code == 4:  # this token has been sent everything in this category
            del self.live[combo]
            return []
        if code == 5:  # rate limited despite the spacing; try again later
            return []
        if code != 0:
            raise TriviaError(f"Open Trivia DB answered with code {code}.")

        out = []
        for d in data.get("results", []):
            try:
                text = _unquote(d["question"])
                out.append(Question.make(
                    id="otdb:" + text_key(text),
                    text=text,
                    category=CATEGORY_MAP[cid],
                    difficulty=_unquote(d["difficulty"]),
                    correct=_unquote(d["correct_answer"]),
                    wrong=[_unquote(a) for a in d["incorrect_answers"]],
                ))
            except (KeyError, TypeError):
                continue
        return out
