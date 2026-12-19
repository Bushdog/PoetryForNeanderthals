"""The opening screen: team names, turn length, and start or resume a game."""

import tkinter as tk
from tkinter import messagebox

from PIL import Image, ImageTk

from neanderthals.game import Game, last_settings
from neanderthals.gui.theme import BG, BLUE, BROWN, GRAY, GREEN, font, px
from neanderthals.gui.widgets import Screen, big_title, button, label
from neanderthals.paths import BAT_IMAGE

MIN_SECONDS, MAX_SECONDS = 5, 600
BAT_ANGLE = 30
BAT_TILT_IN_IMAGE = 18.4


class SetupScreen(Screen):
    def __init__(self, app):
        super().__init__(app)
        teams, seconds = last_settings(app.conn)
        self.team_vars = [tk.StringVar(value=name) for name in teams]
        self.seconds_var = tk.StringVar(value=str(seconds))

        self.add_form()
        self.add_bat()

    #-- LAYOUT: title and form on the left, bat on the right --#

    def add_form(self):
        form = tk.Frame(self, bg=BG)
        form.place(relx=0.05, rely=0.5, anchor="w")

        big_title(form, ["Poetry for", "Neanderthals"], 72).pack(anchor="w", pady=(0, px(80)))

        label(form, "Teams", 18, weight="bold").pack(anchor="w")
        self.team_rows = tk.Frame(form, bg=BG)
        self.team_rows.pack(fill="x")
        self.show_team_rows()
        add_team = button(form, "+ Add team", BROWN, self.add_team, size=13, padx=px(12), pady=px(4))
        add_team.pack(anchor="w", pady=(px(6), px(20)))

        seconds_row = tk.Frame(form, bg=BG)
        seconds_row.pack(anchor="w", pady=(0, px(28)))
        label(seconds_row, "Seconds per turn", 18, weight="bold").pack(side="left")
        tk.Spinbox(
            seconds_row, from_=MIN_SECONDS, to=MAX_SECONDS, increment=5, textvariable=self.seconds_var,
            width=5, font=font(18), justify="center",
        ).pack(side="left", padx=px(12))

        button(form, "Start game", GREEN, self.start_game, size=24).pack(fill="x")
        self.add_resume_button(form)

    def add_resume_button(self, form):
        unfinished = Game.unfinished(self.app.conn)
        if unfinished is None:
            return
        scores = unfinished.scores()
        score_line = "  vs  ".join(f"{team} {scores[team]}" for team in unfinished.teams)
        resume = button(
            form, f"Resume last game:  {score_line}", BLUE,
            lambda: self.app.start_game(unfinished), size=14, pady=px(8),
        )
        resume.pack(fill="x", pady=(px(10), 0))

    def add_bat(self):
        bat = load_bat()
        if bat is None:
            return
        holder = tk.Label(self, bg=BG)
        holder.place(relx=0.46, rely=0, relwidth=0.46, relheight=1)

        def fit_to_holder(event):
            if event.width < 10 or event.height < 10:
                return
            scale = min(event.width * 0.9 / bat.width, event.height * 0.85 / bat.height)
            size = (max(1, round(bat.width * scale)), max(1, round(bat.height * scale)))
            holder.image = ImageTk.PhotoImage(bat.resize(size, Image.Resampling.LANCZOS))
            holder.configure(image=holder.image)

        holder.bind("<Configure>", fit_to_holder)

    #-- TEAMS: add, remove and rename --#

    def show_team_rows(self):
        for row in self.team_rows.winfo_children():
            row.destroy()
        for i, team_var in enumerate(self.team_vars):
            row = tk.Frame(self.team_rows, bg=BG)
            row.pack(fill="x", pady=px(3))
            tk.Entry(row, textvariable=team_var, font=font(18), width=22).pack(side="left")
            if len(self.team_vars) > 2:
                remove = button(row, "✕", GRAY, lambda i=i: self.remove_team(i), size=12, padx=px(10), pady=px(2))
                remove.pack(side="left", padx=px(8))

    def add_team(self):
        self.team_vars.append(tk.StringVar(value=f"Team {len(self.team_vars) + 1}"))
        self.show_team_rows()

    def remove_team(self, index):
        del self.team_vars[index]
        self.show_team_rows()

    #-- START: check the form and begin --#

    def start_game(self):
        teams = [team_var.get().strip() for team_var in self.team_vars]
        if not all(teams):
            return messagebox.showwarning("Teams", "Every team needs a name.")
        if len({team.lower() for team in teams}) != len(teams):
            return messagebox.showwarning("Teams", "Two teams have the same name.")

        seconds = self.seconds_var.get()
        if not seconds.isdigit() or not MIN_SECONDS <= int(seconds) <= MAX_SECONDS:
            return messagebox.showwarning(
                "Turn length", f"Seconds per turn should be a number from {MIN_SECONDS} to {MAX_SECONDS}."
            )

        self.app.start_game(Game.new(self.app.conn, teams, int(seconds)))


def load_bat() -> Image.Image | None:
    try:
        bat = Image.open(BAT_IMAGE).convert("RGBA")
    except OSError:
        return None
    bat = bat.rotate(BAT_ANGLE - BAT_TILT_IN_IMAGE, resample=Image.Resampling.BICUBIC, expand=True)
    return bat.crop(bat.getchannel("A").getbbox())  # trims the empty corners that rotating adds
