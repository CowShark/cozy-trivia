# Cozy Trivia

A calm trivia pastime for Android, written in Python with [Flet](https://flet.dev).
Questions come from [The Trivia API](https://the-trivia-api.com) or [Open Trivia DB](https://opentdb.com) (both free, no key needed).

## Features
- Opens straight into **Endless** mode (no score, stop any time). **Round** mode offers 5, 10 or 20 questions with a score.
- Difficulty: Easy, Medium, Hard, or **Mixed** (random).
- Categories: tap a category to skip it. Questions are drawn at random from the ones left on. "Pick a few at random" chooses some for you.
- **No repeats.** Every question shown is recorded on the device, and seen questions are filtered out.
  When every question for your settings has been used, the app says so. "Forget my history" starts fresh.
- Hints before answering and explanations after, when the API has them.
- Family-friendly filter (on by default).
- Choose the question source in settings. The Trivia API (the default) mixes ten categories, with hints and explanations.
  Open Trivia DB plays one of its 24 categories at a time, with no hints, explanations or family-friendly filter.
- **Saved questions** (off by default). Switch on "Show the save button" in settings, then tap "Save this question" after answering to keep one. They are listed under Saved questions in settings.
- **Works offline.** While online, about 400 family-friendly questions are saved on the phone in the background.
  With no connection, questions come from that pack (matching your settings when it can), marked "Offline".
- An About page (from settings) with the version, credits and license.
- Eight color schemes, including two dark ones.
- Android back button asks whether to quit or open settings; the menu key opens settings.

## Layout
```
src/main.py           start-up, Android buttons, question and end screens
src/settings_page.py  the settings page
src/saved_page.py     the saved (starred) questions
src/about_page.py     the About page: version, credits, privacy, license
src/widgets.py        small UI building blocks shared by the screens
src/themes.py         color schemes
src/questions.py      hands out questions from the chosen source; makes sure none repeats
src/trivia_api.py     The Trivia API client, and the Question type
src/opentdb.py        Open Trivia DB client and its categories
src/offline.py        the pack of questions saved for when there's no connection
src/storage.py        settings, seen-question history and saved questions (JSON in the app's private storage)
src/assets/icon.png   app icon, drawn by tools/make_icon.py
pyproject.toml        Flet build settings (app name, package id, INTERNET permission)
```

## Set up
Needs Python 3.10 or newer.
```powershell
python -m venv .venv
.\.venv\Scripts\pip install flet==1.1.3 certifi
```

## Run on the computer
```powershell
.\.venv\Scripts\flet run src\main.py
```
Add `--web` to open it in a browser instead of a desktop window.

## Build the Android APK
```powershell
.\.venv\Scripts\flet build apk --arch arm64-v8a
```
`--arch arm64-v8a` makes a slim build (about 56 MB) for modern phones; leave it out for a universal APK.
On Windows, building needs Developer Mode switched on. The APK lands in `build\apk\`.
Install it on a phone with USB debugging on:
```powershell
adb install -r build\apk\cozy-trivia.apk
```

## Credits and license
Questions are provided by [The Trivia API](https://the-trivia-api.com) and [Open Trivia DB](https://opentdb.com).
Open Trivia DB questions are under the [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) licence.
The code is under the MIT License (see `LICENSE`).
