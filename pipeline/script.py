import json
import os
import time

def validate(data, target):
    scenes = data.get("scenes") or []
    if not scenes:
        raise ValueError("no scenes")
    total = sum(float(s["duration_seconds"]) for s in scenes)
    if abs(total - target) > target * 0.10:
        raise ValueError(f"durations sum to {total:.0f}s, need {target}s ±10%")
    for s in scenes:
        if not 2 <= len(s["visual_query"].split()) <= 5:
            raise ValueError(f"visual_query must be 2-5 words: {s['visual_query']!r}")
        if not s["narration"].strip():
            raise ValueError("empty narration")
    words = sum(len(s["narration"].split()) for s in scenes)
    if not target * 1.9 <= words <= target * 3.0:
        raise ValueError(f"{words} narration words; aim for about {int(target * 2.5)}")

def generate(topic, cfg):
    from google import genai
    from google.genai import types

    target = cfg["video_duration_seconds"]
    string = {"type": "STRING"}
    schema = {
        "type": "OBJECT",
        "properties": {
            "title": string, "hook": string, "outro": string, "description": string,
            "tags": {"type": "ARRAY", "items": string},
            "scenes": {"type": "ARRAY", "items": {
                "type": "OBJECT",
                "properties": {"narration": string, "visual_query": string,
                               "shot_queries": {"type": "ARRAY", "items": string},
                               "duration_seconds": {"type": "NUMBER"}},
                "required": ["narration", "visual_query", "shot_queries", "duration_seconds"]}},
        },
        "required": ["title", "hook", "scenes", "outro", "tags", "description"],
    }
    prompt = (
        f"Write a {target}-second narrated explainer for a {cfg['channel_niche']} channel.\n"
        f"Topic: {topic}\n"
        f"Use 10-14 scenes whose duration_seconds sum to {target}, about {int(target * 2.5)} words in total.\n"
        "The first scene's narration opens with the hook and the last one ends with the outro; "
        "also repeat those two lines in the hook and outro fields.\n"
        "visual_query is 2-5 words naming the scene's subject.\n"
        "Each scene also needs shot_queries: exactly 3 picture descriptions for an AI artist, in the order "
        "the narration mentions things. Each is one sentence of 12-30 words showing exactly what is being said "
        "at that moment: subject, action, place and time period. The artist sees only that sentence, so never "
        "write 'he', 'it' or 'the same'. No text, labels, diagrams or named real people.\n"
        "State only well-established facts. Title under 90 characters."
    )
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    feedback = ""
    for attempt in range(4):
        try:
            resp = client.models.generate_content(
                model=cfg["gemini_model"], contents=prompt + feedback,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json", response_schema=schema))
            data = json.loads(resp.text)
            validate(data, target)
            return data
        except (ValueError, KeyError, TypeError) as e:
            feedback = f"\nYour previous answer was rejected: {e}. Fix this."
            print(f"Script attempt {attempt + 1} rejected: {e}")
        except Exception as e:
            print(f"Gemini call failed: {type(e).__name__}: {getattr(e, 'code', '')}")
            time.sleep(20 * (attempt + 1))
    raise SystemExit("Could not get a valid script from Gemini.")
