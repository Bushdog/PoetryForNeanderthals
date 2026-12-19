import io
import threading
import wave
from pathlib import Path

try:
    import winsound
except ImportError:
    winsound = None

FALLBACK_BEEPS = [(880, 220), (880, 220), (660, 220)]  # (pitch in Hz, length in ms), used if the sound file is missing


class Alarm:
    """The end-of-turn alarm. The sound is read into memory up front so it starts instantly."""

    def __init__(self, sound_file: Path):
        try:
            self.sound = sound_file.read_bytes()
            with wave.open(io.BytesIO(self.sound)) as wav:
                self.seconds = wav.getnframes() / wav.getframerate()
        except (OSError, wave.Error, EOFError):
            self.sound = None
            self.seconds = sum(ms for _, ms in FALLBACK_BEEPS) / 1000

    def play(self) -> None:
        threading.Thread(target=self._play, daemon=True).start()  # so the window never waits on the sound

    def _play(self) -> None:
        if winsound is None:
            print("\a", end="", flush=True)
        elif self.sound:
            winsound.PlaySound(self.sound, winsound.SND_MEMORY)
        else:
            for pitch, ms in FALLBACK_BEEPS:
                winsound.Beep(pitch, ms)
