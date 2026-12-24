"""Generates the bundled ambient tracks from plain sine waves (original, no samples)."""
import subprocess, wave
from pathlib import Path
import numpy as np

SR, CHORD = 44100, 8
OUT = Path(__file__).resolve().parent.parent / "assets" / "music"
TRACKS = {  # MIDI notes
    "calm_c": [[48, 55, 64], [45, 52, 60], [41, 48, 57], [43, 50, 59]],
    "drift_d": [[50, 57, 65], [46, 53, 62], [41, 48, 57], [48, 55, 64]],
    "dawn_g": [[43, 50, 59], [48, 55, 64], [40, 47, 55], [50, 57, 66]],
    "deep_a": [[45, 52, 60], [41, 48, 57], [48, 55, 64], [43, 50, 59]],
    "wonder_f": [[41, 48, 57], [43, 50, 59], [40, 47, 55], [45, 52, 60]],
}
for name, chords in TRACKS.items():
    t = np.arange(SR * CHORD) / SR
    env = np.minimum(1, np.minimum(t / 2, (CHORD - t) / 2))
    parts = []
    for chord in chords:
        sig = sum(np.sin(2 * np.pi * f * t) + 0.25 * np.sin(4 * np.pi * f * t)
                  for f in (440 * 2 ** ((n - 69) / 12) for n in chord))
        parts.append(sig * env * 0.18)
    wav = OUT / f"{name}.wav"
    with wave.open(str(wav), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.concatenate(parts) * 32767).astype("<i2").tobytes())
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(wav), "-b:a", "128k",
                    str(wav.with_suffix(".mp3"))], check=True)
    wav.unlink()
