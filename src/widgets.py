"""Small building blocks shared by every screen, styled from the current colour theme."""

import flet as ft

from themes import C


def text(value, size=15, color=None, weight=None, align=None, italic=False, **kw):
    return ft.Text(value, size=size, color=color or C.INK, weight=weight, text_align=align, italic=italic, **kw)


def card(content, padding=20, bgcolor=None, **kw):
    return ft.Container(
        content=content,
        bgcolor=bgcolor or C.CARD,
        padding=padding,
        border_radius=22,
        border=ft.Border.all(1, C.LINE),
        **kw,
    )


def section_label(value):
    return text(value.upper(), size=12, color=C.MUTED, weight=ft.FontWeight.W_600)


def primary_button(label, on_click, icon=None, expand=False):
    return ft.Button(
        content=text(label, size=16, color="#FFFFFF", weight=ft.FontWeight.W_600),
        icon=icon,
        icon_color="#FFFFFF",
        bgcolor=C.ACCENT,
        on_click=on_click,
        height=52,
        expand=expand,
        style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=26), elevation=0),
    )


def quiet_button(label, on_click, icon=None):
    return ft.TextButton(
        content=text(label, size=14, color=C.ACCENT, weight=ft.FontWeight.W_600),
        icon=icon,
        icon_color=C.ACCENT,
        on_click=on_click,
    )


def segmented(options: dict, selected: str, on_change):
    return ft.SegmentedButton(
        segments=[ft.Segment(value=k, label=text(v, size=13)) for k, v in options.items()],
        selected=[selected],
        allow_multiple_selection=False,
        allow_empty_selection=False,
        show_selected_icon=False,
        on_change=on_change,
        style=ft.ButtonStyle(
            bgcolor={ft.ControlState.SELECTED: C.ACCENT_SOFT, ft.ControlState.DEFAULT: C.CARD},
            side=ft.BorderSide(1, C.LINE),
        ),
    )


def link_span(label, url):
    """A tappable link inside an ft.Text's spans."""
    return ft.TextSpan(
        label,
        url=url,
        style=ft.TextStyle(color=C.ACCENT, weight=ft.FontWeight.W_600, decoration=ft.TextDecoration.UNDERLINE),
    )
