"""Poetry for Neanderthals: a desktop scorekeeper and card dealer for family game night.

    uv run main.py

The clue giver ("poet") sits at the screen; the guessers can't see it.
Keys during a turn: 1 or Left = easy word (+1), 3 or Right = combo (+3),
B or Down = bonk (-1), P or Up = pass (0), Space = pause. F11 toggles full screen.
"""

import io
import math
import sys
import threading
import time
import tkinter as tk
import tkinter.font as tkfont
import wave
from pathlib import Path
from tkinter import messagebox

from PIL import Image, ImageTk

import game_db
from game_db import POINTS, Card, Game

# --- look and feel ------------------------------------------------------------

FONT = "Segoe UI"
BG = "#3b2f2a"          # cave-stone brown
BAR_BG = "#2a211d"
FG = "#f4ead5"
MUTED = "#b8a993"
CARD_BG = "#f4ead5"
CARD_FG = "#2b211b"
HIGHLIGHT = "#e0a526"
ROW_STRIPE = "#463a34"  # every other row on the end-of-turn list
WORD_BOX = "#3f8f4f"    # solid green behind the word a team got (same green as the Easy button)

BAT_IMAGE = Path(__file__).with_name("bonk-bat.png")
BAT_ANGLE = 30    # degrees the bat tilts up from horizontal on the opening screen


def load_bat() -> Image.Image | None:
    """The bat, turned to BAT_ANGLE and trimmed to its edges. (The picture itself tilts about 18°.)"""
    try:
        bat = Image.open(BAT_IMAGE).convert("RGBA")
    except OSError:
        return None
    bat = bat.rotate(BAT_ANGLE - 18.4, resample=Image.Resampling.BICUBIC, expand=True)
    return bat.crop(bat.getchannel("A").getbbox())

GREEN, BLUE, RED, GRAY, BROWN = "#3f8f4f", "#2f6fb0", "#c0392b", "#7f8c8d", "#6b5544"
BONK_RED = "#f0604f"    # brighter red that reads on the dark background

RESULT_COLORS = {"easy": GREEN, "combo": BLUE, "bonk": RED, "pass": GRAY}
TAG_FG = "#7a6a55"   # the small "1 POINT" / "3 POINTS" labels
FLASH_MS = 160   # how long the card flashes the pressed button's color

RESULT_LABELS = {
    "easy": "+1  Easy",
    "combo": "+3  Combo",
    "bonk": "−1  Bonk",
    "pass": "0  Pass",
}


def shown_result(result: str) -> str:
    """The card the clock ran out on is saved as "out_of_time" but shown as a pass."""
    return "pass" if result == "out_of_time" else result


SCALE = 1.0  # screen pixels per 1/96 inch; set in main() for high-DPI screens


def px(n: float) -> int:
    """Pixel distances scale with the screen, the way point-size fonts already do."""
    return round(n * SCALE)


def font(size: int, weight: str = "normal"):
    return (FONT, size, weight)


def button(parent, text, color, command, size=20, padx=None, pady=None):
    return tk.Button(
        parent, text=text, command=command, bg=color, fg="white",
        activebackground=color, activeforeground="white", font=font(size, "bold"),
        relief="flat", bd=0, padx=px(24) if padx is None else padx, pady=px(12) if pady is None else pady, cursor="hand2", takefocus=0,
    )


def label(parent, text="", size=18, fg=FG, bg=BG, weight="normal", **kw):
    return tk.Label(parent, text=text, font=font(size, weight), fg=fg, bg=bg, **kw)


def title(parent, lines: list[str], size: int, line_gap: float = 0.8) -> tk.Canvas:
    """Big multi-line text with tighter line spacing than a Label allows.
    line_gap is the distance between lines as a fraction of the font's normal spacing."""
    f = tkfont.Font(family=FONT, size=size, weight="bold")
    step = round(f.metrics("linespace") * line_gap)
    canvas = tk.Canvas(parent, bg=BG, highlightthickness=0, bd=0)
    for i, line in enumerate(lines):
        canvas.create_text(0, i * step, text=line, font=f, fill=FG, anchor="nw")
    x0, y0, x1, y1 = canvas.bbox("all")
    canvas.configure(width=x1, height=y1)
    canvas.font = f   # keep the font alive
    return canvas


