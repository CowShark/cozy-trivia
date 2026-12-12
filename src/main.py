"""Cozy Trivia: a calm trivia pastime for Android, written in Python with Flet."""

import asyncio

import flet as ft

from offline import OfflinePack
from questions import QuestionSource
from about_page import show_about
from saved_page import show_saved
from settings_page import show_settings
from storage import Store, category_label
from themes import C
from trivia_api import OutOfQuestions, Question, TriviaError
from widgets import card, primary_button, quiet_button, text


class CozyTrivia:
    def __init__(self, page: ft.Page):
        self.page = page
        self.store = Store()
        self.source: QuestionSource | None = None
        self.offline = OfflinePack(self.store)  # questions saved for when there's no connection
        # per-run state
        self.mode = "round"
        self.asked = 0
        self.score = 0
        self.question: Question | None = None
        self.answered = False

        page.title = "Cozy Trivia"
        page.padding = 0
        self.apply_theme()
        # Keep the phone upright: the layout is made for portrait.
        if page.platform.is_mobile():
            page.run_task(page.set_allowed_device_orientations, [ft.DeviceOrientation.PORTRAIT_UP])

        # Android back button: the root view refuses to pop and asks us instead.
        root = page.views[0]
        root.can_pop = False
        root.on_confirm_pop = self.on_back
        # Android menu key (on phones that still have one) opens settings.
        page.on_keyboard_event = self.on_key
        self.on_settings = False
        self.on_subpage = False  # the saved questions or About page, both reached from settings
        self.back_dialog: ft.AlertDialog | None = None

        self.body = ft.Column(spacing=16, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)
        page.add(
            ft.SafeArea(
                expand=True,
                content=ft.Column(
                    expand=True,
                    scroll=ft.ScrollMode.AUTO,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Container(
                            content=self.body,
                            width=560,
                            padding=ft.Padding.symmetric(horizontal=18, vertical=20),
                        )
                    ],
                ),
            )
        )
        # Open straight into endless play; settings are a back-press or tap away.
        if self.s["source"] == "opentdb" or self.s["categories"]:
            page.run_task(self.start, None, "endless")
        else:
            self.show_home()

    @property
    def s(self):
        return self.store.settings

    def apply_theme(self):
        C.apply(self.s.get("theme", "oatmeal"))
        self.page.bgcolor = C.BG
        self.page.theme_mode = ft.ThemeMode.DARK if C.dark else ft.ThemeMode.LIGHT
        self.page.theme = ft.Theme(color_scheme_seed=C.ACCENT)
        self.page.dark_theme = ft.Theme(color_scheme_seed=C.ACCENT)

    def show(self, *controls):
        self.body.controls = list(controls)
        self.page.update()

    # ---- Android buttons --------------------------------------------------------
    async def on_back(self, e):
        """Back pressed: ask whether to quit or go to settings."""
        root = self.page.views[0]
        if self.back_dialog is not None:  # already asking
            await root.confirm_pop(False)
            return
        if self.on_subpage:  # back from saved questions or About goes to settings
            await root.confirm_pop(False)
            self.show_home()
            return

        def answer(should_quit, then=None):
            async def handler(e):
                self.back_dialog = None
                self.page.pop_dialog()
                await root.confirm_pop(should_quit)
                if then:
                    result = then()
                    if asyncio.iscoroutine(result):
                        await result
            return handler

        async def on_dismiss(e):
            # tapped outside or pressed back again: just stay put
            if self.back_dialog is not None:
                self.back_dialog = None
                await root.confirm_pop(False)

        if self.on_settings:
            title = "Leave Cozy Trivia?"
            actions = [
                quiet_button("Quit", answer(True)),
                quiet_button("Play", answer(False, self.start)),
            ]
        else:
            title = "Take a break?"
            actions = [
                quiet_button("Quit", answer(True)),
                quiet_button("Settings", answer(False, self.show_home)),
                quiet_button("Keep playing", answer(False)),
            ]

        self.back_dialog = ft.AlertDialog(
            bgcolor=C.CARD,
            title=text(title, size=20, weight=ft.FontWeight.BOLD),
            actions=actions,
            actions_alignment=ft.MainAxisAlignment.END,
            on_dismiss=on_dismiss,
        )
        self.page.show_dialog(self.back_dialog)

    def on_key(self, e: ft.KeyboardEvent):
        # The menu key's name varies by platform: "Context Menu", "Menu", or blank.
        if e.key in ("Context Menu", "Menu", "") and not self.on_settings and self.back_dialog is None:
            self.show_home()

    # ---- settings ---------------------------------------------------------------
    def show_home(self, e=None):
        self.on_settings = True
        self.on_subpage = False
        show_settings(self)

    def show_saved(self, e=None):
        self.on_settings = False
        self.on_subpage = True
        show_saved(self)

    def show_about(self, e=None):
        self.on_settings = False
        self.on_subpage = True
        show_about(self)

    # ---- playing ----------------------------------------------------------------
    async def start(self, e=None, mode=None):
        s = self.s
        self.on_settings = False
        self.on_subpage = False
        self.mode = mode or s["mode"]
        self.asked = 0
        self.score = 0
        # Keep the questions already fetched if the settings haven't changed.
        wanted = (s["source"], s["categories"], s["difficulty"], s["family_friendly"], s["opentdb_category"])
        if not (self.source and self.source.matches(*wanted)):
            self.source = QuestionSource(self.store, *wanted, offline=self.offline)
        await self.next_question()

    def show_loading(self):
        self.show(
            ft.Container(height=120),
            ft.Column(
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=16,
                controls=[
                    ft.ProgressRing(color=C.ACCENT, width=36, height=36),
                    text("Finding a fresh question...", color=C.MUTED),
                ],
            ),
        )

    async def next_question(self, e=None):
        if self.mode == "round" and self.asked >= self.s["round_length"]:
            self.show_results()
            return
        source = self.source
        try:
            if source.ready():
                q = source.next()  # already fetched: no spinner, no wait
            else:
                self.show_loading()
                q = await asyncio.to_thread(source.next)
        except OutOfQuestions:
            self.show_out_of_questions()
            return
        except TriviaError as err:
            self.show_error(str(err))
            return
        self.asked += 1
        self.question = q
        self.answered = False
        self.show_question()
        # Fetch more in the background while this question is on screen.
        try:
            self.page.run_task(asyncio.to_thread, source.top_up)
        except (AttributeError, RuntimeError):
            pass  # the app is closing; nothing to fetch for

    def top_bar(self):
        q = self.question
        left = ft.IconButton(
            icon=ft.Icons.TUNE_ROUNDED,
            icon_color=C.MUTED,
            tooltip="Settings",
            on_click=self.show_home,
        )
        tag = ft.Container(
            content=text(
                f"{category_label(q.category)} · {q.difficulty.title()}",
                size=12,
                color=C.ACCENT,
                weight=ft.FontWeight.W_600,
            ),
            bgcolor=C.ACCENT_SOFT,
            border_radius=14,
            padding=ft.Padding.symmetric(horizontal=12, vertical=6),
        )
        if self.mode == "round":
            right = text(f"{self.asked} of {self.s['round_length']}", size=13, color=C.MUTED)
        elif q.offline:
            # No connection: this one came from the questions saved on the phone.
            right = ft.Row(
                spacing=4,
                tight=True,
                controls=[ft.Icon(ft.Icons.CLOUD_OFF_ROUNDED, size=14, color=C.MUTED),
                          text("Offline", size=13, color=C.MUTED)],
            )
        else:
            right = text("Endless", size=13, color=C.MUTED)
        return ft.Row(
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[left, tag, right],
        )

    def show_question(self):
        q = self.question
        controls = [self.top_bar()]
        if self.mode == "round":
            controls.append(
                ft.ProgressBar(
                    value=(self.asked - 1) / self.s["round_length"],
                    color=C.ACCENT,
                    bgcolor=C.ACCENT_SOFT,
                    bar_height=6,
                    border_radius=3,
                )
            )

        controls.append(card(text(q.text, size=21, weight=ft.FontWeight.W_600), padding=24))

        self.hint_area = ft.Column(controls=[])
        if q.hint:
            self.hint_area.controls = [
                quiet_button("Show a hint", self.reveal_hint, icon=ft.Icons.LIGHTBULB_OUTLINE)
            ]
        controls.append(self.hint_area)

        self.answer_tiles = []
        for answer in q.answers:
            tile = ft.Container(
                content=ft.Row(
                    controls=[text(answer, size=16, expand=True)],
                ),
                data=answer,
                bgcolor=C.CARD,
                border=ft.Border.all(1.5, C.LINE),
                border_radius=18,
                padding=ft.Padding.symmetric(horizontal=20, vertical=16),
                animate=ft.Animation(250, ft.AnimationCurve.EASE_OUT),
                ink=True,
                on_click=self.choose,
            )
            self.answer_tiles.append(tile)
        controls.append(ft.Column(spacing=10, controls=self.answer_tiles))

        self.after_area = ft.Column(spacing=14, controls=[])
        controls.append(self.after_area)
        self.show(*controls)

    def reveal_hint(self, e):
        self.hint_area.controls = [
            card(
                ft.Row(
                    vertical_alignment=ft.CrossAxisAlignment.START,
                    controls=[
                        ft.Icon(ft.Icons.LIGHTBULB_OUTLINE, color=C.ACCENT, size=20),
                        text(self.question.hint, size=14, color=C.MUTED, italic=True, expand=True),
                    ],
                ),
                padding=14,
                bgcolor=C.ACCENT_SOFT,
            )
        ]
        self.page.update()

    def choose(self, e):
        if self.answered:
            return
        self.answered = True
        q = self.question
        picked = e.control.data
        if picked == q.correct:
            self.score += 1

        for tile in self.answer_tiles:
            tile.on_click = None
            tile.ink = False
            label = tile.content.controls
            if tile.data == q.correct:
                tile.bgcolor = C.GOOD_SOFT
                tile.border = ft.Border.all(1.5, C.GOOD)
                label.append(ft.Icon(ft.Icons.CHECK_CIRCLE_ROUNDED, color=C.GOOD))
            elif tile.data == picked:
                tile.bgcolor = C.BAD_SOFT
                tile.border = ft.Border.all(1.5, C.BAD)
                label.append(ft.Icon(ft.Icons.CLOSE_ROUNDED, color=C.BAD))
            else:
                tile.opacity = 0.55

        if q.hint and self.hint_area.controls and isinstance(self.hint_area.controls[0], ft.TextButton):
            self.hint_area.controls = []

        last = self.mode == "round" and self.asked >= self.s["round_length"]
        next_button = primary_button("See how it went" if last else "Next question", self.next_question, expand=True)

        # The save button can be switched off in settings, to keep the screen roomier.
        self.after_area.controls = [self.star_button(q)] if self.s["save_button"] else []
        if q.explanation:
            self.after_area.controls.append(card(text(q.explanation, size=14, color=C.MUTED), padding=18))
        self.after_area.controls.append(ft.Row(controls=[next_button]))
        self.page.update()

    def star_button(self, q):
        """A quiet "Save this question" button with a star; tap again to let it go.

        It sits above the fun fact, well away from Next question, so it's hard to hit by mistake.
        """
        def look(saved):
            return (ft.Icons.STAR_ROUNDED if saved else ft.Icons.STAR_BORDER_ROUNDED,
                    "Saved" if saved else "Save this question")

        def toggle(e):
            if self.store.is_saved(q.id):
                self.store.unsave_question(q.id)
            else:
                self.store.save_question(q)
            button.icon, button.content.value = look(self.store.is_saved(q.id))
            self.page.update()

        icon, label = look(self.store.is_saved(q.id))
        button = quiet_button(label, toggle, icon=icon)
        return ft.Row(controls=[button])

    # ---- endings ----------------------------------------------------------------
    def show_results(self):
        total = self.asked
        self.show(
            ft.Container(height=40),
            card(
                ft.Column(
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=10,
                    controls=[
                        ft.Icon(ft.Icons.LOCAL_CAFE_ROUNDED, color=C.ACCENT, size=44),
                        text("Round finished", size=16, color=C.MUTED),
                        text(f"{self.score} of {total}", size=44, weight=ft.FontWeight.BOLD),
                    ],
                ),
                padding=30,
            ),
            ft.Row(controls=[primary_button("Another round", self.start, icon=ft.Icons.REPLAY_ROUNDED, expand=True)]),
            ft.Row(alignment=ft.MainAxisAlignment.CENTER, controls=[quiet_button("Back to settings", self.show_home)]),
        )

    def show_out_of_questions(self):
        partial_round = self.mode == "round" and self.asked > 0
        self.show(
            ft.Container(height=40),
            card(
                ft.Column(
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=10,
                    controls=[
                        ft.Icon(ft.Icons.AUTO_STORIES_ROUNDED, color=C.ACCENT, size=44),
                        text("You've seen them all!", size=22, weight=ft.FontWeight.BOLD),
                        text(
                            "There are no new questions left for these categories and this difficulty. "
                            "Try switching on more categories or another difficulty, "
                            "or forget your history to start fresh.",
                            size=14,
                            color=C.MUTED,
                            align=ft.TextAlign.CENTER,
                        ),
                        *(
                            [text(f"This round: {self.score} of {self.asked}", size=15, weight=ft.FontWeight.W_600)]
                            if partial_round
                            else []
                        ),
                    ],
                ),
                padding=28,
            ),
            ft.Row(controls=[primary_button("Back to settings", self.show_home, expand=True)]),
        )

    def show_error(self, message):
        self.show(
            ft.Container(height=40),
            card(
                ft.Column(
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=10,
                    controls=[
                        ft.Icon(ft.Icons.WIFI_OFF_ROUNDED, color=C.MUTED, size=40),
                        text("Hmm, a little hiccup", size=20, weight=ft.FontWeight.BOLD),
                        text(message, size=14, color=C.MUTED, align=ft.TextAlign.CENTER),
                    ],
                ),
                padding=28,
            ),
            ft.Row(controls=[primary_button("Try again", self.next_question, icon=ft.Icons.REFRESH_ROUNDED, expand=True)]),
            ft.Row(alignment=ft.MainAxisAlignment.CENTER, controls=[quiet_button("Back to settings", self.show_home)]),
        )


def main(page: ft.Page):
    CozyTrivia(page)


if __name__ == "__main__":
    ft.run(main)
