# \$0 Setup Guide — Connect Facebook + Instagram (`aiwithaftab`) with GitHub

Total cost: **\$0/month** (no paid tools, no VPS, no credit card). Runs **24/7 in the cloud** even when your PC is turned off.

---

## Step 1: Make Sure Your Accounts Are Linked (2 min)

1. Confirm your Instagram account (`aiwithaftab`) is switched to a **Professional account** (Business or Creator) — free inside Instagram Settings → Account type and tools.
2. Link that Instagram account to your **Facebook Page** (`aiwithaftab`):
   - Facebook Page → Settings → **Linked accounts** → **Instagram** → Connect.

---

## Step 2: Create a Free GitHub Repo & Turn On GitHub Pages (3 min)

1. Create a new **Public** GitHub repository (public repos get **unlimited free GitHub Actions minutes** AND free GitHub Pages!), e.g.:
   `aiwithaftab-autopost`
2. Push **only this folder** (`aiwithaftab-autopost`, ~2 MB — NOT the huge `raw_footage` videos!):

```powershell
cd "C:\Users\Aftab Hussain\Desktop\Viral_Reel_Studio\ai_with_aftab\export\aiwithaftab-autopost"
git init -b main
git add .
git commit -m "feat: initial free FB+IG autoposter for aiwithaftab"
git remote add origin https://github.com/YOUR_USERNAME/aiwithaftab-autopost.git
git push -u origin main
```

3. Enable **GitHub Pages** (free HTTPS image hosting required by Instagram Graph API):
   - Repo → **Settings** → **Pages**
   - Source: **Deploy from a branch**
   - Branch: **`main`**, folder: **`/docs`** → click **Save**
   - Your public base URL will be:
     `https://YOUR_USERNAME.github.io/aiwithaftab-autopost`

---

## Step 3: Get Free Meta Graph API Credentials (5 min)

1. Go to [developers.facebook.com](https://developers.facebook.com/) → **My Apps** → **Create App** (free).
   - Choose use case **Other** → App type **Business** (or **Manage everything on your Page**).
2. Open **Tools → Graph API Explorer**:
   - Select your new app.
   - Add these 5 permissions:
     - `pages_show_list`
     - `pages_read_engagement`
     - `pages_manage_posts`
     - `instagram_basic`
     - `instagram_content_publish`
   - Click **Generate Access Token** and approve your `aiwithaftab` Page + Instagram account.
3. Exchange that 1-hour token for a **60-day long-lived token** (free):
   - Copy `.env.example` to `.env`, paste `META_APP_ID`, `META_APP_SECRET` (from App Settings → Basic), and the short-lived `META_ACCESS_TOKEN`.
   - Run:
     ```powershell
     python scripts/check_meta.py --exchange-token
     ```
   - Put the returned long-lived token into `.env` as `META_ACCESS_TOKEN`, then run:
     ```powershell
     python scripts/check_meta.py
     ```
   - This prints your exact:
     - `FB_PAGE_ID`
     - `IG_USER_ID`
     - Live Instagram 24-hour publishing quota (`0 / 100`)
   - *(Pro tip: For a **never-expiring** token, create a free **System User** in Meta Business Settings → Users → System Users, assign your `aiwithaftab` Page & IG asset with full content permission, and generate a never-expiring token.)*

> **Never commit `.env`!** It is already listed in `.gitignore`.

---

## Step 4: Add GitHub Secrets & Go Live (1 min)

In your GitHub repo go to **Settings → Secrets and variables → Actions → New repository secret** and add:

| Secret Name | Value |
| --- | --- |
| `META_ACCESS_TOKEN` | Your long-lived Page/System User token |
| `FB_PAGE_ID` | From `check_meta.py` |
| `IG_USER_ID` | From `check_meta.py` |
| `PUBLIC_BASE_URL` | `https://YOUR_USERNAME.github.io/aiwithaftab-autopost` |
| `GEMINI_API_KEY` | *(Optional, free tier)* From [aistudio.google.com](https://aistudio.google.com/apikey) — generates fresh unique AI posts every hour instead of cycling the 60-post bank |
| `GROQ_API_KEY` | *(Optional, free tier)* From [console.groq.com](https://console.groq.com/) — free backup AI generator |

Also verify workflow write permission:
- Repo → **Settings → Actions → General → Workflow permissions** → select **Read and write permissions** → **Save**.

---

## Step 5: Trigger Your First Test Run

1. Open the **Actions** tab on GitHub → **Daily AI Autopost (15 Posts/Day - Free)** → **Run workflow**.
2. Choose `mode: live` for 1 instant live post test (or `dry-run` to preview 15 posts at `PUBLIC_BASE_URL`).
3. Once verified, leave it alone! GitHub Actions will automatically post **15 times/day** at:
   **09:00, 10:00, 11:00, 12:00, 13:00, 14:00, 15:00, 16:00, 17:00, 18:00, 19:00, 20:00, 21:00, 22:00, 23:00 PKT** (`0 4-18 * * *` UTC).

### Notes on Free Tier Limits
- **Instagram API limit:** 100 API-published posts per rolling 24 hours (15/day is well under the cap).
- **GitHub Actions:** Unlimited free minutes on public repos (2,000 min/month on private repos).
- **Optional cleanup:** Every few months, delete old `docs/posts/YYYY-MM-DD/` folders if you want the repo to stay tiny (each JPEG is ~120–180 KB, so 1 full year ≈ ~700 MB — completely fine, or prune older months occasionally).
- **Never commit secrets:** Keep all tokens strictly inside GitHub Secrets.
