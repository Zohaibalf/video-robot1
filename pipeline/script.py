import json
import os
import time

def validate(data, target):
    scenes = data.get("scenes") or []
    if not scenes:
        raise ValueError("no scenes")
    for s in scenes:
        if not s["narration"].strip() or not s["visual_query"].strip():
            raise ValueError("empty narration or visual_query")
    return sum(len(s["narration"].split()) for s in scenes)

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
        "Write exactly 12 scenes. Each scene's narration is 2 or 3 sentences, 33 to 42 words. "
        f"Count them: the total must be close to {int(target * 2.5)} words. "
        f"Set each duration_seconds to {target // 12}.\n"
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
    ideal = int(target * 2.5)
    feedback, best, best_gap = "", None, None
    for attempt in range(6):
        try:
            resp = client.models.generate_content(
                model=cfg["gemini_model"], contents=prompt + feedback,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json", response_schema=schema))
            data = json.loads(resp.text)
            words = validate(data, target)
        except (ValueError, KeyError, TypeError) as e:
            print(f"Script attempt {attempt + 1} unreadable: {type(e).__name__}")
            continue
        except Exception as e:
            print(f"Gemini call failed: {type(e).__name__}: {getattr(e, 'code', '')}")
            time.sleep(20 * (attempt + 1))
            continue
        gap = abs(words - ideal)
        if best_gap is None or gap < best_gap:
            best, best_gap = data, gap
        if gap <= ideal * 0.18:
            return data
        print(f"Script attempt {attempt + 1}: {words} words, want about {ideal}")
        feedback = (f"\nYour last script had {words} words. Make it {'shorter' if words > ideal else 'longer'}: "
                    "exactly 12 scenes of 33 to 42 words each.")
    if best and best_gap <= ideal * 0.4:  # about 2 to 4 minutes: good enough
        return best
    raise SystemExit("Could not get a usable script from Gemini. Try again in a few minutes.")
