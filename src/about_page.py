"""The About page: version, where the questions come from, privacy and license."""

import flet as ft

from themes import C
from widgets import card, link_span, section_label, text

# Keep in step with `version` in pyproject.toml (the built app can't read that file).
APP_VERSION = "1.0.0"
REPO_URL = "https://github.com/CowShark/cozy-trivia"


def show_about(app):
    """Draw the About page. `app` is the running CozyTrivia."""

    def para(*spans, size=14):
        return ft.Text(size=size, color=C.MUTED, spans=[
            ft.TextSpan(x) if isinstance(x, str) else x for x in spans
        ])

    def section(title, *controls):
        return card(ft.Column(spacing=8, controls=[section_label(title), *controls]))

    header = ft.Row(
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
        controls=[
            ft.IconButton(
                icon=ft.Icons.ARROW_BACK_ROUNDED,
                icon_color=C.MUTED,
                tooltip="Back to settings",
                on_click=app.show_home,
            ),
            text("About", size=22, weight=ft.FontWeight.BOLD),
        ],
    )

    intro = card(
        ft.Column(
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=8,
            controls=[
                ft.Container(
                    content=ft.Image(src="icon.png", width=72, height=72),
                    border_radius=18,
                    clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                ),
                text("Cozy Trivia", size=22, weight=ft.FontWeight.BOLD),
                text(f"Version {APP_VERSION}", size=13, color=C.MUTED),
                text(
                    "A calm trivia pastime. No timers and no streaks, just a question whenever you'd like one.",
                    size=14,
                    color=C.MUTED,
                    align=ft.TextAlign.CENTER,
                ),
            ],
        ),
        padding=24,
    )

    app.show(
        header,
        intro,
        section(
            "Questions",
            para(
                "Questions come from ",
                link_span("The Trivia API", "https://the-trivia-api.com"),
                " and ",
                link_span("Open Trivia DB", "https://opentdb.com"),
                ". Both are free to use. Open Trivia DB's questions are shared under the ",
                link_span("CC BY-SA 4.0", "https://creativecommons.org/licenses/by-sa/4.0/"),
                " license.",
            ),
        ),
        section(
            "Your data",
            para(
                "Your settings, the questions you've seen and the ones you've saved stay on this phone. "
                "The app only goes online to fetch questions."
            ),
        ),
        section(
            "Made with",
            para(
                "Python and ",
                link_span("Flet", "https://flet.dev"),
                ". Cozy Trivia is open source under the MIT license; the code is on ",
                link_span("GitHub", REPO_URL),
                ".",
            ),
        ),
    )
