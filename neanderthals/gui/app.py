"""The game window. It owns the score bar and swaps the screen beneath it."""

import sqlite3
import tkinter as tk
from tkinter import messagebox

from neanderthals.game import Game
from neanderthals.gui.screens.final import FinalScreen
from neanderthals.gui.screens.ready import ReadyScreen
from neanderthals.gui.screens.setup import SetupScreen
from neanderthals.gui.screens.summary import SummaryScreen
from neanderthals.gui.screens.turn import TurnScreen
from neanderthals.gui.theme import BG, px
from neanderthals.gui.widgets import ScoreBar, Screen
from neanderthals.sound import Alarm


class App:
    def __init__(self, root: tk.Tk, conn: sqlite3.Connection, alarm: Alarm):
        self.root = root
        self.conn = conn
        self.game: Game | None = None
        self.screen: Screen | None = None
        self.alarm = alarm

        self.set_up_window()
        self.scorebar = ScoreBar(root)
        self.scorebar.pack(fill="x")
        self.body = tk.Frame(root, bg=BG)
        self.body.pack(fill="both", expand=True, padx=px(30), pady=px(20))

        self.show_setup()

    def set_up_window(self):
        self.root.title("Poetry for Neanderthals")
        self.root.configure(bg=BG)
        self.root.minsize(px(900), px(650))
        try:
            self.root.state("zoomed")
        except tk.TclError:
            self.root.geometry(f"{px(1200)}x{px(800)}")
        self.root.bind("<F11>", lambda e: self.toggle_full_screen())
        self.root.bind("<Key>", self.on_key)

    def toggle_full_screen(self):
        self.root.attributes("-fullscreen", not self.root.attributes("-fullscreen"))

    def on_key(self, event):
        if isinstance(event.widget, (tk.Entry, tk.Spinbox)):
            return
        action = self.screen.keys.get(event.keysym.lower()) or self.screen.keys.get(event.char.lower())
        if action:
            action()

    #-- SCREENS: setup -> ready -> turn -> summary -> ready ... -> final --#

    def show(self, screen_class, *args) -> Screen:
        if self.screen:
            self.screen.destroy()
        self.scorebar.show(self.game)
        self.screen = screen_class(self, *args)
        self.screen.pack(fill="both", expand=True)
        return self.screen

    def show_setup(self):
        self.game = None
        self.show(SetupScreen)

    def start_game(self, game: Game):
        self.game = game
        self.show_ready()

    def show_ready(self):
        self.show(ReadyScreen)

    def start_turn(self):
        self.show(TurnScreen).start()

    def show_summary(self, turn_no: int):
        self.show(SummaryScreen, turn_no)

    def show_final(self):
        self.show(FinalScreen)

    def confirm_end_game(self):
        if messagebox.askyesno("End game", "End the game now and see the final scores?"):
            self.game.finish()
            self.show_final()
