"""A game in progress: its teams, turns, the cards drawn and how each one went."""

import json
import sqlite3
from dataclasses import dataclass

POINTS = {"easy": 1, "combo": 3, "bonk": -1, "pass": 0, "out_of_time": 0}

DEFAULT_TEAMS = ["Team 1", "Team 2"]
DEFAULT_TURN_SECONDS = 60


@dataclass(frozen=True)
class Card:
    id: int
    deck: str
    color: str
    one_point: str
    three_point: str


def result_as_shown(result: str) -> str:
    """'out_of_time' marks the card the clock ran out on. Players only ever see it as a pass."""
    return "pass" if result == "out_of_time" else result


def last_settings(conn: sqlite3.Connection) -> tuple[list[str], int]:
    row = conn.execute("SELECT teams, turn_seconds FROM games ORDER BY id DESC LIMIT 1").fetchone()
    if row is None:
        return DEFAULT_TEAMS, DEFAULT_TURN_SECONDS
    return json.loads(row["teams"]), row["turn_seconds"]


class Game:
    def __init__(self, conn: sqlite3.Connection, game_id: int):
        row = conn.execute("SELECT * FROM games WHERE id = ?", (game_id,)).fetchone()
        self.conn = conn
        self.id = game_id
        self.teams: list[str] = json.loads(row["teams"])
        self.turn_seconds: int = row["turn_seconds"]
        self.turn_no: int = row["turn_no"]

    @classmethod
    def new(cls, conn: sqlite3.Connection, teams: list[str], turn_seconds: int) -> "Game":
        with conn:
            conn.execute("UPDATE games SET ended_at = datetime('now', 'localtime') WHERE ended_at IS NULL")
            cursor = conn.execute(
                "INSERT INTO games (teams, turn_seconds) VALUES (?, ?)", (json.dumps(teams), turn_seconds)
            )
        return cls(conn, cursor.lastrowid)

    @classmethod
    def unfinished(cls, conn: sqlite3.Connection) -> "Game | None":
        row = conn.execute("SELECT id FROM games WHERE ended_at IS NULL ORDER BY id DESC LIMIT 1").fetchone()
        return cls(conn, row["id"]) if row else None

    #-- TURNS: whose turn it is, and moving on --#

    def team_for_turn(self, turn_no: int) -> str:
        return self.teams[turn_no % len(self.teams)]

    @property
    def current_team(self) -> str:
        return self.team_for_turn(self.turn_no)

    def round_for_turn(self, turn_no: int) -> int:
        return turn_no // len(self.teams) + 1

    def end_turn(self) -> None:
        self.turn_no += 1
        with self.conn:
            self.conn.execute("UPDATE games SET turn_no = ? WHERE id = ?", (self.turn_no, self.id))

    def finish(self) -> None:
        with self.conn:
            self.conn.execute("UPDATE games SET ended_at = datetime('now', 'localtime') WHERE id = ?", (self.id,))

    #-- CARDS: dealing a card and saving how it went --#

    def draw_card(self) -> Card | None:
        """A card not yet played this game, favoring the cards played least across all games."""
        row = self.conn.execute(
            """
            SELECT c.* FROM cards c
            WHERE c.id NOT IN (SELECT card_id FROM plays WHERE game_id = ?)
            ORDER BY (SELECT COUNT(*) FROM plays p WHERE p.card_id = c.id), RANDOM()
            LIMIT 1
            """,
            (self.id,),
        ).fetchone()
        if row is None:
            return None
        return Card(row["id"], row["deck"], row["color"], row["one_point"], row["three_point"])

    def record(self, card: Card, result: str, seconds: float) -> int:
        with self.conn:
            cursor = self.conn.execute(
                "INSERT INTO plays (game_id, turn_no, team, card_id, result, seconds) VALUES (?, ?, ?, ?, ?, ?)",
                (self.id, self.turn_no, self.current_team, card.id, result, round(seconds, 2)),
            )
        return cursor.lastrowid

    def change_result(self, play_id: int, result: str) -> None:
        with self.conn:
            self.conn.execute("UPDATE plays SET result = ? WHERE id = ?", (result, play_id))

    #-- SCORES: what happened so far --#

    def plays(self, turn_no: int | None = None) -> list[sqlite3.Row]:
        sql = """
            SELECT p.id, p.turn_no, p.team, p.result, p.seconds, c.id AS card_id, c.one_point, c.three_point
            FROM plays p JOIN cards c ON c.id = p.card_id
            WHERE p.game_id = ?
        """
        args = [self.id]
        if turn_no is not None:
            sql += " AND p.turn_no = ?"
            args.append(turn_no)
        return self.conn.execute(sql + " ORDER BY p.id", args).fetchall()

    def turn_tally(self, turn_no: int) -> tuple[int, int]:
        """(points, cards) for one turn. The card the clock ran out on isn't counted unless it was scored."""
        scored = [play for play in self.plays(turn_no) if play["result"] != "out_of_time"]
        return sum(POINTS[play["result"]] for play in scored), len(scored)

    def scores(self) -> dict[str, int]:
        totals = {team: 0 for team in self.teams}
        for play in self.plays():
            totals[play["team"]] += POINTS[play["result"]]
        return totals

    def winners(self) -> list[str]:
        scores = self.scores()
        best = max(scores.values())
        return [team for team, score in scores.items() if score == best]
