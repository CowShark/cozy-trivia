# Cozy Trivia

A calm trivia pastime for Android, written in Python with [Flet](https://flet.dev).
Questions come from [The Trivia API](https://the-trivia-api.com) (free, no key needed).

## Features
- Opens straight into **Endless** mode (no score, stop any time). **Round** mode offers 5, 10 or 20 questions with a score.
- Difficulty: Easy, Medium, Hard, or **Mixed** (random).
- Categories: tap a category to skip it. Questions are drawn at random from the ones left on. "Pick a few at random" chooses some for you.
- **No repeats.** Every question shown is recorded on the device, and seen questions are filtered out.
  When every question for your settings has been used, the app says so. "Forget my history" starts fresh.
- Hints before answering and explanations after, when the API has them.
- Family-friendly filter (on by default).
- Eight color schemes, including two dark ones.
- Android back button asks whether to quit or open settings; the menu key opens settings.

## Layout
```
src/main.py           start-up, Android buttons, question and end screens
src/settings_page.py  the settings page
src/widgets.py        small UI building blocks shared by the screens
src/themes.py         color schemes
src/trivia_api.py     API client and the no-repeat question source
src/storage.py        settings and seen-question history (JSON in the app's private storage)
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
Questions are provided by [The Trivia API](https://the-trivia-api.com). The code is under the MIT License (see `LICENSE`).
