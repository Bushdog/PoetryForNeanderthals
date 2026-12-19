"""The turn itself: the clock, the card, and the scoring buttons."""

import math
import time
import tkinter as tk
from tkinter import messagebox

from neanderthals.game import Card
from neanderthals.gui.theme import (
    BG, BROWN, CARD_BG, CARD_DIVIDER, CARD_FG, CARD_TAG, FG, GREEN, MUTED, RED, RESULT_COLORS, px,
)
from neanderthals.gui.widgets import Screen, button, label

SCORE_KEYS = {
    "1": "easy", "left": "easy",
    "3": "combo", "right": "combo",
    "b": "bonk", "down": "bonk",
    "p": "pass", "up": "pass",
}
SCORE_BUTTONS = [
    ("+1  Easy\n←  /  1", "easy"),
    ("+3  Combo\n→  /  3", "combo"),
    ("−1  Bonk!\n↓  /  B", "bonk"),
    ("Pass\n↑  /  P", "pass"),
]

TICK_MS = 50
FLASH_MS = 160
LOW_TIME_SECONDS = 10
ALARM_HEAD_START = 0.25  # seconds before zero, so the alarm lands right at 0:00
AFTER_ALARM_MS = 100


class TurnScreen(Screen):
    def __init__(self, app):
        super().__init__(app)
        self.clock = TurnClock(self.game.turn_seconds)
        self.card: Card | None = None
        self.card_shown_at = 0.0
        self.alarm_started_at: float | None = None
        self.tick_job = None
        self.flash_job = None

        self.keys = {key: lambda result=result: self.score(result) for key, result in SCORE_KEYS.items()}
        self.keys["space"] = self.toggle_pause

        self.add_clock()
        self.add_card()
        self.add_score_buttons()
        self.add_pause_button()

    def start(self):
        self.update_tally()
        self.next_card()
        if self.card:
            self.tick()

    def destroy(self):
        for job in (self.tick_job, self.flash_job):
            if job:
                self.after_cancel(job)
        super().destroy()

    #-- LAYOUT: clock on top, card in the middle, buttons below --#

    def add_clock(self):
        top = tk.Frame(self, bg=BG)
        top.pack()
        self.timer_label = label(top, "", 110, weight="bold")
        self.timer_label.pack(side="left")
        self.tally_label = label(top, "", 30, FG, justify="left")
        self.tally_label.pack(side="left", padx=(px(50), 0))

    def add_card(self):
        self.card_frame = tk.Frame(self, bg=CARD_BG)
        self.card_frame.pack(fill="both", expand=True, pady=px(16))

        self.one_tag = label(self.card_frame, "1 POINT", 16, CARD_TAG, CARD_BG, "bold")
        self.one_tag.pack(pady=(px(24), 0))
        self.one_label = label(self.card_frame, "", 56, CARD_FG, CARD_BG, "bold")
        self.one_label.pack()

        tk.Frame(self.card_frame, bg=CARD_DIVIDER, height=px(3)).pack(fill="x", padx=px(80), pady=px(18))

        self.three_tag = label(self.card_frame, "3 POINTS", 16, CARD_TAG, CARD_BG, "bold")
        self.three_tag.pack()
        self.three_label = label(self.card_frame, "", 56, CARD_FG, CARD_BG, "bold")
        self.three_label.pack(pady=(0, px(24)))

        def wrap_long_words(event):
            for word_label in (self.one_label, self.three_label):
                word_label.configure(wraplength=max(px(200), event.width - px(60)))

        self.card_frame.bind("<Configure>", wrap_long_words)

    def add_score_buttons(self):
        buttons = tk.Frame(self, bg=BG)
        buttons.pack(fill="x")
        for column, (text, result) in enumerate(SCORE_BUTTONS):
            buttons.columnconfigure(column, weight=1, uniform="score_buttons")
            score_button = button(buttons, text, RESULT_COLORS[result], lambda r=result: self.score(r), size=22, pady=px(16))
            score_button.grid(row=0, column=column, sticky="nsew", padx=px(6))

    def add_pause_button(self):
        bottom = tk.Frame(self, bg=BG)
        bottom.pack(fill="x", pady=(px(14), 0))
        self.pause_button = button(bottom, "Pause (Space)", BROWN, self.toggle_pause, size=13, padx=px(14), pady=px(6))
        self.pause_button.pack(side="right")

    #-- CARDS: deal, show and score --#

    def next_card(self):
        self.card = self.game.draw_card()
        if self.card is None:
            messagebox.showinfo("Out of cards", "Every card has been played this game!")
            self.time_up(with_alarm=False)
            return
        self.card_shown_at = self.clock.remaining
        self.show_card()

    def show_card(self):
        self.one_label.configure(text=self.card.one_point)
        self.three_label.configure(text=self.card.three_point)

    def score(self, result: str):
        if self.clock.paused or self.card is None:
            return
        self.game.record(self.card, result, seconds=self.clock.seconds_since(self.card_shown_at))
        self.app.scorebar.show(self.game)
        self.update_tally()
        self.flash(RESULT_COLORS[result])
        self.next_card()

    def update_tally(self):
        points, cards = self.game.turn_tally(self.game.turn_no)
        self.tally_label.configure(text=f"Points: {points}\nCards: {cards}")

    def flash(self, color: str):
        """Turns the card the pressed button's color for a moment, so the poet knows the press landed."""
        normal_text_colors = {
            self.one_tag: CARD_TAG, self.three_tag: CARD_TAG,
            self.one_label: CARD_FG, self.three_label: CARD_FG,
        }
        for widget in (self.card_frame, *normal_text_colors):
            widget.configure(bg=color)
        for text in normal_text_colors:
            text.configure(fg="white")

        def back_to_normal():
            self.flash_job = None
            for widget in (self.card_frame, *normal_text_colors):
                widget.configure(bg=CARD_BG)
            for text, text_color in normal_text_colors.items():
                text.configure(fg=text_color)

        if self.flash_job:
            self.after_cancel(self.flash_job)
        self.flash_job = self.after(FLASH_MS, back_to_normal)

    #-- CLOCK: pause, tick, and time's up --#

    def toggle_pause(self):
        if self.card is None:
            return
        self.clock.toggle_pause()
        if self.clock.paused:
            self.one_label.configure(text="Paused")
            self.three_label.configure(text="Press Space to keep going")
            self.pause_button.configure(text="Resume (Space)", bg=GREEN, activebackground=GREEN)
        else:
            self.show_card()
            self.pause_button.configure(text="Pause (Space)", bg=BROWN, activebackground=BROWN)

    def tick(self):
        self.clock.update()
        if self.clock.remaining <= ALARM_HEAD_START and not self.clock.paused:
            self.sound_alarm()
        if self.clock.remaining <= 0:
            self.time_up()
            return

        if self.clock.paused:
            color = MUTED
        elif self.clock.whole_seconds_left <= LOW_TIME_SECONDS:
            color = RED
        else:
            color = FG
        self.timer_label.configure(text=self.clock.display(), fg=color)
        self.tick_job = self.after(TICK_MS, self.tick)

    def sound_alarm(self):
        if self.alarm_started_at is None:
            self.alarm_started_at = time.monotonic()
            self.app.alarm.play()

    def time_up(self, with_alarm: bool = True):
        """Stops the turn, then holds the screen at a red 0:00 until the alarm is done."""
        if self.tick_job:
            self.after_cancel(self.tick_job)
            self.tick_job = None

        finished_turn = self.game.turn_no
        if self.card:
            self.game.record(self.card, "out_of_time", seconds=self.clock.seconds_since(self.card_shown_at))
            self.card = None
        self.game.end_turn()

        if not with_alarm:
            self.app.show_summary(finished_turn)
            return

        self.sound_alarm()
        self.keys = {}
        self.timer_label.configure(text="0:00", fg=RED)
        alarm_left = self.alarm_started_at + self.app.alarm.seconds - time.monotonic()
        self.tick_job = self.after(
            max(0, int(alarm_left * 1000)) + AFTER_ALARM_MS, lambda: self.app.show_summary(finished_turn)
        )


class TurnClock:
    """Counts a turn down to zero. Time spent paused doesn't count."""

    def __init__(self, seconds: float):
        self.remaining = float(seconds)
        self.paused = False
        self.last_update = time.monotonic()

    def update(self) -> None:
        now = time.monotonic()
        if not self.paused:
            self.remaining -= now - self.last_update
        self.last_update = now

    def toggle_pause(self) -> None:
        self.update()
        self.paused = not self.paused

    def seconds_since(self, earlier_remaining: float) -> float:
        self.update()
        return earlier_remaining - max(self.remaining, 0)

    @property
    def whole_seconds_left(self) -> int:
        return math.ceil(self.remaining)

    def display(self) -> str:
        seconds = self.whole_seconds_left
        return f"{seconds // 60}:{seconds % 60:02d}"
