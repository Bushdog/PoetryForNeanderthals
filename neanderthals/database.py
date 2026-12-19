"""The SQLite file that holds the cards and every game played."""

import sqlite3
from pathlib import Path

from neanderthals.paths import DATABASE

CARDS_AND_GAMES_TABLES = """
CREATE TABLE IF NOT EXISTS cards (
    id          INTEGER PRIMARY KEY,
    deck        TEXT NOT NULL,
    color       TEXT NOT NULL,
    one_point   TEXT NOT NULL COLLATE NOCASE,
    three_point TEXT NOT NULL COLLATE NOCASE,
    UNIQUE (one_point, three_point)
);

CREATE TABLE IF NOT EXISTS games (
    id           INTEGER PRIMARY KEY,
    started_at   TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    ended_at     TEXT,
    teams        TEXT NOT NULL,                -- JSON list of team names, in turn order
    turn_seconds INTEGER NOT NULL,
    turn_no      INTEGER NOT NULL DEFAULT 0    -- how many turns are finished
);
"""

PLAYS_TABLE = """
CREATE TABLE IF NOT EXISTS plays (
    id        INTEGER PRIMARY KEY,
    game_id   INTEGER NOT NULL REFERENCES games(id),
    turn_no   INTEGER NOT NULL,
    team      TEXT NOT NULL,
    card_id   INTEGER NOT NULL REFERENCES cards(id),
    result    TEXT NOT NULL CHECK (result IN ('easy', 'combo', 'bonk', 'pass', 'out_of_time')),
    seconds   REAL,                            -- time spent on the card, not counting pauses
    played_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);
"""

PLAYS_INDEXES = """
CREATE INDEX IF NOT EXISTS plays_by_game ON plays (game_id);
CREATE INDEX IF NOT EXISTS plays_by_card ON plays (card_id);
"""


def connect(path: Path = DATABASE) -> sqlite3.Connection:
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(CARDS_AND_GAMES_TABLES + PLAYS_TABLE)
    upgrade_old_plays_table(conn)
    conn.executescript(PLAYS_INDEXES)
    return conn


def upgrade_old_plays_table(conn: sqlite3.Connection) -> None:
    """Older versions had no 'seconds' column and no 'out_of_time' result.
    SQLite can't change a CHECK rule in place, so the table is copied into a new one."""
    plays_sql = conn.execute("SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'plays'").fetchone()[0]
    if "out_of_time" in plays_sql:
        return

    columns = ", ".join(row["name"] for row in conn.execute("PRAGMA table_info(plays)"))
    conn.execute("BEGIN")
    try:
        conn.execute("ALTER TABLE plays RENAME TO plays_old")
        conn.execute(PLAYS_TABLE)
        conn.execute(f"INSERT INTO plays ({columns}) SELECT {columns} FROM plays_old")
        conn.execute("DROP TABLE plays_old")
        conn.commit()
    except Exception:
        conn.rollback()
        raise


def card_count(conn: sqlite3.Connection) -> int:
    return conn.execute("SELECT COUNT(*) FROM cards").fetchone()[0]
