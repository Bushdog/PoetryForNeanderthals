"""Picks up any new cards added to the GitHub repo:  uv run update_cards.py"""

from neanderthals import database
from neanderthals.card_download import REPO, download_cards

if __name__ == "__main__":
    print(f"Downloading cards from github.com/{REPO} ...")
    download_cards(database.connect())
