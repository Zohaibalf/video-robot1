import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

PATH = Path(__file__).resolve().parent.parent / "state.json"

def _now():
    return datetime.now(timezone.utc)

def load(path=PATH):
    state = {"topics_queue": [], "uploaded_today": 0, "last_upload_date": "", "history": []}
    if path.exists():
        state.update(json.loads(path.read_text()))
    return state

def save(state, path=PATH):
    state["uploaded_today"] = uploads_last_24h(state)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=2) + "\n")
    tmp.replace(path)

def uploads_last_24h(state):
    """Rolling window, counted from history so it cannot drift at midnight."""
    cutoff = _now() - timedelta(hours=24)
    return sum(1 for h in state["history"]
               if h.get("video_id") and datetime.fromisoformat(h["timestamp"]) > cutoff)

def record(state, topic, video_id):
    now = _now()
    state["history"].append({"topic": topic, "video_id": video_id, "timestamp": now.isoformat()})
    if video_id:
        state["last_upload_date"] = now.date().isoformat()
