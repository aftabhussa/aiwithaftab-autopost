# @aiwithaftab — 100% Free Automated Facebook & Instagram Poster (\$0/Month)

Automatically generates and publishes **15 branded educational posts every day** (every hour from **9:00 AM to 11:00 PM PKT**) to your **Facebook Page** and **Instagram Business/Creator** account (`aiwithaftab`) across all 4 pillars:

- **AI Tools** (cyan `#29C5E6`)
- **AI Learning** (electric violet `#9F54E8`)
- **AI for Business** (emerald `#00C853`)
- **AI Automation Skills** (highlighter yellow `#F9DF50`)

## Why This Costs \$0 Forever

| Part | Free Service Used | Cost |
| --- | --- | --- |
| Graphics Engine | Python + `Pillow` (local brand fonts & logo) | \$0 |
| Content Engine | Built-in 60-post bank + optional free Gemini/Groq API tier | \$0 |
| Public HTTPS Image Hosting | **GitHub Pages** (`docs/posts/`) — required by Meta IG API | \$0 |
| 24/7 Cloud Scheduler | **GitHub Actions** cron (`0 4-18 * * *` UTC = 15 posts/day PKT) | \$0 |
| Social Publishing | Official **Meta Graph API** (Facebook Page + IG Business) | \$0 |

No Zapier. No Buffer. No VPS. No credit card.

## Quick Local Test (No Keys Needed)

```powershell
pip install -r requirements.txt
python scripts/run_autopost.py --dry-run --count 15 --no-ai
```

Open `docs/index.html` in your browser to preview all 15 rendered `1080×1350` JPEG posts + captions.

## Go Live in ~10 Minutes

Follow [SETUP_FREE_GITHUB.md](SETUP_FREE_GITHUB.md) step by step.
