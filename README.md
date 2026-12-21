# Tech Brief • AI Instagram Automation

[Open the demo in Colab](https://colab.research.google.com/github/Shivamjais3001-dotcom/AI-Instagram-Automation/blob/main/Start.ipynb) · [Actions](../../actions) · [Repository secrets](../../settings/secrets/actions)

Each publishing pass creates at most one standalone Reel. [Daily operation](#daily-faceless-tech) covers the two-pass automation. A single narration covers a question, how it works, a concrete example and a practical check. The renderer accepts more than 20 and up to 60 seconds of speech. Short or incomplete stories are skipped or flagged. The offline demo is a separate silent layout test.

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

Tests use fake API responses and real video rendering. The news command checks twelve feeds, drops missing dates, future stories, exact duplicates and stories older than 24 hours. See out/news.json. Some feeds may be empty or unavailable.

## Generate the first narrated preview

1. Use an unbilled [Google AI Studio](https://aistudio.google.com/api-keys) project. Check free access for gemini-3.1-flash-lite and gemini-3.8-flash-tts. Each preview uses one selection call and one speech call. Availability and quotas vary. Keep billing disabled for a zero spend limit.
2. In Settings → Secrets and variables → Actions → Secrets, create GEMINI_API_KEY. Run the preview workflow. Locally, supply the same environment variable and run python main.py preview. TEXT_MODEL and TTS_MODEL can override the defaults locally.
3. Review out/reel.mp4 and out/caption.txt against the original announcement. Selection uses title and summary only. It cannot independently verify claims. It may skip a slot if evidence is thin. Only public feed data and recent captions should be used, as these are sent to Gemini.

## Daily faceless tech

[Workflow history](../../actions/workflows/daily.yml) · [Workflow source](.github/workflows/daily.yml) · [Timing and recovery tests](test_queue.py)

Each Reel uses a private voice reference for synthetic Hindi narration and animated graphics. The daily renderer uses no portrait. The demo workflows above are separate. Public source artifacts contain shortlist metadata only. A second model reviews news scripts against source summaries. It can miss mistakes. When no script passes, the workflow can use a reviewed educational explainer labeled as such. It stops if the reviewed pool is exhausted.

### Configure once

1. Connect the Instagram professional account in Buffer for automatic publishing. Give the Buffer API key account and post read access, post and media upload write access, and insights access for measurement. Keep track of key expiry and replace expiring keys in Actions secrets.
2. Store `BUFFER_API_KEY`, `GEMINI_API_KEY` and `VOICE_REF_B64` in repository Actions secrets. Use a short mono Ogg Opus reference of your own voice encoded in base64. Never commit recordings or paste secret values into issues. Review workflow changes before granting access to these secrets.
3. Set the Actions variable `IG_HANDLE` to the exact target username. The workflow checks that one matching Instagram channel is available. Leave both manual inputs unchecked to rehearse without publishing. For a local preview, run `python daily.py plan` then `python personal_voice.py` with the workflow dependencies and review `out/daily/reel.mp4`.
4. Set `AUTO_PUBLISH=yes` to allow live publishing. Keep paid billing disabled if using free quotas. The optional direct Meta path uses `IG_USER_ID` and `META_TOKEN` instead of Buffer and supports current-slot posting only.

### How the queue works

Target times are **09:07, 14:07 and 20:07 IST**. GitHub checks hourly at minute 07 IST and has extra checks at 09:53, 14:53 and 20:53. GitHub can delay or drop triggers. Each scheduled run makes up to two sequential passes, checking sent and scheduled posts before planning and again before submission. It prioritizes the current open slot and looks ahead up to 16 hours. Late runs may post after the target time. A prolonged outage can still leave gaps.

### Verify and recover

- In Actions, expand **Publish to the verified Instagram account**. A successful build or preview does not prove delivery. For an advance booking, check the date and time in Buffer Queue. For publication, check Buffer Sent and open the Instagram link. Match the account, date and slot hashtag. Ignore simulated links in unit tests.
- If a slot is missing, inspect active runs, Buffer Queue and Sent, and Instagram first. In **Run workflow** on main, select **Publish one Reel** for the current open slot only, or **Fill up to two open Buffer slots** to run the rolling planner. Both options authorize live posts. After a timeout check for an existing post before trying again.
- To pause, set `PAUSE_DAILY=yes`, disable `AUTO_PUBLISH`, and cancel active runs. Review and pause or remove pending posts separately in Buffer. GitHub settings cannot cancel posts already accepted by Buffer.

### Audience feedback

With insights access the workflow weighs median saves plus shares per thousand accounts reached by topic across up to 24 recent items, age 1–30 days, reach at least 100, with at least three qualifying Reels per category. It sends only aggregate engagement signals and previous Brief hooks to the ranking model. No comments or direct messages are used. A lack of data is not evidence of low demand.

Before producing a new Reel, the planner compares delivered posts aged 24 hours to under 15 days. It prefers follow conversion, saves and shares for story and hook selection, and viewing fraction for pace. If those comparisons lack data, relative views (or reach) within age bands of 1–3, 3–7 and 7–15 days can guide choices even below 100 reach. Each variant needs three observations. A fifth of slots test alternatives to a preferred hook or pace.

The following are experimental thresholds, not Instagram recommendations. A median drop above 30% across two groups of three in the freshest eligible age band (prior median at least ten) tests a new opening layout and everyday use case. A median watch fraction below 35% across three recent Reels prioritizes a faster opening and an alternate pacing test. Three measured zero-follow posts prompt a reusable tip and occasional follow invitation. Missing metrics are excluded. Decisions apply to new renders only. The system uses rules, does not retrain a model and cannot attribute changes to a single editing decision.

For the first 30 days measure net follows, saves, shares and viewing time weekly. The follower goal is aspirational. Do not buy followers or automate engagement.
