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
2. **Up next:** the clue giver ("poet") sits at the screen and the guessers look away. Press **Start turn** (or Enter).
3. **The turn:** score each card as it goes:

   | Key         | Button      | Points |
   |-------------|-------------|--------|
   | ← or `1`    | Easy word   | +1     |
   | → or `3`    | Combo       | +3     |
   | ↓ or `B`    | Bonk!       | −1     |
   | ↑ or `P`    | Pass        | 0      |
   | Space       | Pause       |        |

   Every choice ends the card and deals the next one. A card is worth 1 *or* 3, never both.
4. **Time's up:** an alarm goes off and the app shows every card from that turn. Pressed the wrong
   button? Fix it there. The card that was on screen at the buzzer is listed last as a Pass; if they
   got it in time, change it. Either way it won't come back this game.
5. **End game:** shows the winner and every card each team got.

F11 toggles full screen. Cards don't repeat within a game, and the app deals cards your family
has seen least often across all games first. Every card is saved as it's played, so if the window
closes, **Resume last game** picks up where you left off.

Each card's result is saved with how many seconds it was on screen (pauses don't count),
so after enough games you can find the hard cards and the time sinks. If the card on screen at the
buzzer is left as a Pass, it's saved behind the scenes as `out_of_time` instead of `pass`.

## Updating the cards

If the GitHub repo gets new cards:

```powershell
uv run update_cards.py
```

This only adds new cards; game history is kept.

## Files

```
main.py                 starts the game
update_cards.py         picks up new cards from GitHub
cards.db                the cards and every game played (made on first run)
assets/
  alarm.wav             the end-of-turn alarm (swap in any .wav you like)
  bonk-bat.png          the bat on the opening screen
neanderthals/
  game.py               teams, turns, dealing cards and scoring
  database.py           the SQLite tables
  sound.py              plays the alarm
  card_download.py      fetches the card list from GitHub
  paths.py              where every file above lives
  gui/
    app.py              the window; switches between screens
    theme.py            colors, fonts and sizes
    widgets.py          buttons, labels, the score bar, scrolling lists
    screens/            one file per screen: setup, ready, turn, summary, final
```
