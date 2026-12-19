"""Downloads the card list from GitHub into cards.db. Only adds cards; game history is never touched."""

import json
import re
import sqlite3
import urllib.request

from neanderthals.database import card_count

REPO = "klrmngr/poetry-for-neanderthals"
CARD_FILES_URL = f"https://api.github.com/repos/{REPO}/contents/data"
HEADERS = {"User-Agent": "poetry-for-neanderthals-family-game", "Accept": "application/vnd.github+json"}
CARD_COLORS = ("gray", "grey", "red")


def download_cards(conn: sqlite3.Connection, verbose: bool = True) -> tuple[int, int]:
    """Returns (cards added, total cards)."""
    card_files = [
        file for file in fetch_json(CARD_FILES_URL)
        if file["type"] == "file" and file["name"].endswith(".json")
    ]
    if not card_files:
        raise RuntimeError(f"No card files found in {CARD_FILES_URL}")

    added = 0
    with conn:
        for file in sorted(card_files, key=lambda file: file["name"]):
            deck, color = deck_and_color(file["name"])
            cards = fetch_json(file["download_url"]).get("game_data", [])
            changes_before = conn.total_changes
            for card in cards:
                one_point, three_point = tidy(card.get("1", "")), tidy(card.get("3", ""))
                if one_point and three_point:
                    conn.execute(
                        "INSERT OR IGNORE INTO cards (deck, color, one_point, three_point) VALUES (?, ?, ?, ?)",
                        (deck, color, one_point, three_point),
                    )
            new_cards = conn.total_changes - changes_before
            added += new_cards
            if verbose:
                print(f"  {file['name']}: {len(cards)} cards ({new_cards} new)")

    total = card_count(conn)
    if verbose:
        print(f"Added {added} cards. {total} cards in all.")
    return added, total


def fetch_json(url: str):
    request = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def tidy(text: str) -> str:
    return re.sub(r"\s+", " ", str(text)).strip()


def deck_and_color(filename: str) -> tuple[str, str]:
    """'base_game_red.json' -> ('Base game', 'red')"""
    words = filename.removesuffix(".json").split("_")
    color = words.pop() if words and words[-1].lower() in CARD_COLORS else ""
    return " ".join(words).capitalize(), color.lower().replace("grey", "gray")
