import random
import subprocess
from pathlib import Path

MUSIC = Path(__file__).resolve().parent.parent / "assets" / "music"

def pick(work):
    tracks = sorted(MUSIC.glob("*.mp3"))
    if tracks:
        return random.choice(tracks)
    silent = work / "silence.mp3"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i",
                    "anullsrc=r=48000:cl=stereo", "-t", "30", str(silent)], check=True)
    return silent
