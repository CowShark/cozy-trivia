"""The settings page: play mode, question source, difficulty, categories, color scheme, saved questions and history."""

import random

import flet as ft

from opentdb import OTDB_CATEGORIES
from storage import CATEGORIES
from themes import THEMES, C
from widgets import card, primary_button, quiet_button, section_label, segmented, text

DIFF_LABELS = {"easy": "Easy", "medium": "Medium", "hard": "Hard", "mixed": "Mixed"}
SOURCE_LABELS = {"trivia_api": "The Trivia API", "opentdb": "Open Trivia DB"}


def show_settings(app):
    """Draw the settings page. `app` is the running CozyTrivia."""
    s = app.s

    def set_setting(key, value, rebuild=False):
        s[key] = value
        app.store.save()
        if rebuild:
            app.show_home()

    def on_mode(e):
        set_setting("mode", e.control.selected[0], rebuild=True)

    def on_length(e):
        set_setting("round_length", int(e.control.selected[0]))

    def on_difficulty(e):
        set_setting("difficulty", e.control.selected[0])

    def toggle_category(key):
        def handler(e):
            cats = set(s["categories"])
            if e.control.selected:
                cats.add(key)
            else:
                cats.discard(key)
            set_setting("categories", [c for c in CATEGORIES if c in cats])
            update_start()
        return handler

    def set_all(on):
        set_setting("categories", list(CATEGORIES) if on else [], rebuild=True)

    def surprise(e):
        picks = random.sample(list(CATEGORIES), k=random.randint(2, 4))
        set_setting("categories", [c for c in CATEGORIES if c in picks], rebuild=True)

    def on_source(e):
        set_setting("source", e.control.selected[0], rebuild=True)

    def pick_otdb(cid):
        def handler(e):
            set_setting("opentdb_category", cid, rebuild=True)
        return handler

    def otdb_surprise(e):
        others = [c for c in OTDB_CATEGORIES if c != s["opentdb_category"]]
        set_setting("opentdb_category", random.choice(others), rebuild=True)

    def pick_theme(key):
        def handler(e):
            s["theme"] = key
            app.store.save()
            app.apply_theme()
            app.show_home()
        return handler

    def swatch(key, t):
        chosen = key == C.key
        return ft.Container(
            on_click=pick_theme(key),
            expand=True,
            ink=True,
            border_radius=16,
            padding=ft.Padding.symmetric(horizontal=6, vertical=8),
            content=ft.Column(
                spacing=6,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Container(
                        width=40,
                        height=40,
                        border_radius=20,
                        bgcolor=t["BG"],
                        border=ft.Border.all(3 if chosen else 1, C.INK if chosen else C.LINE),
                        alignment=ft.Alignment.CENTER,
                        content=ft.Container(width=20, height=20, border_radius=10, bgcolor=t["ACCENT"]),
                    ),
                    text(
                        t["name"],
                        size=12,
                        color=C.INK if chosen else C.MUTED,
                        weight=ft.FontWeight.W_600 if chosen else None,
                    ),
                ],
            ),
        )

    def chip(label, selected, on_select, checkmark=True):
        return ft.Chip(
            label=text(label, size=13),
            selected=selected,
            on_select=on_select,
            show_checkmark=checkmark,
            selected_color=C.ACCENT_SOFT,
            bgcolor=C.CARD,
            check_color=C.ACCENT,
            border_side=ft.BorderSide(1, C.LINE),
            shape=ft.RoundedRectangleBorder(radius=18),
        )

    opentdb = s["source"] == "opentdb"
    chips = [chip(label, key in s["categories"], toggle_category(key)) for key, label in CATEGORIES.items()]

    warn = text("Pick at least one category to begin.", size=13, color=C.BAD, visible=False)
    start = primary_button("Start", app.start, icon=ft.Icons.PLAY_ARROW_ROUNDED, expand=True)

    def update_start():
        empty = not opentdb and not s["categories"]
        start.disabled = empty
        start.opacity = 0.5 if empty else 1
        warn.visible = empty
        app.page.update()

    seen_count = len(app.store.seen)
    saved_count = len(app.store.saved)

    app.show(
        ft.Column(
            spacing=2,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                text("Cozy Trivia", size=32, weight=ft.FontWeight.BOLD)
            ],
        ),
        card(
            ft.Column(
                spacing=12,
                controls=[
                    section_label("How to play"),
                    segmented({"round": "Round", "endless": "Endless"}, s["mode"], on_mode),
                    *(
                        [
                            section_label("Questions per round"),
                            segmented({"5": "5", "10": "10", "20": "20"}, str(s["round_length"]), on_length),
                        ]
                        if s["mode"] == "round"
                        else []
                    ),
                ],
            )
        ),
        card(
            ft.Column(
                spacing=12,
                controls=[
                    section_label("Questions from"),
                    segmented(SOURCE_LABELS, s["source"], on_source),
                    text(
                        "About 5,000 questions, one category at a time. "
                        "No hints, explanations or family-friendly filter."
                        if opentdb
                        else "About 8,000 questions across ten categories, with hints and explanations.",
                        size=13,
                        color=C.MUTED,
                    ),
                ],
            )
        ),
        card(
            ft.Column(
                spacing=12,
                controls=[
                    section_label("Difficulty"),
                    segmented(DIFF_LABELS, s["difficulty"], on_difficulty),
                    text("Mixed picks easy, medium and hard at random.", size=13, color=C.MUTED),
                ],
            )
        ),
        card(
            ft.Column(
                spacing=12,
                controls=[
                    section_label("Category"),
                    ft.Row(
                        controls=[
                            chip(label, cid == s["opentdb_category"], pick_otdb(cid), checkmark=False)
                            for cid, label in OTDB_CATEGORIES.items()
                        ],
                        wrap=True,
                        spacing=8,
                        run_spacing=8,
                    ),
                    text(
                        "Open Trivia DB serves one category at a time. Pick the one you'd like to play.",
                        size=13,
                        color=C.MUTED,
                    ),
                    quiet_button("Pick one at random", otdb_surprise, icon=ft.Icons.AUTO_AWESOME),
                ],
            )
        )
        if opentdb
        else card(
            ft.Column(
                spacing=12,
                controls=[
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            section_label("Categories"),
                            ft.Row(
                                spacing=0,
                                controls=[
                                    quiet_button("All", lambda e: set_all(True)),
                                    quiet_button("None", lambda e: set_all(False)),
                                ],
                            ),
                        ],
                    ),
                    ft.Row(controls=chips, wrap=True, spacing=8, run_spacing=8),
                    text(
                        "Tap a category to skip it. Questions are drawn at random from the ones left on.",
                        size=13,
                        color=C.MUTED,
                    ),
                    quiet_button("Pick a few at random", surprise, icon=ft.Icons.AUTO_AWESOME),
                ],
            )
        ),
        card(
            ft.Column(
                spacing=8,
                controls=[
                    section_label("Color schemes"),
                    # four to a row, so the rows stay full and even on any screen
                    *[
                        ft.Row(spacing=4, controls=[swatch(k, THEMES[k]) for k in keys])
                        for keys in (list(THEMES)[i : i + 4] for i in range(0, len(THEMES), 4))
                    ],
                ],
            )
        ),
        card(
            ft.Column(
                spacing=6,
                controls=[
                    section_label("Saved questions"),
                    ft.Switch(
                        label="Show the save button",
                        value=s["save_button"],
                        active_color=C.ACCENT,
                        label_text_style=ft.TextStyle(color=C.INK, size=14),
                        on_change=lambda e: set_setting("save_button", e.control.value, rebuild=True),
                    ),
                    text(
                        f"{saved_count} saved." if saved_count
                        else "After answering, tap “Save this question” to keep one you liked."
                        if s["save_button"]
                        else "Turn this on to keep questions you liked.",
                        size=13,
                        color=C.MUTED,
                    ),
                    quiet_button("See saved questions", app.show_saved, icon=ft.Icons.STAR_ROUNDED)
                    if s["save_button"] or saved_count
                    else ft.Container(),
                ],
            )
        ),
        card(
            ft.Column(
                spacing=6,
                controls=[
                    ft.Switch(
                        label="Family-friendly questions only",
                        value=s["family_friendly"],
                        active_color=C.ACCENT,
                        label_text_style=ft.TextStyle(color=C.INK, size=14),
                        on_change=lambda e: set_setting("family_friendly", e.control.value),
                    )
                    if not opentdb
                    else ft.Container(),
                    text(
                        (
                            f"You've seen {seen_count:,} question{'s' if seen_count != 1 else ''}. "
                            if seen_count
                            else ""
                        )
                        + "Already seen questions will not be asked again.",
                        size=13,
                        color=C.MUTED,
                    ),
                    quiet_button("Forget my history", lambda e: confirm_forget(app), icon=ft.Icons.HISTORY_ROUNDED)
                    if seen_count
                    else ft.Container(),
                ],
            )
        ),
        warn,
        ft.Row(controls=[start]),
        ft.Text(
            text_align=ft.TextAlign.CENTER,
            size=12,
            color=C.MUTED,
            spans=[
                ft.TextSpan("Questions provided by "),
                link_span("The Trivia API", "https://the-trivia-api.com"),
                ft.TextSpan(" and "),
                link_span("Open Trivia DB", "https://opentdb.com"),
                ft.TextSpan(" ("),
                link_span("CC BY-SA 4.0", "https://creativecommons.org/licenses/by-sa/4.0/"),
                ft.TextSpan(")"),
            ],
        ),
    )
    update_start()


def link_span(label, url):
    return ft.TextSpan(
        label,
        url=url,
        style=ft.TextStyle(color=C.ACCENT, weight=ft.FontWeight.W_600, decoration=ft.TextDecoration.UNDERLINE),
    )


def confirm_forget(app):
    def do_forget(e):
        app.store.forget_history()
        app.source = None  # start fresh next time, without the old "used up" notes
        app.page.pop_dialog()
        app.show_home()

    app.page.show_dialog(
        ft.AlertDialog(
            bgcolor=C.CARD,
            title=text("Forget your history?", size=20, weight=ft.FontWeight.BOLD),
            content=text(
                "Questions you've already seen could come up again. Your settings stay as they are.",
                color=C.MUTED,
            ),
            actions=[
                quiet_button("Keep it", lambda e: app.page.pop_dialog()),
                quiet_button("Forget", do_forget),
            ],
        )
    )
