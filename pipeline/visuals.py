"""One AI picture per shot, drawn by FLUX.1 schnell on Cloudflare's free daily allowance."""
import base64
import io
import os
import textwrap
import time
from pathlib import Path

import requests
from PIL import Image, ImageDraw, ImageFont, ImageOps

FONT = Path(__file__).resolve().parent.parent / "assets" / "fonts" / "DejaVuSans-Bold.ttf"
STYLE = ("Cinematic realistic documentary illustration, historically accurate, detailed, soft dramatic light, "
         "wide composition with the subject in the middle, no text, no letters, no watermark. Scene: ")

def card(query, path):
    img = Image.new("RGB", (1280, 720), (24, 32, 48))
    ImageDraw.Draw(img).multiline_text(
        (640, 320), textwrap.fill(query, 34), anchor="mm", align="center",
        font=ImageFont.truetype(str(FONT), 44), fill="white")
    img.save(path)
    return path

def _draw(prompt, path):
    url = (f"https://api.cloudflare.com/client/v4/accounts/{os.environ['CF_ACCOUNT_ID'].strip()}"
           "/ai/run/@cf/black-forest-labs/flux-1-schnell")
    headers = {"Authorization": f"Bearer {os.environ['CF_API_TOKEN'].strip()}"}
    for attempt in range(3):
        try:
            r = requests.post(url, headers=headers, timeout=90,
                              json={"prompt": (STYLE + prompt)[:2000], "steps": 4})
            if r.status_code != 200:
                print(f"Picture service answered {r.status_code}")
                if r.status_code in (401, 403):
                    raise SystemExit("Cloudflare refused the keys. Check CF_ACCOUNT_ID and CF_API_TOKEN.")
            else:
                img = Image.open(io.BytesIO(base64.b64decode(r.json()["result"]["image"])))
                ImageOps.fit(img.convert("RGB"), (1280, 720), Image.LANCZOS).save(path)
                return path
        except (requests.RequestException, ValueError, KeyError, OSError) as e:
            print(f"Picture attempt failed: {type(e).__name__}")
        time.sleep(5 * (attempt + 1))
    return None

def fetch(shots, work, per_scene=1):
    for name in ("CF_ACCOUNT_ID", "CF_API_TOKEN"):
        if not os.environ.get(name):
            raise SystemExit(f"Missing secret: {name}")
    out, failed = [], 0
    for i, shot in enumerate(shots):
        path = work / f"visual{i}.png"
        if not _draw(shot["visual_query"], path):
            failed += 1
            card(shot["visual_query"], path)
        print(f"Picture {i + 1}/{len(shots)}: {shot['visual_query'][:60]}")
        out.append(path)
    if failed > len(shots) // 5:  # better no video than a bad one
        raise SystemExit(f"{failed} of {len(shots)} pictures failed (daily free limit used up?).")
    return out
