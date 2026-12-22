# Poetry for Neanderthals: family game night

## Play

```powershell
uv run main.py
```

For a way funnier end-of-turn alarm:

```powershell
uv run main.py --harsh
```

The first time you run it, the app downloads the card list (1,399 cards from
[klrmngr/poetry-for-neanderthals](https://github.com/klrmngr/poetry-for-neanderthals))
into `cards.db`. 

1. **Setup:** name the teams (add as many as you like) and set the seconds per turn.
2. **The turn:** The table shows what every key does:

   | Key         | Button      | Points |
   |-------------|-------------|--------|
   | ← or `1`    | Easy word   | +1     |
   | → or `3`    | Combo       | +3     |
   | ↓ or `B`    | Bonk!       | −1     |
   | ↑ or `P`    | Pass        | 0      |
   | Space       | Pause       |        |

3. **Time's up:** an alarm goes off and the app shows every card from that turn. If you accidentally 
   pressed the key, you can change it here. The last card on screen defaults to a Pass; if you got it
   just in time, change it!
5. **End game:** shows the winner and every card each team got.

## Files

```
main.py                 starts the game
cards.db                the cards and every game played (made on first run)
assets/
  alarm.wav             the end-of-turn alarm (swap in any .wav you like)
  alarm-harsh.wav       the extra-loud alarm, for --harsh
  bonk-bat.png          the bat on the opening screen
neanderthals/
  game.py               teams, turns, dealing cards and scoring
  database.py           the SQLite tables
  sound.py              plays the alarm
  card_download.py      fetches the card list from GitHub on first run
  paths.py              where every file above lives
  gui/
    app.py              the window; switches between screens
    theme.py            colors, fonts and sizes
    widgets.py          buttons, labels, the score bar, scrolling lists
    screens/            one file per screen: setup, ready, turn, summary, final
```