ALARM_SOUND = Path(__file__).with_name("alarm.wav")   # swap in any .wav you like
ALARM_LEAD = 0.25   # start the alarm this many seconds before zero, so it lands right at 0:00
ALARM_SECONDS = 0.7   # how long the alarm lasts; set from alarm.wav by load_alarm()
_alarm_data: bytes | None = None


def load_alarm() -> None:
    """Read alarm.wav into memory once, so playing it later has no file delay."""
    global _alarm_data, ALARM_SECONDS
    try:
        _alarm_data = ALARM_SOUND.read_bytes()
        with wave.open(io.BytesIO(_alarm_data)) as w:
            ALARM_SECONDS = w.getnframes() / w.getframerate()
    except (OSError, wave.Error, EOFError):
        _alarm_data = None


def buzzer():
    """The alarm when time runs out, played in the background so the window never waits.
    Falls back to three beeps if alarm.wav is missing."""
    try:
        import winsound
        if _alarm_data:
            # winsound can't play from memory asynchronously, so a background thread plays it.
            threading.Thread(
                target=winsound.PlaySound, args=(_alarm_data, winsound.SND_MEMORY), daemon=True
            ).start()
            return
    except Exception:
        pass

    def beep():
        try:
            import winsound
            for freq in (880, 880, 660):
                winsound.Beep(freq, 220)
        except Exception:
            print("\a", end="", flush=True)
    threading.Thread(target=beep, daemon=True).start()


