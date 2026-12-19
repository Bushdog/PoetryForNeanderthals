"""Poetry for Neanderthals:  uv run main.py   (add --harsh for the loudest alarm)"""

import argparse
import sys
import tkinter as tk

from neanderthals import database
from neanderthals.card_download import download_cards
from neanderthals.gui.app import App
from neanderthals.gui.theme import set_scale
from neanderthals.paths import ALARM_SOUND, HARSH_ALARM_SOUND
from neanderthals.sound import Alarm


def main():
    options = read_options()
    conn = database.connect()
    if database.card_count(conn) == 0:
        download_cards_first_time(conn)

    sharpen_text_on_windows()
    root = tk.Tk()
    set_scale(root)
    alarm = Alarm(HARSH_ALARM_SOUND if options.harsh else ALARM_SOUND)
    App(root, conn, alarm)
    root.mainloop()


def read_options() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Poetry for Neanderthals")
    parser.add_argument("--harsh", action="store_true", help="play the extra-loud alarm when time runs out")
    return parser.parse_args()


def download_cards_first_time(conn):
    print("First run: downloading the card list (one time only)...")
    try:
        download_cards(conn)
    except Exception as error:
        print(f"Couldn't download the cards: {error}\nCheck your internet connection and try again.")
        sys.exit(1)


def sharpen_text_on_windows():
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)  # without this, Windows stretches a blurry low-res window
    except (ImportError, AttributeError, OSError):
        pass


if __name__ == "__main__":
    main()
