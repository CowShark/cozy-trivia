"""The saved questions page: questions starred after answering, newest first."""

import flet as ft

from storage import category_label
from themes import C
from widgets import card, text


def show_saved(app):
    """Draw the saved questions. `app` is the running CozyTrivia."""
    saved = list(reversed(app.store.saved))

    def unsave(question_id):
        def handler(e):
            app.store.unsave_question(question_id)
            show_saved(app)
        return handler

    def saved_card(d):
        tag = " · ".join(x for x in (category_label(d.get("category") or ""),
                                     (d.get("difficulty") or "").title()) if x)
        rows = [
            ft.Row(
                vertical_alignment=ft.CrossAxisAlignment.START,
                controls=[
                    ft.Column(
                        expand=True,
                        spacing=6,
                        controls=[
                            text(tag, size=12, color=C.ACCENT, weight=ft.FontWeight.W_600) if tag else ft.Container(),
                            text(d["text"], size=16, weight=ft.FontWeight.W_600),
                        ],
                    ),
                    ft.IconButton(
                        icon=ft.Icons.STAR_ROUNDED,
                        icon_color=C.ACCENT,
                        tooltip="Remove from saved",
                        on_click=unsave(d["id"]),
                    ),
                ],
            ),
            ft.Container(
                content=ft.Row(
                    spacing=8,
                    controls=[
                        ft.Icon(ft.Icons.CHECK_CIRCLE_ROUNDED, color=C.GOOD, size=18),
                        text(d["correct"], size=15, weight=ft.FontWeight.W_600, expand=True),
                    ],
                ),
                bgcolor=C.GOOD_SOFT,
                border_radius=14,
                padding=ft.Padding.symmetric(horizontal=12, vertical=10),
            ),
        ]
        if d.get("explanation"):
            rows.append(text(d["explanation"], size=13, color=C.MUTED))
        return card(ft.Column(spacing=10, controls=rows), padding=18)

    header = ft.Row(
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
        controls=[
            ft.IconButton(
                icon=ft.Icons.ARROW_BACK_ROUNDED,
                icon_color=C.MUTED,
                tooltip="Back to settings",
                on_click=app.show_home,
            ),
            text("Saved questions", size=22, weight=ft.FontWeight.BOLD),
        ],
    )

    if saved:
        count = len(saved)
        body = [
            text(f"{count} saved question{'s' if count != 1 else ''}. Tap a star to remove one.",
                 size=13, color=C.MUTED),
            *[saved_card(d) for d in saved],
        ]
    else:
        body = [
            card(
                ft.Column(
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=10,
                    controls=[
                        ft.Icon(ft.Icons.STAR_BORDER_ROUNDED, color=C.ACCENT, size=40),
                        text("Nothing saved yet", size=18, weight=ft.FontWeight.BOLD),
                        text(
                            "After answering a question, tap the star beside Next question to keep it here.",
                            size=14,
                            color=C.MUTED,
                            align=ft.TextAlign.CENTER,
                        ),
                    ],
                ),
                padding=28,
            )
        ]
    app.show(header, *body)
