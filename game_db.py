"""SQLite storage: the cards, the games, and every card played."""

import json
import sqlite3
from dataclasses import dataclass
from pathlib import Path

DB_PATH = Path(__file__).with_name("cards.db")

# What each result is worth. "out_of_time" is the card on screen when the turn's clock ran out.
POINTS = {"easy": 1, "combo": 3, "bonk": -1, "pass": 0, "out_of_time": 0}

SCHEMA = """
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
    teams        TEXT NOT NULL,          -- JSON list of team names, in turn order
    turn_seconds INTEGER NOT NULL,
    turn_no      INTEGER NOT NULL DEFAULT 0   -- how many turns are finished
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
    seconds   REAL,                   -- time spent on the card, not counting pauses
    played_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);
"""

PLAYS_INDEXES = """
CREATE INDEX IF NOT EXISTS plays_by_game ON plays (game_id);
CREATE INDEX IF NOT EXISTS plays_by_card ON plays (card_id);
"""


@dataclass(frozen=True)
class Card:
    id: int
    deck: str
    color: str
    one_point: str
    three_point: str


def connect(path: Path = DB_PATH) -> sqlite3.Connection:
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA + PLAYS_TABLE)
    _upgrade_plays(conn)
    conn.executescript(PLAYS_INDEXES)
    return conn


def _upgrade_plays(conn: sqlite3.Connection) -> None:
    """Rebuild a plays table made by an older version (no seconds column, no 'out_of_time'),
    keeping every row. SQLite can't change a CHECK rule in place, hence the copy."""
    sql = conn.execute("SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'plays'").fetchone()[0]
    if "out_of_time" in sql:
        return
    old_columns = [row["name"] for row in conn.execute("PRAGMA table_info(plays)")]
    columns = ", ".join(old_columns)
    conn.execute("BEGIN")   # all or nothing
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


def last_settings(conn: sqlite3.Connection) -> tuple[list[str], int]:
    """Team names and turn length from the most recent game, to prefill setup."""
    row = conn.execute("SELECT teams, turn_seconds FROM games ORDER BY id DESC LIMIT 1").fetchone()
    if row is None:
        return ["Team 1", "Team 2"], 60
    return json.loads(row["teams"]), row["turn_seconds"]


def _card(row: sqlite3.Row) -> Card:
    return Card(row["id"], row["deck"], row["color"], row["one_point"], row["three_point"])


class Game:
    def __init__(self, conn: sqlite3.Connection, game_id: int):
        self.conn = conn
        self.id = game_id
        row = conn.execute("SELECT * FROM games WHERE id = ?", (game_id,)).fetchone()
        self.teams: list[str] = json.loads(row["teams"])
        self.turn_seconds: int = row["turn_seconds"]
        self.turn_no: int = row["turn_no"]
        self.started_at: str = row["started_at"]

    @classmethod
    def new(cls, conn: sqlite3.Connection, teams: list[str], turn_seconds: int) -> "Game":
        with conn:
            # Starting a new game abandons any unfinished one.
            conn.execute("UPDATE games SET ended_at = datetime('now', 'localtime') WHERE ended_at IS NULL")
            cur = conn.execute(
                "INSERT INTO games (teams, turn_seconds) VALUES (?, ?)", (json.dumps(teams), turn_seconds)
            )
        return cls(conn, cur.lastrowid)

    @classmethod
    def unfinished(cls, conn: sqlite3.Connection) -> "Game | None":
        row = conn.execute("SELECT id FROM games WHERE ended_at IS NULL ORDER BY id DESC LIMIT 1").fetchone()
        return cls(conn, row["id"]) if row else None

    # --- turns -------------------------------------------------------------

    def team_for_turn(self, turn_no: int) -> str:
        return self.teams[turn_no % len(self.teams)]

    @property
    def current_team(self) -> str:
        return self.team_for_turn(self.turn_no)

    def end_turn(self) -> None:
        self.turn_no += 1
        with self.conn:
            self.conn.execute("UPDATE games SET turn_no = ? WHERE id = ?", (self.turn_no, self.id))

    def finish(self) -> None:
        with self.conn:
            self.conn.execute("UPDATE games SET ended_at = datetime('now', 'localtime') WHERE id = ?", (self.id,))

    # --- cards -------------------------------------------------------------

    def draw_card(self) -> Card | None:
        """A card not yet played this game, favoring cards played least across all games."""
        row = self.conn.execute(
            """
            SELECT c.* FROM cards c
            WHERE c.id NOT IN (SELECT card_id FROM plays WHERE game_id = ?)
            ORDER BY (SELECT COUNT(*) FROM plays p WHERE p.card_id = c.id), RANDOM()
            LIMIT 1
            """,
            (self.id,),
        ).fetchone()
        return _card(row) if row else None

    def record(
        self, card: Card, result: str, seconds: float | None = None,
        team: str | None = None, turn_no: int | None = None,
    ) -> int:
        turn_no = self.turn_no if turn_no is None else turn_no
        team = self.team_for_turn(turn_no) if team is None else team
        with self.conn:
            cur = self.conn.execute(
                "INSERT INTO plays (game_id, turn_no, team, card_id, result, seconds) VALUES (?, ?, ?, ?, ?, ?)",
                (self.id, turn_no, team, card.id, result, None if seconds is None else round(seconds, 2)),
            )
        return cur.lastrowid

    def change(self, play_id: int, result: str) -> None:
        with self.conn:
            self.conn.execute("UPDATE plays SET result = ? WHERE id = ?", (result, play_id))

    # --- scores and history ---------------------------------------------------

    def plays(self, turn_no: int | None = None) -> list[sqlite3.Row]:
        sql = """
            SELECT p.id, p.turn_no, p.team, p.result, p.seconds, c.id AS card_id, c.one_point, c.three_point
            FROM plays p JOIN cards c ON c.id = p.card_id
            WHERE p.game_id = ?
        """
        args: list = [self.id]
        if turn_no is not None:
            sql += " AND p.turn_no = ?"
            args.append(turn_no)
        return self.conn.execute(sql + " ORDER BY p.id", args).fetchall()

    def scores(self) -> dict[str, int]:
        totals = {team: 0 for team in self.teams}
        for play in self.plays():
            totals[play["team"]] = totals.get(play["team"], 0) + POINTS[play["result"]]
        return totals
