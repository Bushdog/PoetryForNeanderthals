"""Game over: the winner, and every card each team played."""

import tkinter as tk

from neanderthals.game import POINTS, result_as_shown
from neanderthals.gui.theme import BG, BONK_RED, BROWN, COMBO_BLUE, FG, GREEN, HIGHLIGHT, MUTED, ROW_STRIPE, font, px
from neanderthals.gui.widgets import Screen, ScrollFrame, button, label

POINT_COLORS = {1: FG, 3: COMBO_BLUE, 0: MUTED}


class FinalScreen(Screen):
    def __init__(self, app):
        super().__init__(app)
        app.scorebar.show(self.game, highlight=False)

        winners = self.game.winners()
        heading = f"WINNER: {winners[0]}" if len(winners) == 1 else "TIE: " + " & ".join(winners)
        label(self, heading, 54, HIGHLIGHT, weight="bold").pack(pady=(0, px(24)))

        self.add_buttons()
        self.add_team_columns()

    def add_buttons(self):
        controls = tk.Frame(self, bg=BG)
        controls.pack(side="bottom", fill="x", pady=(px(16), 0))
        button(controls, "New game", GREEN, self.app.show_setup, size=22).pack(side="left", expand=True, fill="x")
        button(controls, "Quit", BROWN, self.app.root.destroy, size=16).pack(side="right", padx=(px(10), 0))

    def add_team_columns(self):
        scroll = ScrollFrame(self)
        scroll.pack(fill="both", expand=True)
        scores = self.game.scores()
        plays = self.game.plays()

        for column_no, team in enumerate(self.game.teams):
            scroll.inner.columnconfigure(column_no, weight=1, uniform="teams")
            column = tk.Frame(scroll.inner, bg=BG)
            column.grid(row=0, column=column_no, sticky="new", padx=px(20))
            label(column, f"{team}  ({scores[team]})", 34, HIGHLIGHT, weight="bold").pack(anchor="w", pady=(0, px(10)))

            team_plays = [play for play in plays if play["team"] == team]
            if not team_plays:
                label(column, "No cards", 22, MUTED).pack(anchor="w")
            for i, play in enumerate(team_plays):
                add_play_row(column, play, row_bg=ROW_STRIPE if i % 2 else BG)


def add_play_row(column: tk.Frame, play, row_bg: str):
    """'+3  Daily Grind', with bonks crossed out in red and passes marked '(pass)'."""
    result = result_as_shown(play["result"])
    points = POINTS[result]
    word = play["three_point"] if result == "combo" else play["one_point"]

    if result == "bonk":
        color, word_font = BONK_RED, font(22, crossed_out=True)
    else:
        color, word_font = POINT_COLORS[points], font(22)
    if result == "pass":
        word += "  (pass)"

    row = tk.Frame(column, bg=row_bg)
    row.pack(fill="x")
    label(row, f"{points:+d}", 22, color, row_bg, width=3, anchor="w").pack(side="left", padx=(px(10), 0), pady=px(4))
    tk.Label(row, text=word, font=word_font, fg=color, bg=row_bg).pack(side="left", padx=(px(12), 0))
