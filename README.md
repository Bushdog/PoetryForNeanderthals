# Poetry for Neanderthals: family game night

A desktop app that deals cards, runs the timer and keeps score.

## Play

```powershell
uv run main.py
```

The first time you run it, the app downloads the card list (1,399 cards from
[klrmngr/poetry-for-neanderthals](https://github.com/klrmngr/poetry-for-neanderthals))
into `cards.db`. After that it never goes online.

1. **Setup:** name the teams (add as many as you like) and set the seconds per turn.
2. **Up next:** the clue giver ("poet") sits at the screen and the guessers look away. Press **Space** to start.
3. **The turn:** score each card as it goes:

   | Key   | Button      | Points |
   |-------|-------------|--------|
   | `1`   | Easy word   | +1     |
   | `3`   | Combo       | +3     |
   | `B`   | Bonk!       | −1     |
   | `P`   | Pass        | 0      |
   | Space | Pause       |        |

   Every choice ends the card and deals the next one. A card is worth 1 *or* 3, never both.
4. **Time's up:** the computer beeps and shows every card from that turn. Pressed the wrong
   button? Fix it there. The card that was on screen when time ran out isn't scored unless you
   pick a result for it.
5. **End game:** shows the winner and every card each team got.

F11 toggles full screen. Cards don't repeat within a game, and the app deals cards your family
has seen least often across all games first. Every card is saved as it's played, so if the window
closes, **Resume last game** picks up where you left off.

## Updating the cards

If the GitHub repo gets new cards:

```powershell
uv run import_words.py
```

This only adds new cards; game history is kept.

## Files

- `main.py`: the game window
- `game_db.py`: SQLite storage for cards, games and every card played
- `import_words.py`: one-time download of the card list
