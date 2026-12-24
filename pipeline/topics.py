import random
import xml.etree.ElementTree as ET
from pathlib import Path
import requests

EVERGREEN = Path(__file__).resolve().parent.parent / "topics_evergreen.txt"

def _trending(niche):
    try:
        r = requests.get("https://news.google.com/rss/search",
                         params={"q": niche, "hl": "en-US", "gl": "US", "ceid": "US:en"}, timeout=20)
        r.raise_for_status()
        titles = [i.findtext("title", "").rsplit(" - ", 1)[0] for i in ET.fromstring(r.content).iter("item")]
        return titles[:15]
    except (requests.RequestException, ET.ParseError) as e:
        print(f"Trend fetch failed: {type(e).__name__}")
        return []

def pick(state, cfg):
    """Removes the topic from the in-memory queue; persisted only if the run succeeds."""
    used = {h["topic"] for h in state["history"]}
    while state["topics_queue"]:
        topic = state["topics_queue"].pop(0)
        if topic not in used:
            return topic
    if cfg.get("trend_mode"):
        fresh = [t for t in _trending(cfg["channel_niche"]) if t and t not in used]
        if fresh:
            return random.choice(fresh)
    fresh = [t for t in EVERGREEN.read_text().splitlines() if t.strip() and t not in used]
    if not fresh:
        raise SystemExit("No unused topics. Add to topics_queue or topics_evergreen.txt.")
    return fresh[0]
