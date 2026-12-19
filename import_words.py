"""Download the card list from GitHub into cards.db.

The game runs this by itself the first time, when cards.db has no cards.
After that it never goes online. Run it again by hand only to pick up new
cards that were added to the repo:

    uv run import_words.py

Re-running only adds cards; your game history is kept.
"""

import json
import re
import sqlite3
import urllib.request

import game_db

REPO = "klrmngr/poetry-for-neanderthals"
LIST_URL = f"https://api.github.com/repos/{REPO}/contents/data"
HEADERS = {"User-Agent": "poetry-for-neanderthals-family-game", "Accept": "application/vnd.github+json"}
COLORS = ("gray", "grey", "red")


def _get_json(url: str):
    with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=30) as resp:
        return json.load(resp)


def _clean(text: str) -> str:
    return re.sub(r"\s+", " ", str(text)).strip()


def _deck_and_color(filename: str) -> tuple[str, str]:
    """'base_game_red.json' -> ('Base game', 'red')."""
    parts = filename.removesuffix(".json").split("_")
    color = parts.pop() if parts and parts[-1].lower() in COLORS else ""
    return " ".join(parts).capitalize(), color.lower().replace("grey", "gray")


def import_words(conn: sqlite3.Connection, verbose: bool = True) -> tuple[int, int]:
    """Returns (cards added, total cards)."""
    files = [f for f in _get_json(LIST_URL) if f["type"] == "file" and f["name"].endswith(".json")]
    if not files:
        raise RuntimeError(f"No card files found in {LIST_URL}")

    added = 0
    with conn:
        for f in sorted(files, key=lambda f: f["name"]):
            deck, color = _deck_and_color(f["name"])
            cards = _get_json(f["download_url"]).get("game_data", [])
            before = conn.total_changes
            for card in cards:
                one, three = _clean(card.get("1", "")), _clean(card.get("3", ""))
                if one and three:
                    conn.execute(
                        "INSERT OR IGNORE INTO cards (deck, color, one_point, three_point) VALUES (?, ?, ?, ?)",
                        (deck, color, one, three),
                    )
            new = conn.total_changes - before
            added += new
            if verbose:
                print(f"  {f['name']}: {len(cards)} cards ({new} new)")

    total = game_db.card_count(conn)
    if verbose:
        print(f"Added {added} cards. {total} cards in {game_db.DB_PATH.name}.")
    return added, total


if __name__ == "__main__":
    print(f"Downloading cards from github.com/{REPO} ...")
    import_words(game_db.connect())
