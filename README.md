# Tech Brief • AI Instagram Automation

[Open the demo in Colab](https://colab.research.google.com/github/Shivamjais3001-dotcom/AI-Instagram-Automation/blob/main/Start.ipynb) · [Actions](../../actions) · [Repository secrets](../../settings/secrets/actions)

Each news run creates at most one standalone Reel. A single narration covers a question, how it works, a concrete example and a practical check. The renderer accepts more than 20 and up to 60 seconds of speech. Short or incomplete stories are skipped or flagged. The offline demo is a separate silent layout test.

## Four independent videos

In Actions → Four independent explainers → Run workflow, use main with GEMINI_API_KEY configured. Select reuse_first_audio to reuse the first take while that GitHub artifact is available (one day). Leave it unchecked to generate new speech. This makes four separate educational previews with one speech request per topic. Each folder has its own reel.mp4, speech.wav and caption.txt. The bundled AI illustrations are examples, not documentary footage. These are worked examples, not recordings of a product. Captions use estimated timing adjusted to quiet moments.

After watching a clip and checking its caption, use Post one reviewed lesson only if you want to publish. Enter the numeric preview run ID from its URL, select a single lesson and confirm the publish checkbox. This requires Instagram credentials described below. This posts immediately, independently of AUTO_PUBLISH. The job checks the selected preview and skips matching links in the last 50 captions. The four examples are not automatically added to the daily news schedule. Keep your own copies before public preview artifacts expire.

## Try it

In Colab, select Runtime → Run all. On GitHub, open Actions → Tech Reels → Run workflow on main. Select demo, news or preview. Download tech-brief from the completed run. **Artifacts on this public repository can be viewed by others.** For a private preview, run locally. Never paste tokens into notebook cells, code, logs or issues.

On Ubuntu with Python 3.12, install ffmpeg and fonts-dejavu-core, then run

    python -m pip install -r requirements.txt
    python -m unittest -v
    python main.py demo
    python main.py news

Tests use fake API responses and real video rendering. The news command fetches five feeds, drops missing dates, future stories, exact duplicates and stories older than 24 hours. See out/news.json. Some feeds may be empty or unavailable.

## Generate the first narrated preview

1. Use an unbilled [Google AI Studio](https://aistudio.google.com/api-keys) project. Check free access for gemini-3.1-flash-lite and gemini-3.8-flash-tts. Each preview uses one selection call and one speech call. Availability and quotas vary. Keep billing disabled for a zero spend limit.
2. In Settings → Secrets and variables → Actions → Secrets, create GEMINI_API_KEY. Run the preview workflow. Locally, supply the same environment variable and run python main.py preview. TEXT_MODEL and TTS_MODEL can override the defaults locally.
3. Review out/reel.mp4 and out/caption.txt against the original announcement. Selection uses title and summary only. It cannot independently verify claims. It may skip a slot if evidence is thin. Only public feed data and recent captions should be used, as these are sent to Gemini.

## Optional live Instagram setup

**Scheduled publishing is off by default.** Pushes only test and render a silent demo. Do not turn on publishing until you are comfortable with posts going live without review.

- This version uses [Meta for Developers](https://developers.facebook.com/) with Facebook Login for Business and a Facebook Page linked to an Instagram professional account. Direct binary upload avoids public video hosting. Use a valid Facebook user access token with the necessary Page access and Instagram permissions including instagram_basic, instagram_content_publish and pages_read_engagement. App roles, review and additional permissions depend on your Meta setup. Instagram Login tokens are incompatible with this uploader.
- Add META_TOKEN and IG_USER_ID (numeric Instagram professional account ID) as Actions secrets. Renew the token when required. Never put secrets in Actions variables.
- After reviewing previews, setting the Actions **variable** AUTO_PUBLISH to yes opts into actual posting at about 09:07 and 20:07 IST. THIRD_REEL set to yes adds 14:07 IST. Remove AUTO_PUBLISH to stop future scheduled posts. Cancel active runs separately. Locally, python main.py publish posts immediately using your environment credentials.
- Each slot checks 50 recent Instagram captions for the source URL. Similar stories with different links may still repeat. Inspect Instagram before retrying an interrupted upload. Scheduling can be delayed and quotas can stop a run. Check Actions logs for failures and GitHub's usage limits. No external API or scheduled publishing is required for the demo.
