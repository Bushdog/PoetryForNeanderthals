"""End of a turn: every card from the turn, with a menu on each row to fix a wrong button press."""

import tkinter as tk

from neanderthals.game import result_as_shown
from neanderthals.gui.theme import (
    BAR_BG, BG, BONK_RED, BROWN, CARD_BG, FG, GOT_IT_BOX, GREEN, HIGHLIGHT, MUTED, ROW_STRIPE, font, px,
)
from neanderthals.gui.widgets import Screen, ScrollFrame, button, label

RESULT_CHOICES = {
    "easy": "+1  Easy",
    "combo": "+3  Combo",
    "bonk": "−1  Bonk",
    "pass": "0  Pass",
}
HEADINGS = ["Easy (+1)", "Combo (+3)", "Result:"]


class SummaryScreen(Screen):
    def __init__(self, app, turn_no: int):
        super().__init__(app)
        self.turn_no = turn_no
        self.keys = {"space": app.show_ready, "return": app.show_ready}

        self.add_heading()
        self.add_buttons()
        self.add_card_table()
        self.refresh_totals()

    #-- LAYOUT: heading, the list of cards, buttons along the bottom --#

    def add_heading(self):
        top = tk.Frame(self, bg=BG)
        top.pack(fill="x", pady=(0, px(20)))
        label(top, "Time's Up!!", 60, HIGHLIGHT, weight="bold").pack()
        self.tally_label = label(top, "", 30, FG, justify="left")
        self.tally_label.place(relx=1.0, rely=0.5, anchor="e")

    def add_buttons(self):
        controls = tk.Frame(self, bg=BG)
        controls.pack(side="bottom", fill="x", pady=(px(16), 0))
        looking_good = button(controls, "Looking Good!", GREEN, self.app.show_ready, size=22)
        looking_good.pack(side="left", expand=True, fill="x", padx=(0, px(10)))
        button(controls, "End game", BROWN, self.app.confirm_end_game, size=16).pack(side="right")

    def add_card_table(self):
        scroll = ScrollFrame(self)
        scroll.pack(fill="both", expand=True)
        table = scroll.inner
        table.columnconfigure(0, weight=1)
        table.columnconfigure(1, weight=2)

        tk.Frame(table, bg=BAR_BG).grid(row=0, column=0, columnspan=3, sticky="nsew")
        for column, heading in enumerate(HEADINGS):
            padx = (px(10), px(20)) if column == 2 else (px(15), 0)
            label(table, heading, 22, FG, BAR_BG, "bold").grid(row=0, column=column, sticky="w", padx=padx, pady=px(10))

        plays = self.game.plays(self.turn_no)
        if not plays:
            label(table, "No cards this turn.", 22, MUTED).grid(row=1, column=0, sticky="w")
        for i, play in enumerate(plays):
            self.add_card_row(table, row=i + 1, play=play, row_bg=ROW_STRIPE if i % 2 else BG)

    def add_card_row(self, table, row: int, play, row_bg: str):
        tk.Frame(table, bg=row_bg).grid(row=row, column=0, columnspan=3, sticky="nsew")
        one_point, three_point = (
            label(table, word, 22, highlightthickness=px(3), padx=px(12), pady=px(2))
            for word in (play["one_point"], play["three_point"])
        )
        one_point.grid(row=row, column=0, sticky="w", pady=px(5))
        three_point.grid(row=row, column=1, sticky="w", pady=px(5))
        style_words(one_point, three_point, result_as_shown(play["result"]), row_bg)

        def on_change(choice: str):
            result = next(key for key, text in RESULT_CHOICES.items() if text == choice)
            style_words(one_point, three_point, result, row_bg)
            if result == "pass" and play["result"] == "out_of_time":
                result = "out_of_time"
            self.game.change_result(play["id"], result)
            self.refresh_totals()

        chosen = tk.StringVar(value=RESULT_CHOICES[result_as_shown(play["result"])])
        menu = tk.OptionMenu(table, chosen, *RESULT_CHOICES.values(), command=on_change)
        menu.configure(font=font(16), width=24, takefocus=0, bg=CARD_BG, highlightthickness=0)
        menu["menu"].configure(font=font(16))
        menu.grid(row=row, column=2, sticky="w", padx=(px(10), px(20)), pady=px(5))

    #-- TOTALS: this turn's points and cards, and the score bar --#

    def refresh_totals(self):
        points, cards = self.game.turn_tally(self.turn_no)
        self.tally_label.configure(text=f"Points: {points}\nCards: {cards}")
        self.app.scorebar.show(self.game, turn_no=self.turn_no)


def style_words(one_point: tk.Label, three_point: tk.Label, result: str, row_bg: str):
    """Solid green behind the word they got, bonks crossed out in red, passes left plain."""
    for word, got_it in ((one_point, result == "easy"), (three_point, result == "combo")):
        if result == "bonk":
            word.configure(font=font(22, crossed_out=True), fg=BONK_RED, bg=row_bg)
            fill = row_bg
        else:
            fill = GOT_IT_BOX if got_it else row_bg
            word.configure(font=font(22), fg="white" if got_it else FG, bg=fill)
        word.configure(highlightbackground=fill, highlightcolor=fill)
