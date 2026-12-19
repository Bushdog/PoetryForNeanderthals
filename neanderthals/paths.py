from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = PROJECT_DIR / "assets"

DATABASE = PROJECT_DIR / "cards.db"
ALARM_SOUND = ASSETS_DIR / "alarm.wav"
HARSH_ALARM_SOUND = ASSETS_DIR / "alarm-harsh.wav"
BAT_IMAGE = ASSETS_DIR / "bonk-bat.png"
