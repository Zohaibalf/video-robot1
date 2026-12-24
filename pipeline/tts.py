import asyncio
import subprocess
import time
import wave

def _run(*args):
    subprocess.run(["ffmpeg", "-y", "-v", "error", *map(str, args)], check=True)

async def _edge(text, voice, path):
    import edge_tts
    words = []
    # edge-tts 7 defaults to sentence boundaries, so ask for words explicitly
    com = edge_tts.Communicate(text, voice, boundary="WordBoundary")
    with open(path, "wb") as f:
        async for chunk in com.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                start = chunk["offset"] / 1e7
                words.append((start, start + chunk["duration"] / 1e7, chunk["text"]))
    return words

def _edge_retry(text, voice, path):
    for attempt in range(3):
        try:
            words = asyncio.run(_edge(text, voice, path))
            if not words:
                raise RuntimeError("no word timings returned")
            return words
        except Exception as e:
            if attempt == 2:
                raise
            print(f"TTS retry after {type(e).__name__}")
            time.sleep(5 * (attempt + 1))

def _stamp(t):
    cs = int(round(t * 100))
    return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"

def write_ass(words, path, width=1280, height=720):
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, BackColour, Bold, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,DejaVu Sans,44,&H00FFFFFF,&H00000000,&H80000000,-1,1,3,1,2,80,80,48,1

[Events]
Format: Layer, Start, End, Style, Text
"""
    groups, cur = [], []
    for w in words:
        if cur and (len(cur) >= 6 or w[0] - cur[-1][1] > 0.4):
            groups.append(cur)
            cur = []
        cur.append(w)
    if cur:
        groups.append(cur)
    lines = []
    for i, g in enumerate(groups):
        end = g[-1][1] + 0.15
        if i + 1 < len(groups):
            end = min(end, groups[i + 1][0][0])
        text = " ".join(w[2] for w in g).replace("{", "(").replace("}", ")").replace("\\", "/")
        lines.append(f"Dialogue: 0,{_stamp(g[0][0])},{_stamp(end)},Default,{text}")
    path.write_text(head + "\n".join(lines) + "\n", encoding="utf-8")

def synthesize(scenes, voice, work):
    """Returns per-scene durations; writes narration.mp3 and captions.ass into work."""
    words, durations, wavs, offset = [], [], [], 0.0
    for i, scene in enumerate(scenes):
        mp3, wav = work / f"scene{i}.mp3", work / f"scene{i}.wav"
        timing = _edge_retry(scene["narration"], voice, mp3)
        _run("-i", mp3, "-ar", "48000", "-ac", "1", wav)
        with wave.open(str(wav)) as w:
            dur = w.getnframes() / w.getframerate()
        words += [(offset + s, offset + e, t) for s, e, t in timing]
        offset += dur
        durations.append(dur)
        wavs.append(wav)
    listing = work / "concat.txt"
    listing.write_text("".join(f"file '{w.name}'\n" for w in wavs))
    _run("-f", "concat", "-safe", "0", "-i", listing, "-b:a", "160k", work / "narration.mp3")
    write_ass(words, work / "captions.ass")
    return durations
