# Free YouTube pipeline (GitHub Actions)

Topic → Gemini script → Edge-TTS voice and captions → Pexels footage → FFmpeg → YouTube.

## Setup (works from a phone browser)
1. Create a **public** repo and add these files, keeping the folder structure (GitHub Codespaces can unzip them).
2. Get a Gemini key (Google AI Studio) and a Pexels API key.
3. In Google Cloud: create a project, enable **YouTube Data API v3**, configure the OAuth consent screen
   and set its publishing status to **In production** (in Testing, refresh tokens expire after 7 days).
4. Create an OAuth client of type **Web application** with redirect URI
   `https://developers.google.com/oauthplayground`.
5. In [OAuth Playground](https://developers.google.com/oauthplayground): gear icon → *Use your own OAuth
   credentials* → authorize `https://www.googleapis.com/auth/youtube.upload` → exchange the code and copy
   the refresh token.
6. Add the five names in `.env.example` under Settings → Secrets and variables → Actions.
7. Actions → yt-pipeline → Run workflow with **dry_run** ticked. Watch the artifact, then run for real.

## Notes
- Add your own topics to `topics_queue` in `state.json`.
- Artifacts in a public repo can be downloaded by other signed-in GitHub users, so "unlisted" does not
  cover a video saved as an artifact.
- Edge-TTS is an unofficial client of a Microsoft service and can break without notice.
- Check the facts in each video before making it public.
- Music is synthesized by `tools/make_music.py`; replace it with other tracks you have rights to if you like.
