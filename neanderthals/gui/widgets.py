"""Building blocks shared by the screens."""

import tkinter as tk
import tkinter.font as tkfont
from typing import TYPE_CHECKING, Callable

from neanderthals.game import Game
from neanderthals.gui.theme import BAR_BG, BG, CARD_FG, FG, FONT_FAMILY, HIGHLIGHT, font, px, text_size

if TYPE_CHECKING:
    from neanderthals.gui.app import App


#-- BASICS: buttons, labels and the big title --#

def button(parent, text, color, command, size=20, padx=None, pady=None) -> tk.Button:
    return tk.Button(
        parent, text=text, command=command, font=font(size, "bold"),
        bg=color, fg="white", activebackground=color, activeforeground="white",
        relief="flat", bd=0, cursor="hand2", takefocus=0,
        padx=px(24) if padx is None else padx,
        pady=px(12) if pady is None else pady,
    )


def label(parent, text="", size=18, fg=FG, bg=BG, weight="normal", **options) -> tk.Label:
    return tk.Label(parent, text=text, font=font(size, weight), fg=fg, bg=bg, **options)


def big_title(parent, lines: list[str], size: int, line_spacing: float = 0.8) -> tk.Canvas:
    """Bold lines of text packed closer together than a Label allows."""
    title_font = tkfont.Font(family=FONT_FAMILY, size=text_size(size), weight="bold")
    line_height = round(title_font.metrics("linespace") * line_spacing)

    canvas = tk.Canvas(parent, bg=BG, highlightthickness=0, bd=0)
    for i, line in enumerate(lines):
        canvas.create_text(0, i * line_height, text=line, font=title_font, fill=FG, anchor="nw")
    _, _, width, height = canvas.bbox("all")
    canvas.configure(width=width, height=height)
    canvas.title_font = title_font  # tkinter forgets fonts nothing in Python holds on to
    return canvas


#-- SCREEN: what every screen of the game starts from --#

class Screen(tk.Frame):
    """One full screen of the game. `keys` maps a key name (like "space" or "b") to what it does."""

    def __init__(self, app: "App"):
        super().__init__(app.body, bg=BG)
        self.app = app
        self.game = app.game
        self.keys: dict[str, Callable] = {}


#-- SCORE BAR: team scores across the top of the window --#

class ScoreBar(tk.Frame):
    """Half the teams on the left, the rest on the right, the round in the middle."""

    def __init__(self, parent):
        super().__init__(parent, bg=BAR_BG)

    def show(self, game: Game | None, turn_no: int | None = None, highlight: bool = True) -> None:
        for widget in self.winfo_children():
            widget.destroy()
        if game is None:
            return

        turn_no = game.turn_no if turn_no is None else turn_no
        scores = game.scores()
        left = tk.Frame(self, bg=BAR_BG)
        left.pack(side="left")
        right = tk.Frame(self, bg=BAR_BG)
        right.pack(side="right")
        left_count = (len(game.teams) + 1) // 2

        for i, team in enumerate(game.teams):
            is_up = highlight and team == game.team_for_turn(turn_no)
            tk.Label(
                left if i < left_count else right,
                text=f"{team}   {scores[team]}",
                font=font(30, "bold" if is_up else "normal"),
                bg=HIGHLIGHT if is_up else BAR_BG,
                fg=CARD_FG if is_up else FG,
                padx=px(30), pady=px(12),
            ).pack(side="left")

        round_label = label(self, f"Round {game.round_for_turn(turn_no)}", 30, FG, BAR_BG, "bold")
        round_label.place(relx=0.5, rely=0.5, anchor="center")


#-- SCROLLING: a list that scrolls with the mouse wheel --#

class ScrollFrame(tk.Frame):
    """Put widgets in .inner; they scroll with the mouse wheel."""

    def __init__(self, parent):
        super().__init__(parent, bg=BG)
        self.canvas = tk.Canvas(self, bg=BG, highlightthickness=0)
        scrollbar = tk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.inner = tk.Frame(self.canvas, bg=BG)

        inner_window = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.inner.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(inner_window, width=e.width))
        self.canvas.configure(yscrollcommand=scrollbar.set)

        self.canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self.bind("<Enter>", lambda e: self.bind_all("<MouseWheel>", self.on_mouse_wheel))
        self.bind("<Leave>", lambda e: self.unbind_all("<MouseWheel>"))
        self.bind("<Destroy>", lambda e: self.unbind_all("<MouseWheel>"))

    def on_mouse_wheel(self, event):
        try:
            self.canvas.yview_scroll(int(-event.delta / 120), "units")
        except tk.TclError:
            pass
