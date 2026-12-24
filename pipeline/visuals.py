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

def _search(query):
    r = requests.get("https://pixabay.com/api/videos/", timeout=30,
                     params={"key": os.environ["PIXABAY_API_KEY"], "q": query[:100],
                             "safesearch": "true", "per_page": 30})
    r.raise_for_status()
    return r.json().get("hits", [])

def _pixabay(query, seen, path, per_scene):
    if not os.environ.get("PIXABAY_API_KEY"):
        return None
    words = [w.rstrip("s") for w in query.lower().split()]
    try:
        # full search first, then just the main (last) word
        for attempt in dict.fromkeys([query, query.split()[-1]]):
            hits = _search(attempt)
            hits.sort(key=lambda h: -sum(w in h.get("tags", "").lower() for w in words))
            for video in hits:
                files = [f for f in video["videos"].values()
                         if f.get("url") and 0 < f.get("height", 0) <= 1080 and f["width"] >= f["height"]]
                if not files or video["id"] in seen:
                    continue
                best = min(files, key=lambda f: abs(f["height"] - 720))
                with requests.get(best["url"], stream=True, timeout=60) as dl:
                    dl.raise_for_status()
                    with open(path, "wb") as out:
                        for chunk in dl.iter_content(1 << 20):
                            out.write(chunk)
                seen.add(video["id"])
                return path
    except (requests.RequestException, ValueError, KeyError) as e:
        # never print the error itself: its URL contains the key
        print(f"Pixabay failed for {query!r}: {type(e).__name__}")
    return None

def fetch(scenes, work, per_scene=1):
    seen, out = set(), []
    for i, scene in enumerate(scenes):
        q = scene["visual_query"]
        clip = _pixabay(q, seen, work / f"visual{i}.mp4", per_scene)
        print(f"Scene {i}: {'clip' if clip else 'fallback card'} for {q!r}")
        out.append(clip or card(q, work / f"visual{i}.png"))
    return out
