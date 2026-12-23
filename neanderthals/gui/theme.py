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
    size = text_size(size)
    return (FONT_FAMILY, size, weight, "overstrike") if crossed_out else (FONT_FAMILY, size, weight)


def text_size(points: float) -> int:
    return max(1, round(points * _fit))


#-- SIZES --#
# Every size below is laid out for a screen with at least DESIGN_WIDTH x DESIGN_HEIGHT of room,
# counted in 96-dpi pixels (the size Windows reports with display scaling taken out).
# On a smaller screen everything (fonts, gaps, buttons) shrinks by the same factor so it all fits.
DESIGN_WIDTH = 1300
DESIGN_HEIGHT = 1000

_fit = 1.0    # shrinks the whole layout to fit a small screen; never above 1
_scale = 1.0  # screen pixels per design pixel: display scaling times _fit


def set_scale(root: tk.Tk) -> None:
    global _fit, _scale
    dpi_scale = root.winfo_fpixels("1i") / 96
    width, height = usable_screen_size(root)
    _fit = min(1.0, width / dpi_scale / DESIGN_WIDTH, height / dpi_scale / DESIGN_HEIGHT)
    _scale = dpi_scale * _fit


def usable_screen_size(root: tk.Tk) -> tuple[int, int]:
    """The screen in pixels, less the taskbar on Windows."""
    try:
        import ctypes
        from ctypes import wintypes
        area = wintypes.RECT()
        ctypes.windll.user32.SystemParametersInfoW(0x30, 0, ctypes.byref(area), 0)  # 0x30 = SPI_GETWORKAREA
        return area.right - area.left, area.bottom - area.top
    except (ImportError, AttributeError, OSError):
        return root.winfo_screenwidth(), root.winfo_screenheight()


def px(distance: float) -> int:
    return round(distance * _scale)
