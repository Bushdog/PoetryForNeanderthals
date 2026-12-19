"""Colors, fonts and sizes shared by every screen."""

import tkinter as tk

#-- COLORS --#
BG = "#3b2f2a"
BAR_BG = "#2a211d"
FG = "#f4ead5"
MUTED = "#b8a993"
HIGHLIGHT = "#e0a526"
ROW_STRIPE = "#463a34"

CARD_BG = "#f4ead5"
CARD_FG = "#2b211b"
CARD_TAG = "#7a6a55"
CARD_DIVIDER = "#d8c9a8"
KEY_SLASH = "#b9a888"

GREEN = "#3f8f4f"
BLUE = "#2f6fb0"
RED = "#c0392b"
GRAY = "#7f8c8d"
BROWN = "#6b5544"

BONK_RED = "#f0604f"
COMBO_BLUE = "#8fc3f0"
GOT_IT_BOX = GREEN

RESULT_COLORS = {"easy": GREEN, "combo": BLUE, "bonk": RED, "pass": GRAY}

#-- FONTS --#
FONT_FAMILY = "Segoe UI"


def font(size: int, weight: str = "normal", crossed_out: bool = False) -> tuple:
    return (FONT_FAMILY, size, weight, "overstrike") if crossed_out else (FONT_FAMILY, size, weight)


#-- SIZES: pixel distances grow with the screen, the way point-size fonts already do --#
_scale = 1.0


def set_scale(root: tk.Tk) -> None:
    global _scale
    _scale = root.winfo_fpixels("1i") / 96


def px(distance: float) -> int:
    return round(distance * _scale)
