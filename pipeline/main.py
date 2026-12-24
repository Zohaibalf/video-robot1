import os
import shutil
from pathlib import Path
import yaml
from dotenv import load_dotenv

import assemble, music, script, state as st, topics, tts, upload, visuals

ROOT = Path(__file__).resolve().parent.parent

def set_output(name, value):
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as f:
            f.write(f"{name}={value}\n")

def split_shots(scenes, durations, length=5.0):
    shots, times = [], []
    for scene, dur in zip(scenes, durations):
        queries = [q for q in scene.get("shot_queries", []) if q.strip()] or [scene["visual_query"]]
        n = max(1, round(dur / length))
        for i in range(n):
            shots.append({"visual_query": queries[i * len(queries) // n]})
            times.append(dur / n)
    return shots, times

def main():
    load_dotenv(ROOT / ".env")
    cfg = yaml.safe_load((ROOT / "pipeline" / "config.yaml").read_text())
    dry = os.environ.get("DRY_RUN", "").lower() == "true"
    state = st.load()
    work, output = ROOT / "work", ROOT / "output" / "final.mp4"
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir()

    topic = topics.pick(state, cfg)
    print(f"Topic: {topic}")
    data = script.generate(topic, cfg)
    durations = tts.synthesize(data["scenes"], cfg["tts_voice"], work)
    shots, durations = split_shots(data["scenes"], durations)
    clips = visuals.fetch(shots, work, cfg["pexels_results_per_scene"])
    assemble.render(clips, durations, music.pick(work), work, output, cfg)
    print(f"Rendered {output} ({sum(durations):.0f}s)")

    video_id = ""
    if dry:
        print("DRY_RUN: no upload, state unchanged.")
        set_output("upload_skipped", "true")
        return
    limit = min(cfg["max_uploads_per_day"], 6)
    if st.uploads_last_24h(state) >= limit:
        print(f"{limit} uploads in the last 24h; saving artifact instead.")
    else:
        try:
            video_id = upload.upload(output, data, cfg)
            print(f"Uploaded: https://youtu.be/{video_id}")
        except upload.QuotaExhausted:
            print("YouTube quota exhausted; saving artifact instead.")
    if not video_id:
        set_output("upload_skipped", "true")
    st.record(state, topic, video_id)
    st.save(state)

if __name__ == "__main__":
    main()
