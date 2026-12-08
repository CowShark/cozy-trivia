"""Colour themes for Cozy Trivia, and the palette the UI reads from.

Each scheme has its own right/wrong colours (GOOD, BAD and their soft tile
backgrounds) so the answer highlights sit well with the rest of the scheme.
"""

THEMES = {
    "oatmeal": dict(
        name="Oatmeal", dark=False, BG="#F7EFE3", CARD="#FFFBF4", INK="#4A3B30", MUTED="#8C7A6B",
        ACCENT="#C47A55", ACCENT_SOFT="#F1DCCB", LINE="#E6D7C6",
        GOOD="#7FA47A", GOOD_SOFT="#DCEBD6", BAD="#C98A85", BAD_SOFT="#F3DAD6",
    ),
    "sage": dict(
        name="Sage", dark=False, BG="#EEF1E8", CARD="#FAFBF6", INK="#3A4236", MUTED="#7C8576",
        ACCENT="#6F9467", ACCENT_SOFT="#DCE8D6", LINE="#DCE2D3",
        GOOD="#4E9A72", GOOD_SOFT="#D3EADB", BAD="#C27C70", BAD_SOFT="#F2DCD5",
    ),
    "harbor": dict(
        name="Harbor", dark=False, BG="#EAF0F4", CARD="#F8FBFD", INK="#2F3E4A", MUTED="#73838F",
        ACCENT="#5B86A8", ACCENT_SOFT="#D6E4EF", LINE="#D8E2EA",
        GOOD="#4F9C87", GOOD_SOFT="#D3EBE3", BAD="#C47A86", BAD_SOFT="#F4DCE0",
    ),
    "lavender": dict(
        name="Lavender", dark=False, BG="#F2EEF5", CARD="#FCFAFD", INK="#3F3548", MUTED="#857A8F",
        ACCENT="#9478B0", ACCENT_SOFT="#E6DCEF", LINE="#E2D9EA",
        GOOD="#5E9E84", GOOD_SOFT="#D8ECE3", BAD="#C0738F", BAD_SOFT="#F3DAE3",
    ),
    "rose": dict(
        name="Rose", dark=False, BG="#F6EDEE", CARD="#FDF9F9", INK="#4A3539", MUTED="#8F7A7E",
        ACCENT="#B86B77", ACCENT_SOFT="#F0DADD", LINE="#E8D8DA",
        GOOD="#5F9A78", GOOD_SOFT="#D7EBDF", BAD="#B4554B", BAD_SOFT="#F5D5CF",
    ),
    "honey": dict(
        name="Honey", dark=False, BG="#F6F0DF", CARD="#FFFCF2", INK="#45391F", MUTED="#8A7D60",
        ACCENT="#A87A22", ACCENT_SOFT="#F0E2C0", LINE="#E7DCC0",
        GOOD="#6A9850", GOOD_SOFT="#DDEBCE", BAD="#BF6B55", BAD_SOFT="#F4D9CE",
    ),
    "evening": dict(
        name="Evening", dark=True, BG="#221B16", CARD="#2D241E", INK="#F1E6DA", MUTED="#B3A291",
        ACCENT="#C9805A", ACCENT_SOFT="#4A3428", LINE="#42362D",
        GOOD="#A8BF84", GOOD_SOFT="#353A24", BAD="#E39A86", BAD_SOFT="#4D2C24",
    ),
    "midnight": dict(
        name="Midnight", dark=True, BG="#171D26", CARD="#202834", INK="#E3E9F0", MUTED="#9AA6B4",
        ACCENT="#5F88B5", ACCENT_SOFT="#2B3A4D", LINE="#313C4A",
        GOOD="#6CC4B2", GOOD_SOFT="#1C3A3D", BAD="#E58FA5", BAD_SOFT="#41283A",
    ),
}


class Palette:
    """The colours in use right now; swapped in place when the theme changes."""

    def apply(self, key):
        self.key = key if key in THEMES else "oatmeal"
        self.__dict__.update(THEMES[self.key])


C = Palette()
C.apply("oatmeal")
