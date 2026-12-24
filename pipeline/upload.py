import os
import time

QUOTA_REASONS = ("quotaExceeded", "uploadLimitExceeded", "rateLimitExceeded", "dailyLimitExceeded")

class QuotaExhausted(Exception):
    pass

def metadata(script, cfg):
    clean = lambda s: s.replace("<", "").replace(">", "")
    tags, size = [], 0
    for t in script["tags"]:
        t = clean(t).strip()
        size += len(t) + 3
        if t and size < 480:
            tags.append(t)
    desc = clean(script["description"]) + "\n\nPictures and voice are AI-generated."
    return {
        "snippet": {"title": clean(script["title"])[:100],
                    "description": desc.encode()[:4900].decode(errors="ignore"),
                    "tags": tags, "categoryId": cfg["youtube_category_id"]},
        "status": {"privacyStatus": cfg["upload_visibility"], "selfDeclaredMadeForKids": False,
                   "containsSyntheticMedia": True},
    }

def upload(path, script, cfg):
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    from googleapiclient.errors import HttpError
    from googleapiclient.http import MediaFileUpload

    creds = Credentials(
        None, refresh_token=os.environ["YOUTUBE_REFRESH_TOKEN"],
        client_id=os.environ["YOUTUBE_CLIENT_ID"], client_secret=os.environ["YOUTUBE_CLIENT_SECRET"],
        token_uri="https://oauth2.googleapis.com/token",
        scopes=["https://www.googleapis.com/auth/youtube.upload"])
    youtube = build("youtube", "v3", credentials=creds, cache_discovery=False)
    request = youtube.videos().insert(
        part="snippet,status", body=metadata(script, cfg),
        media_body=MediaFileUpload(str(path), mimetype="video/mp4", chunksize=8 << 20, resumable=True))
    response, failures = None, 0
    while response is None:
        try:
            _, response = request.next_chunk()
            failures = 0
        except HttpError as e:
            if any(r in str(e.content) for r in QUOTA_REASONS):
                raise QuotaExhausted() from e
            failures += 1
            if e.resp.status not in (500, 502, 503, 504) or failures > 5:
                raise
            time.sleep(2 ** failures)
    return response["id"]
