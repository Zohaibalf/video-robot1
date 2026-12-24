import os
import shutil
import subprocess
from pathlib import Path

FONTS = Path(__file__).resolve().parent.parent / "assets" / "fonts"
FADE = 0.5

def _run(args, cwd):
    subprocess.run(["ffmpeg", "-y", "-v", "error", *map(str, args)], check=True, cwd=cwd)

def _segment(src, length, out, work, w, h, fps):
    """One visual -> a silent clip of exactly the needed length."""
    if src.suffix == ".png":  # Ken Burns; upscaled first to reduce zoompan jitter
        frames = int(length * fps) + 2
        inputs = ["-i", src.name]
        vf = (f"scale={w * 2}:{h * 2},zoompan=z='min(zoom+0.0005,1.15)':d={frames}"
              f":x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={w}x{h}:fps={fps}")
    else:  # loop short clips
        inputs = ["-stream_loop", "-1", "-i", src.name]
        vf = f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},fps={fps}"
    _run([*inputs, "-t", f"{length:.3f}", "-vf", vf + ",setsar=1,format=yuv420p", "-an",
          "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-threads", "0", out], work)

def render(visuals, durations, music, work, output, cfg):
    w, h = map(int, cfg["resolution"].split("x"))
    fps = cfg["fps"]
    n = len(visuals)
    inputs, chain = [], []
    for i, (src, dur) in enumerate(zip(visuals, durations)):
        seg = f"seg{i}.mp4"
        _segment(src, dur + (FADE if i < n - 1 else 0.1), seg, work, w, h, fps)
        inputs += ["-i", seg]
    last, offset = "0:v", 0.0
    for i in range(1, n):
        offset += durations[i - 1]  # each scene starts with its narration
        chain.append(f"[{last}][{i}:v]xfade=transition=fade:duration={FADE}:offset={offset:.3f}[x{i}]")
        last = f"x{i}"
    fonts = os.path.relpath(FONTS, work)
    chain.append(f"[{last}]ass=captions.ass:fontsdir={fonts}[v]")
    chain += [
        f"[{n}:a]aformat=sample_rates=48000:channel_layouts=stereo,asplit=2[voice][key]",
        f"[{n + 1}:a]aformat=sample_rates=48000:channel_layouts=stereo,"
        f"volume={cfg['music_volume_db']}dB[bed]",
        "[bed][key]sidechaincompress=threshold=0.03:ratio=4:attack=20:release=400[ducked]",
        "[voice][ducked]amix=inputs=2:duration=first:normalize=0,"
        "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[a]",
    ]
    output.parent.mkdir(parents=True, exist_ok=True)
    _run([*inputs, "-i", "narration.mp3", "-stream_loop", "-1", "-i", music.resolve(),
          "-filter_complex", ";".join(chain), "-map", "[v]", "-map", "[a]",
          "-t", f"{sum(durations):.3f}", "-r", fps,
          "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-threads", "0",
          "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart",
          output.resolve()], work)
    if cfg.get("cleanup_intermediates"):
        shutil.rmtree(work)
