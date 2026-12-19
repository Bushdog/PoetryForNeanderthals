"""Between turns: which team is up, and a reminder of the scoring keys."""

import tkinter as tk

from neanderthals.gui.theme import BG, BLUE, BROWN, CARD_BG, CARD_FG, GRAY, GREEN, HIGHLIGHT, KEY_SLASH, RED, px
from neanderthals.gui.widgets import Screen, button, label

KEY_GUIDE = [
    ("EASY!", GREEN, "←", "1"),
    ("COMBO!", BLUE, "→", "3"),
    ("OOPS!", RED, "↓", "B"),
    ("PASS!", GRAY, "↑", "P"),
]


class ReadyScreen(Screen):
    def __init__(self, app):
        super().__init__(app)
        self.keys = {"space": app.start_turn, "return": app.start_turn}

        key_guide(self).place(relx=0.03, rely=0.5, anchor="w")

        center = tk.Frame(self, bg=BG)
        center.place(relx=0.66, rely=0.45, anchor="center")
        label(center, self.game.current_team, 80, HIGHLIGHT, weight="bold").pack(pady=(0, px(30)))
        button(center, "Start turn", GREEN, app.start_turn, size=30, padx=px(60), pady=px(18)).pack()
        end_game = button(center, "End game", BROWN, app.confirm_end_game, size=13, padx=px(14), pady=px(6))
        end_game.pack(pady=(px(30), 0))


def key_guide(parent) -> tk.Frame:
    card = tk.Frame(parent, bg=CARD_BG, padx=px(44), pady=px(30))
    for row, (word, color, arrow, letter) in enumerate(KEY_GUIDE):
        label(card, word, 30, color, CARD_BG, "bold").grid(row=row, column=0, sticky="w", padx=(0, px(50)), pady=px(4))
        label(card, arrow, 32, CARD_FG, CARD_BG, "bold").grid(row=row, column=1)
        label(card, "/", 44, KEY_SLASH, CARD_BG).grid(row=row, column=2, padx=px(14))
        label(card, letter, 30, CARD_FG, CARD_BG, "bold").grid(row=row, column=3)
    return card
