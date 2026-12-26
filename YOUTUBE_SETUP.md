# \$0 Automated YouTube Shorts Setup — AI With Aftab (`@aiwithaftab`)

Automatically generates and uploads **2 professionally edited vertical Shorts (`1080×1920`, `25fps`, `30–50s`) every day** to your **AI With Aftab** YouTube channel using **GitHub Actions (\$0/month, runs even when your PC is off)**:

- **Slot 1 (~2:33 PM PKT):** Latest AI News Short (fetched live from TechCrunch AI, The Verge AI, AI News, VentureBeat AI)
- **Slot 2 (~7:33 PM PKT):** Practical AI Guide / Tools / Automation Short (rotating 10 topics)
- **Avatar Presenter:** Features your **animated studio cutout avatar** (`assets/aftab_portrait_cutout.png`) with voice-reactive ring glow, speaking bounce, and live equalizer on every scene — and automatically upgrades to **true neural lip-sync** whenever you drop a clip into `assets/avatar_queue/`!
- **Audio:** Gemini TTS (`Charon`) with automatic `edge-tts` (`ur-PK-AsadNeural`) fallback, warm lo-fi Rhodes bed, speech-activity auto-ducking, synced UI SFX, mastered to **`-14 LUFS`**.
- **Privacy Default:** **`unlisted`** (safe review mode inside YouTube Studio). Switch to `public` anytime via a single GitHub Variable!

---

## Step 1: Enable YouTube Data API v3 (2 min, Free)

1. Go to [Google Cloud Console](https://console.cloud.google.com/) and create or select a project (e.g. `aiwithaftab-youtube`).
2. Open **APIs & Services → Library**, search **YouTube Data API v3**, and click **Enable**.
3. Open **APIs & Services → OAuth consent screen**:
   - Choose **External**, fill app name (`AI With Aftab Autopost`) + your email.
   - Under **Test users**, add the Google email that owns your **AI With Aftab** channel.
   - *(Tip: To prevent refresh tokens from expiring every 7 days in "Testing" mode, click **Publish app** to move it to Production! No audit is needed just to run your own channel within the default 100 uploads/day quota.)*

---

## Step 2: Create Desktop OAuth Client JSON (1 min)

1. Open **APIs & Services → Credentials → + Create Credentials → OAuth client ID**.
2. Application type: **Desktop app**, Name: `aiwithaftab-local-setup`.
3. Click **Download JSON** and save it as:
   `client_secret.json` inside `aiwithaftab-autopost/` *(already gitignored — never committed)*.

---

## Step 3: Generate Your Refresh Token Once (1 min)

Run inside `aiwithaftab-autopost/`:

```powershell
python scripts/setup_youtube_oauth.py --append-env
```

- Your browser opens → sign in → select your **AI With Aftab** channel → approve upload permission.
- The script prints your verified channel name/ID and saves the 3 keys into:
  `state/youtube_oauth_secrets.local.txt` *(gitignored!)*

Verify connection anytime:
```powershell
python scripts/youtube_autopost.py --verify-auth
```

---

## Step 4: Add 3 GitHub Secrets & Go Live (1 min)

In your GitHub repo (`aftabhussa/aiwithaftab-autopost`):
1. Go to **Settings → Secrets and variables → Actions → New repository secret** and add:
   - `YOUTUBE_CLIENT_ID`
   - `YOUTUBE_CLIENT_SECRET`
   - `YOUTUBE_REFRESH_TOKEN`
   *(Your existing `GEMINI_API_KEY` and optional `GROQ_API_KEY` are reused automatically!)*
2. *(Optional)* When you are ready for **fully automatic Public publishing** instead of Unlisted review:
   - Go to **Settings → Secrets and variables → Actions → Variables → New repository variable**
   - Name: `YOUTUBE_PRIVACY_STATUS`
   - Value: `public` (default is `unlisted`).

---

## Step 5: Test Run & Verify

1. Push the new files to GitHub:
   ```powershell
   git add .github/workflows/youtube_autopost.yml scripts/reel_builder.py scripts/youtube_publisher.py scripts/youtube_autopost.py scripts/setup_youtube_oauth.py assets/avatar_queue/README.md .env.example .gitignore requirements.txt YOUTUBE_SETUP.md
   git commit -m "feat(youtube): add automated 2/day YouTube Shorts pipeline with avatar presenter"
   git push origin main
   ```
2. Open **Actions → Daily YouTube Shorts Autopost (2 Shorts/Day - Free) → Run workflow**.
   - First try `mode: dry-run` (downloads preview MP4 from Artifacts!).
   - Then try `mode: live` to upload 1 **Unlisted** test Short to **AI With Aftab**.
3. Leave it running — **2 Shorts every day** at **~2:33 PM PKT** and **~7:33 PM PKT**!

---

## Optional: Upgrade to True Lip-Synced Avatar Videos

See [assets/avatar_queue/README.md](assets/avatar_queue/README.md) — drop any lip-synced talking-head MP4 (from free Colab/Kaggle **MuseTalk** / **LivePortrait** / **SadTalker**, or locally on your GTX 1650) into `assets/avatar_queue/` and it automatically replaces the static cutout inside the animated circular presenter frame!
