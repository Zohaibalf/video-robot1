import hashlib
import os
import textwrap
from pathlib import Path
import requests
from PIL import Image, ImageDraw, ImageFont

FONT = Path(__file__).resolve().parent.parent / "assets" / "fonts" / "DejaVuSans-Bold.ttf"

def card(query, path):
    h = hashlib.md5(query.encode()).digest()
    top, bottom = [c // 3 for c in h[:3]], [c // 2 for c in h[3:6]]
    grad = Image.new("RGB", (1, 720))
    for y in range(720):
        grad.putpixel((0, y), tuple(int(a + (b - a) * y / 719) for a, b in zip(top, bottom)))
    img = grad.resize((1280, 720))
    ImageDraw.Draw(img).multiline_text(
        (640, 320), textwrap.fill(query.title(), 24), anchor="mm", align="center",
        font=ImageFont.truetype(str(FONT), 64), fill="white")
    img.save(path)
    return path

def _best_file(video):
    files = [f for f in video["video_files"]
             if f.get("file_type") == "video/mp4" and f.get("height") and f["height"] <= 1080
             and f.get("width", 0) >= f["height"]]
    return min(files, key=lambda f: abs(f["height"] - 720), default=None)

def _pexels(query, seen, path, per_scene):
    key = os.environ.get("PEXELS_API_KEY")
    if not key:
        return None
    try:
        r = requests.get("https://api.pexels.com/videos/search", headers={"Authorization": key},
                         params={"query": query, "orientation": "landscape",
                                 "per_page": max(per_scene, 8)}, timeout=30)
        r.raise_for_status()
        for video in r.json().get("videos", []):
            f = _best_file(video)
            if not f or video["id"] in seen:
                continue
            with requests.get(f["link"], stream=True, timeout=60) as dl:
                dl.raise_for_status()
                with open(path, "wb") as out:
                    for chunk in dl.iter_content(1 << 20):
                        out.write(chunk)
            seen.add(video["id"])
            return path
    except (requests.RequestException, ValueError, KeyError) as e:
        print(f"Pexels failed for {query!r}: {type(e).__name__}")
    return None

def fetch(scenes, work, per_scene=1):
    seen, out = set(), []
    for i, scene in enumerate(scenes):
        q = scene["visual_query"]
        clip = _pexels(q, seen, work / f"visual{i}.mp4", per_scene)
        print(f"Scene {i}: {'clip' if clip else 'fallback card'} for {q!r}")
        out.append(clip or card(q, work / f"visual{i}.png"))
    return out