class ScrollFrame(tk.Frame):
    """A frame whose contents (self.inner) scroll with the mouse wheel."""

    def __init__(self, parent, bg=BG):
        super().__init__(parent, bg=bg)
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0)
        bar = tk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.inner = tk.Frame(self.canvas, bg=bg)
        window = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.inner.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(window, width=e.width))
        self.canvas.configure(yscrollcommand=bar.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        bar.pack(side="right", fill="y")
        self.bind("<Enter>", lambda e: self.bind_all("<MouseWheel>", self._wheel))
        self.bind("<Leave>", lambda e: self.unbind_all("<MouseWheel>"))
        self.bind("<Destroy>", lambda e: self.unbind_all("<MouseWheel>"))

    def _wheel(self, event):
        try:
            self.canvas.yview_scroll(int(-event.delta / 120), "units")
        except tk.TclError:
            pass


# --- the app --------------------------------------------------------------------

class App:
    def __init__(self, root: tk.Tk, conn):
        self.root = root
        self.conn = conn
        self.game: Game | None = None
        self.keymap: dict[str, callable] = {}
        self.timer_job = None
        self.bar_turn: int | None = None
        self.bat = load_bat()
        load_alarm()

        root.title("Poetry for Neanderthals")
        root.configure(bg=BG)
        root.minsize(px(900), px(650))
        try:
            root.state("zoomed")
        except tk.TclError:
            root.geometry(f"{px(1200)}x{px(800)}")
        root.bind("<F11>", lambda e: root.attributes("-fullscreen", not root.attributes("-fullscreen")))
        root.bind("<Key>", self.on_key)

        self.scorebar = tk.Frame(root, bg=BAR_BG)
        self.body = tk.Frame(root, bg=BG)
        self.scorebar.pack(fill="x")
        self.body.pack(fill="both", expand=True, padx=px(30), pady=px(20))

        self.show_setup()

    # --- plumbing ---------------------------------------------------------------

    def on_key(self, event):
        if isinstance(event.widget, (tk.Entry, tk.Spinbox)):
            return
        action = self.keymap.get(event.keysym.lower()) or self.keymap.get(event.char.lower())
        if action:
            action()

    def clear(self, keys: dict | None = None):
        if self.timer_job:
            self.root.after_cancel(self.timer_job)
            self.timer_job = None
        for widget in self.body.winfo_children():
            widget.destroy()
        self.keymap = keys or {}
        self.bar_turn = None
        self.refresh_scores()

    def refresh_scores(self, highlight=True):
        for widget in self.scorebar.winfo_children():
            widget.destroy()
        if not self.game:
            return
        scores = self.game.scores()
        teams = self.game.teams
        # First half of the teams on the left edge, the rest on the right edge, the round in the middle.
        left = tk.Frame(self.scorebar, bg=BAR_BG)
        left.pack(side="left")
        right = tk.Frame(self.scorebar, bg=BAR_BG)
        right.pack(side="right")
        half = (len(teams) + 1) // 2
        # The end-of-turn screen keeps showing the turn that just finished.
        turn = self.game.turn_no if self.bar_turn is None else self.bar_turn
        for i, team in enumerate(teams):
            on = highlight and team == self.game.team_for_turn(turn)
            tk.Label(
                left if i < half else right, text=f"{team}   {scores[team]}", font=font(30, "bold" if on else "normal"),
                bg=HIGHLIGHT if on else BAR_BG, fg=CARD_FG if on else FG, padx=px(30), pady=px(12),
            ).pack(side="left")
        round_no = turn // len(teams) + 1
        label(self.scorebar, f"Round {round_no}", 30, FG, BAR_BG, "bold").place(relx=0.5, rely=0.5, anchor="center")

    def confirm_end_game(self):
        if messagebox.askyesno("End game", "End the game now and see the final scores?"):
            self.game.finish()
            self.show_final()

    # --- setup ------------------------------------------------------------------

    def show_setup(self):
        self.game = None
        self.clear()
        teams, seconds = game_db.last_settings(self.conn)
        self.team_vars = [tk.StringVar(value=name) for name in teams]
        self.seconds_var = tk.StringVar(value=str(seconds))

        wrap = tk.Frame(self.body, bg=BG)
        wrap.place(relx=0.05, rely=0.5, anchor="w")

        title(wrap, ["Poetry for", "Neanderthals"], 72).pack(anchor="w", pady=(0, px(80)))
        self.show_bat()

        label(wrap, "Teams", 18, weight="bold").pack(anchor="w")
        self.team_rows = tk.Frame(wrap, bg=BG)
        self.team_rows.pack(fill="x")
        self.render_team_rows()
        button(wrap, "+ Add team", BROWN, self.add_team, size=13, padx=px(12), pady=px(4)).pack(anchor="w", pady=(px(6), px(20)))

        row = tk.Frame(wrap, bg=BG)
        row.pack(anchor="w", pady=(0, px(28)))
        label(row, "Seconds per turn", 18, weight="bold").pack(side="left")
        tk.Spinbox(
            row, from_=5, to=600, increment=5, textvariable=self.seconds_var,
            width=5, font=font(18), justify="center",
        ).pack(side="left", padx=px(12))

        button(wrap, "Start game", GREEN, self.start_game, size=24).pack(fill="x")

        unfinished = Game.unfinished(self.conn)
        if unfinished:
            scores = unfinished.scores()
            summary = "  vs  ".join(f"{t} {scores[t]}" for t in unfinished.teams)
            button(
                wrap, f"Resume last game:  {summary}", BLUE,
                lambda: self.resume(unfinished), size=14, pady=px(8),
            ).pack(fill="x", pady=(px(10), 0))

    def show_bat(self):
        """The bat fills the right half of the opening screen, resized along with the window."""
        if self.bat is None:
            return
        holder = tk.Label(self.body, bg=BG)
        holder.place(relx=0.46, rely=0, relwidth=0.46, relheight=1)

        def fit(event):
            if event.width < 10 or event.height < 10:
                return
            scale = min(event.width * 0.9 / self.bat.width, event.height * 0.85 / self.bat.height)
            size = (max(1, round(self.bat.width * scale)), max(1, round(self.bat.height * scale)))
            holder.image = ImageTk.PhotoImage(self.bat.resize(size, Image.Resampling.LANCZOS))
            holder.configure(image=holder.image)

        holder.bind("<Configure>", fit)

    def render_team_rows(self):
        for widget in self.team_rows.winfo_children():
            widget.destroy()
        for i, var in enumerate(self.team_vars):
            row = tk.Frame(self.team_rows, bg=BG)
            row.pack(fill="x", pady=px(3))
            tk.Entry(row, textvariable=var, font=font(18), width=22).pack(side="left")
            if len(self.team_vars) > 2:
                button(row, "✕", GRAY, lambda i=i: self.remove_team(i), size=12, padx=px(10), pady=px(2)).pack(
                    side="left", padx=px(8)
                )

    def add_team(self):
        self.team_vars.append(tk.StringVar(value=f"Team {len(self.team_vars) + 1}"))
        self.render_team_rows()

    def remove_team(self, index):
        del self.team_vars[index]
        self.render_team_rows()

    def start_game(self):
        teams = [v.get().strip() for v in self.team_vars]
        if any(not t for t in teams):
            return messagebox.showwarning("Teams", "Every team needs a name.")
        if len({t.lower() for t in teams}) != len(teams):
            return messagebox.showwarning("Teams", "Two teams have the same name.")
        try:
            seconds = int(self.seconds_var.get())
            if not 5 <= seconds <= 600:
                raise ValueError
        except ValueError:
            return messagebox.showwarning("Turn length", "Seconds per turn should be a number from 5 to 600.")
        self.game = Game.new(self.conn, teams, seconds)
        self.show_ready()

    def resume(self, game: Game):
        self.game = game
        self.show_ready()

    # --- between turns ------------------------------------------------------------

    def show_ready(self):
        self.clear({"space": self.start_turn, "return": self.start_turn})
        self.keys_card(self.body).place(relx=0.03, rely=0.5, anchor="w")

        wrap = tk.Frame(self.body, bg=BG)
        wrap.place(relx=0.66, rely=0.45, anchor="center")
        label(wrap, self.game.current_team, 80, HIGHLIGHT, weight="bold").pack(pady=(0, px(30)))
        button(wrap, "Start turn", GREEN, self.start_turn, size=30, padx=px(60), pady=px(18)).pack()
        button(wrap, "End game", BROWN, self.confirm_end_game, size=13, padx=px(14), pady=px(6)).pack(pady=(px(30), 0))

    def keys_card(self, parent) -> tk.Frame:
        """Which key does what during a turn: EASY!  ← / 1, and so on."""
        card = tk.Frame(parent, bg=CARD_BG, padx=px(44), pady=px(30))
        for row, (word, color, arrow, key) in enumerate([
            ("EASY!", GREEN, "←", "1"),
            ("COMBO!", BLUE, "→", "3"),
            ("OOPS!", RED, "↓", "B"),
            ("PASS!", GRAY, "↑", "P"),
        ]):
            label(card, word, 30, color, CARD_BG, "bold").grid(row=row, column=0, sticky="w", padx=(0, px(50)), pady=px(4))
            label(card, arrow, 32, CARD_FG, CARD_BG, "bold").grid(row=row, column=1)
            label(card, "/", 44, "#b9a888", CARD_BG).grid(row=row, column=2, padx=px(14))
            label(card, key, 30, CARD_FG, CARD_BG, "bold").grid(row=row, column=3)
        return card

    # --- the turn ------------------------------------------------------------------

    def start_turn(self):
        self.turn_plays: list[list] = []   # [play_id, card] for each card scored this turn
        self.card: Card | None = None
        self.remaining = float(self.game.turn_seconds)
        self.paused = False
        self.alarmed = False
        self.flash_job = None
        self.last_tick = time.monotonic()

        self.clear({
            "1": lambda: self.score("easy"),
            "3": lambda: self.score("combo"),
            "b": lambda: self.score("bonk"),
            "p": lambda: self.score("pass"),
            "left": lambda: self.score("easy"),
            "right": lambda: self.score("combo"),
            "down": lambda: self.score("bonk"),
            "up": lambda: self.score("pass"),
            "space": self.toggle_pause,
        })

        # The clock, with this turn's points and cards just to its right
        top = tk.Frame(self.body, bg=BG)
        top.pack()
        self.timer_label = label(top, "", 110, weight="bold")
        self.timer_label.pack(side="left")
        self.tally_label = label(top, "", 30, FG, justify="left")
        self.tally_label.pack(side="left", padx=(px(50), 0))

        # The card
        self.card_frame = tk.Frame(self.body, bg=CARD_BG)
        self.card_frame.pack(fill="both", expand=True, pady=px(16))
        self.one_tag = label(self.card_frame, "1 POINT", 16, TAG_FG, CARD_BG, "bold")
        self.one_tag.pack(pady=(px(24), 0))
        self.one_label = label(self.card_frame, "", 56, CARD_FG, CARD_BG, "bold")
        self.one_label.pack()
        tk.Frame(self.card_frame, bg="#d8c9a8", height=px(3)).pack(fill="x", padx=px(80), pady=px(18))
        self.three_tag = label(self.card_frame, "3 POINTS", 16, TAG_FG, CARD_BG, "bold")
        self.three_tag.pack()
        self.three_label = label(self.card_frame, "", 56, CARD_FG, CARD_BG, "bold")
        self.three_label.pack(pady=(0, px(24)))
        self.card_frame.bind(
            "<Configure>",
            lambda e: [w.configure(wraplength=max(px(200), e.width - px(60))) for w in (self.one_label, self.three_label)],
        )

        # Scoring buttons
        buttons = tk.Frame(self.body, bg=BG)
        buttons.pack(fill="x")
        for col, (text, color, result) in enumerate([
            ("+1  Easy\n←  /  1", GREEN, "easy"),
            ("+3  Combo\n→  /  3", BLUE, "combo"),
            ("−1  Bonk!\n↓  /  B", RED, "bonk"),
            ("Pass\n↑  /  P", GRAY, "pass"),
        ]):
            buttons.columnconfigure(col, weight=1, uniform="b")
            button(buttons, text, color, lambda r=result: self.score(r), size=22, pady=px(16)).grid(
                row=0, column=col, sticky="nsew", padx=px(6)
            )

        bottom = tk.Frame(self.body, bg=BG)
        bottom.pack(fill="x", pady=(px(14), 0))
        self.pause_button = button(bottom, "Pause (Space)", BROWN, self.toggle_pause, size=13, padx=px(14), pady=px(6))
        self.pause_button.pack(side="right")

        self.update_tally()
        self.next_card()
        if self.card:   # (no card means the deck ran out and the turn already ended)
            self.tick()

    def next_card(self):
        self.card = self.game.draw_card()
        if self.card is None:
            messagebox.showinfo("Out of cards", "Every card has been played this game!")
            self.time_up(sound=False)
            return
        self.card_started = self.remaining   # turn clock when this card appeared
        self.show_card()

    def show_card(self):
        card = self.card
        self.one_label.configure(text=card.one_point)
        self.three_label.configure(text=card.three_point)

    def score(self, result: str):
        if self.paused or self.card is None:
            return
        play_id = self.game.record(self.card, result, seconds=self.card_seconds())
        self.turn_plays.append([play_id, self.card])
        self.refresh_scores()
        self.update_tally()
        self.flash(RESULT_COLORS[result])
        self.next_card()

    def flash(self, color: str):
        """Flash the card in the pressed button's color, so the poet knows the press landed."""
        texts = {self.one_tag: TAG_FG, self.three_tag: TAG_FG, self.one_label: CARD_FG, self.three_label: CARD_FG}
        for w in (self.card_frame, *texts):
            w.configure(bg=color)
        for w in texts:
            w.configure(fg="white")
        if self.flash_job:
            self.root.after_cancel(self.flash_job)

        def restore():
            self.flash_job = None
            try:
                for w in (self.card_frame, *texts):
                    w.configure(bg=CARD_BG)
                for w, fg in texts.items():
                    w.configure(fg=fg)
            except tk.TclError:   # the turn ended during the flash
                pass
        self.flash_job = self.root.after(FLASH_MS, restore)

    def update_tally(self):
        points = sum(POINTS[r] for r in self.turn_results())
        self.tally_label.configure(text=f"Points: {points}\nCards: {len(self.turn_plays)}")

    def turn_results(self):
        return [r["result"] for r in self.game.plays(self.game.turn_no)]

    def run_clock(self):
        """Bring the turn clock up to now. Paused time doesn't count."""
        now = time.monotonic()
        if not self.paused:
            self.remaining -= now - self.last_tick
        self.last_tick = now

    def card_seconds(self) -> float:
        """How long the current card has been on screen, not counting pauses."""
        self.run_clock()
        return self.card_started - max(self.remaining, 0)

    def toggle_pause(self):
        self.run_clock()
        self.paused = not self.paused
        if self.paused:
            self.one_label.configure(text="Paused")
            self.three_label.configure(text="Press Space to keep going")
            self.pause_button.configure(text="Resume (Space)", bg=GREEN, activebackground=GREEN)
        else:
            self.show_card()
            self.pause_button.configure(text="Pause (Space)", bg=BROWN, activebackground=BROWN)

    def tick(self):
        self.run_clock()
        if not self.alarmed and not self.paused and self.remaining <= ALARM_LEAD:
            self.alarmed = True
            self.alarm_started = time.monotonic()
            buzzer()
        if self.remaining <= 0:
            self.time_up()
            return
        secs = math.ceil(self.remaining)
        self.timer_label.configure(
            text=f"{secs // 60}:{secs % 60:02d}",
            fg=RED if secs <= 10 and not self.paused else (MUTED if self.paused else FG),
        )
        self.timer_job = self.root.after(50, self.tick)

    def time_up(self, sound=True):
        """Stop the turn. With sound, hold the screen at a red 0:00 until the alarm finishes,
        then show the end-of-turn screen."""
        if self.timer_job:
            self.root.after_cancel(self.timer_job)
            self.timer_job = None
        finished_turn = self.game.turn_no
        if self.card:
            # The card on screen when the clock ran out: saved with its time, and out of the deck.
            self.game.record(self.card, "out_of_time", seconds=self.card_seconds())
            self.card = None   # scoring buttons do nothing from here on
        self.game.end_turn()
        if not sound:
            self.show_summary(finished_turn)
            return
        if not self.alarmed:
            self.alarmed = True
            self.alarm_started = time.monotonic()
            buzzer()
        self.keymap = {}
        self.timer_label.configure(text="0:00", fg=RED)
        wait = self.alarm_started + ALARM_SECONDS - time.monotonic()
        self.timer_job = self.root.after(max(0, int(wait * 1000)) + 100, lambda: self.show_summary(finished_turn))

    # --- turn summary (fix mistakes here) ------------------------------------------

    def show_summary(self, turn_no: int):
        self.clear({"space": self.show_ready, "return": self.show_ready})
        self.bar_turn = turn_no
        self.refresh_scores()

        top = tk.Frame(self.body, bg=BG)
        top.pack(fill="x", pady=(0, px(20)))
        label(top, "Time's Up!!", 60, HIGHLIGHT, weight="bold").pack()
        tally = label(top, "", 30, FG, justify="left")
        tally.place(relx=1.0, rely=0.5, anchor="e")

        controls = tk.Frame(self.body, bg=BG)
        controls.pack(side="bottom", fill="x", pady=(px(16), 0))
        button(controls, "Looking Good!", GREEN, self.show_ready, size=22).pack(
            side="left", expand=True, fill="x", padx=(0, px(10))
        )
        button(controls, "End game", BROWN, self.confirm_end_game, size=16).pack(side="right")

        scroll = ScrollFrame(self.body)
        scroll.pack(fill="both", expand=True)
        table = scroll.inner
        table.columnconfigure(0, weight=1)
        table.columnconfigure(1, weight=2)

        def update_tally():
            plays = [p for p in self.game.plays(turn_no) if p["result"] != "out_of_time"]
            tally.configure(text=f"Points: {sum(POINTS[p['result']] for p in plays)}\nCards: {len(plays)}")
            self.refresh_scores()

        def style_row(one: tk.Label, three: tk.Label, result: str, row_bg: str):
            """Solid green behind the word they got; bonks crossed out in red; passes plain."""
            for word, got_it in ((one, result == "easy"), (three, result == "combo")):
                if result == "bonk":
                    word.configure(font=(FONT, 22, "normal", "overstrike"), fg=BONK_RED, bg=row_bg,
                                   highlightbackground=row_bg, highlightcolor=row_bg)
                else:
                    fill = WORD_BOX if got_it else row_bg
                    word.configure(font=font(22), fg="white" if got_it else FG, bg=fill,
                                   highlightbackground=fill, highlightcolor=fill)

        # Header ribbon: a dark band behind row 0, with a heading over each column
        tk.Frame(table, bg=BAR_BG).grid(row=0, column=0, columnspan=3, sticky="nsew")
        for col, heading in enumerate(["Easy (+1)", "Combo (+3)", "Result:"]):
            label(table, heading, 22, FG, BAR_BG, "bold").grid(
                row=0, column=col, sticky="w", padx=(px(10), px(20)) if col == 2 else (px(15), 0), pady=px(10)
            )

        plays = self.game.plays(turn_no)
        if not plays:
            label(table, "No cards this turn.", 22, MUTED).grid(row=1, column=0, sticky="w")

        for i, play in enumerate(plays):
            row = i + 1
            row_bg = ROW_STRIPE if i % 2 else BG
            tk.Frame(table, bg=row_bg).grid(row=row, column=0, columnspan=3, sticky="nsew")
            one, three = (
                label(table, text, 22, highlightthickness=px(3), padx=px(12), pady=px(2))
                for text in (play["one_point"], play["three_point"])
            )
            one.grid(row=row, column=0, sticky="w", pady=px(5))
            three.grid(row=row, column=1, sticky="w", pady=px(5))
            style_row(one, three, shown_result(play["result"]), row_bg)

            options = list(RESULT_LABELS.values())
            var = tk.StringVar(value=RESULT_LABELS[shown_result(play["result"])])

            def changed(choice, play_id=play["id"], timed_out=play["result"] == "out_of_time",
                        one=one, three=three, row_bg=row_bg):
                new = next(k for k, v in RESULT_LABELS.items() if v == choice)
                style_row(one, three, new, row_bg)
                if timed_out and new == "pass":
                    new = "out_of_time"   # the clock ran out and they let it go
                self.game.change(play_id, new)
                update_tally()

            menu = tk.OptionMenu(table, var, *options, command=changed)
            menu.configure(font=font(16), width=24, takefocus=0, bg=CARD_BG, highlightthickness=0)
            menu["menu"].configure(font=font(16))
            menu.grid(row=row, column=2, sticky="w", padx=(px(10), px(20)), pady=px(5))

        update_tally()

    # --- final scores ------------------------------------------------------------------

    def show_final(self):
        self.clear()
        self.refresh_scores(highlight=False)
        scores = self.game.scores()
        best = max(scores.values())
        winners = [t for t, s in scores.items() if s == best]
        title = f"WINNER: {winners[0]}" if len(winners) == 1 else "TIE: " + " & ".join(winners)

        label(self.body, title, 54, HIGHLIGHT, weight="bold").pack(pady=(0, px(24)))

        controls = tk.Frame(self.body, bg=BG)
        controls.pack(side="bottom", fill="x", pady=(px(16), 0))
        button(controls, "New game", GREEN, self.show_setup, size=22).pack(side="left", expand=True, fill="x")
        button(controls, "Quit", BROWN, self.root.destroy, size=16).pack(side="right", padx=(px(10), 0))

        # Every card, by team: one big column per team
        scroll = ScrollFrame(self.body)
        scroll.pack(fill="both", expand=True)
        plays = self.game.plays()
        for col, team in enumerate(self.game.teams):
            scroll.inner.columnconfigure(col, weight=1, uniform="t")
            column = tk.Frame(scroll.inner, bg=BG)
            column.grid(row=0, column=col, sticky="new", padx=px(20))
            label(column, f"{team}  ({scores[team]})", 34, HIGHLIGHT, weight="bold").pack(anchor="w", pady=(0, px(10)))
            mine = [p for p in plays if p["team"] == team]
            if not mine:
                label(column, "No cards", 22, MUTED).pack(anchor="w")
            for i, p in enumerate(mine):
                row_bg = ROW_STRIPE if i % 2 else BG
                result = shown_result(p["result"])
                pts = POINTS[result]
                word = p["three_point"] if result == "combo" else p["one_point"]
                row = tk.Frame(column, bg=row_bg)
                row.pack(fill="x")
                if result == "bonk":
                    # Crossed out in red instead of saying "(bonk)"
                    color, word_font = BONK_RED, (FONT, 22, "normal", "overstrike")
                else:
                    color, word_font = {1: FG, 3: "#8fc3f0", 0: MUTED}[pts], font(22)
                    word += "  (pass)" if result == "pass" else ""
                label(row, f"{pts:+d}", 22, color, row_bg, width=3, anchor="w").pack(side="left", padx=(px(10), 0), pady=px(4))
                tk.Label(row, text=word, font=word_font, fg=color, bg=row_bg).pack(side="left", padx=(px(12), 0))

def main():
    conn = game_db.connect()
    if game_db.card_count(conn) == 0:
        # First run only: after this the cards live in cards.db.
        from import_words import import_words
        print("First run: downloading the card list (one time only)...")
        try:
            import_words(conn)
        except Exception as exc:
            print(f"Couldn't download the cards: {exc}\nCheck your internet connection and try again.")
            sys.exit(1)

    global SCALE
    try:
        # Draw sharply on high-DPI screens instead of letting Windows stretch a blurry bitmap.
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    root = tk.Tk()
    SCALE = root.winfo_fpixels("1i") / 96
    App(root, conn)
    root.mainloop()


if __name__ == "__main__":
    main()
