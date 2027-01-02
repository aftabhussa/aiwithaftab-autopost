# Executive LinkedIn Automation Strategy — Aftab Hussain (`@aiwithaftab`)

**Positioning:** AI Systems & Agent Engineer (`Python`, `Pydantic`, `n8n`, `LangChain`, `LangGraph`, `Deep Agents`, `LangSmith`, `MCP`, `RAG`, `Middleware Guardrails`)  
**Target Buyers:** High-ticket local service businesses & clinics (`HVAC`, `roofing`, `plumbing`, `dental`, `med spas`) + B2B ops leaders  
**Signature Thesis:** *"Fragile prompt wrappers fail in production. Reliable AI = 70% deterministic code + 20% scoped agent + 10% human approval + continuous LangSmith evals."*  
**Visual Design System:** Strictly follow [`STYLE_GUIDE.md`](./STYLE_GUIDE.md) (`#050507` obsidian blueprint grid, `#0D141D` cards, `#29C5E6` / `#0E9EF8` / `#1B6EC2` / `#F9DF50` / `#E5B82A` palette, `Archivo Black` + `Inter` + `JetBrains Mono`, natural LinkedIn post proportions with eye-catching balanced spacing — never restricted to `1080×1080`).  
**Target:** Personal LinkedIn Profile (decision-makers, founders, SME operators, agency owners, and product leads)  
**Total Operating Cost:** **$0/month forever** (Official LinkedIn Posts API + GitHub Actions + existing free-tier Gemini/Groq + free RSS feeds + Python/Pillow)

> **Pipeline Isolation Guarantee:** This LinkedIn system lives alongside the existing Facebook/Instagram 15-post/day pipeline without touching `daily_autopost.yml`, `scripts/run_autopost.py`, `state/history.json`, `docs/posts/`, or `docs/index.html`.
> - LinkedIn workflow: `.github/workflows/linkedin_autopost.yml`
> - LinkedIn state: `state/linkedin_history.json`
> - LinkedIn gallery/previews: `docs/linkedin/`
> - LinkedIn scripts: `scripts/linkedin_*.py` and `scripts/check_linkedin.py`

---

## 1. Executive Content Pillars (6 Pillars — Primary Focus: `AI Guardrails`)

Every post is mapped to one of six authority pillars designed to attract founders, operators, and consulting leads — never vanity hype. **`AI_GUARDRAILS` is the lead majority topic (~58% of all slots / 7 of every 12 posts)** while all 5 existing topics continue rotating smoothly:

| Pillar ID | Pillar Name | What Aftab Shares | Commercial Role |
| --- | --- | --- | --- |
| `AI_GUARDRAILS` *(Lead Topic)* | **AI Guardrails** | Safe AI agents, input filters, PII/data privacy, prompt-injection defense, JSON schema checks, hallucination prevention, human-in-the-loop approvals, spend caps, audit logs, and pre-launch testing | Owns a high-trust, high-urgency category where founders hire experienced builders before scaling AI |
| `BUILD_FOR_BUSINESS` | **How I Build Through AI for Businesses** | Real workflow architectures, trigger-to-action breakdowns, failure-handling patterns, ROI-first engineering decisions | Proves Aftab builds reliable systems, not toy demos |
| `AUTOMATION_GUIDE` | **Business Automation Guides** | Practical SME, agency, and e-commerce playbooks: what to automate first, data privacy boundaries, human-in-the-loop guardrails, team SOPs | Earns bookmarks/saves from operators who want clear execution steps |
| `MODEL_GUIDANCE` | **AI Models Knowledge & Guidance** | Crisp executive briefs on which AI model to use and when (ChatGPT vs Claude vs Gemini vs Perplexity vs local models), cost reality, evals, and reliability tradeoffs | Establishes trusted advisory judgment before buyers overspend |
| `CONSULTING_POSITIONING` | **Hiring & Consulting Positioning** | High-trust, non-spammy soft CTAs explaining how founders engage Aftab for AI audits, workflow mapping, and custom automation builds (direct LinkedIn DM keyword) | Converts quiet readers into qualified inbound conversations |
| `PERSONAL_BRAND` | **Personal Brand Building in the AI Era** | Sharp founder POV, building in public, practical leadership, learning discipline, and career leverage in the AI era | Builds human trust, differentiation, and profile visits |

---

## 2. Option A Weekly Cadence (`1 High-Impact Post/Day` — 4 Images + 3 Text/Week)

Live analytics proved posting 3–6×/day cannibalized impressions (`14–35` impr/post vs `380` impr on a standalone text post). The automation now publishes **exactly 1 high-impact post/day** at **`06:30 PM PKT`** (`13:30 UTC` — prime overlap for **US East Coast `08:30 AM EST`, UK `01:30 PM`, EU `02:30 PM`, GCC `05:30 PM`, and PKT `06:30 PM`**; `cron: "27 13 * * *"` UTC backup; `cron-job.org`: `30 18 * * *` `Asia/Karachi`) with a **12-hour spacing guard**, **30-day duplicate ID cooldown**, **zero outbound links in post bodies**, and **`.md` auto-link sanitization**:

| Day | Format | Pillar & Focus | CTA Rule |
| --- | --- | --- | --- |
| **Mon** | **Text-Only** | **`DEEP_STACK`** — `LangGraph`, `MCP`, `LangSmith`, myth-busting | Genuine discussion question |
| **Tue** | **Image Design** (`saas_framework`) | **`ENG_GUARDRAILS`** — CTOs, founders, architecture & guardrails | Technical question |
| **Wed** | **Image Design** (`portrait_brief`) | **`LOCAL_BIZ_ROI`** — HVAC, plumbing, roofing speed-to-lead & approvals | **1 calm soft CTA line** |
| **Thu** | **Text-Only** | **`WEEKLY_OFFER`** — Calm *"How I Can Help"* availability summary | Profile Services / DM invite |
| **Fri** | **Image Design** (`model_comparison`) | **`ENG_GUARDRAILS`** — 3-column engineering comparison matrix | Technical question |
| **Sat** | **Text-Only** | **`PERSONAL_BRAND`** — Build-in-Public / honest practitioner lesson | Discussion question |
| **Sun** | **Image Design** (`portrait_brief`) | **`LOCAL_BIZ_ROI`** — Dental, med spa, B2B ops intake & booking safeguards | **1 calm soft CTA line** |

**Approved rotating hashtags:** `#AIAgents #LangChain #LangGraph #LangSmith #AIGuardrails #AIAutomation #MCP #n8n #AgenticAI` (clean plain `#Hashtags`, never `{hashtag|#|...}`).

*Note:* The legacy 6 pillars remain supported in `scripts/linkedin_content_bank.py` for history compatibility. `state/linkedin_history.json` enforces both a **30-day duplicate post-ID block** and recent-topic avoidance in `generate_executive_post()`.

---

## 3. Locked Visual & Editorial Style (Zero Mascots — Approved for All Future Posts)

All LinkedIn visual posts use **natural LinkedIn post proportions (`1080 px` wide, NOT restricted to `1080×1080`, targeting balanced portrait/feed proportions up to `~1080×1350`+ based on content)** with **eye-catching, normal, balanced spacing** between lines and boxes (zero cramped collisions, zero artificially stretched blank voids inside cards!) following `STYLE_GUIDE.md` obsidian tokens (`#050507` + 3 ambient radial glows + `64×64` blueprint grid, `#0D141D` cards with `2px` cyan / `#E5B82A` featured borders, `Archivo Black` + `Inter` + `JetBrains Mono`) and prominently feature Aftab's **5 rotating approved transparent-edge avatars** (`assets/avatars/aftab_avatar_01..04_*.png` + `assets/aftab_portrait_cutout.png`) on **every image post**, harmonized with obsidian mist + smooth **shoulder-side & lower-edge fade**, **cyan (`#38BDF8`) + warm gold (`#FACC15`) rim glow**, zero hard frames, zero eyebrow pills/slot counters, zero Contra references, and unified **`AI Agent, Automation & Consultant`** branding:

1. **`portrait_brief` (`1080 px` wide, natural portrait height)** — Upper-middle centered hero cutout (`480 px` tall) with smooth shoulder-side & bottom fade and cyan/gold rim glow. Compact dark pill (`"AFTAB HUSSAIN"` / `"AI AGENT | AUTOMATION | CONSULTANT"`) over the lower chest/collar area without covering the face, above bold `Archivo Black` headline, cyan glow accent, balanced `#0D141D` numbered cards (`28px` padding, `20px` gaps), and exact `1:1` `AI With Aftab` logo footer.
2. **`saas_framework` (`1080 px` wide, natural height)** — Asymmetric obsidian hero with bold `Archivo Black` headline/subtitle on the left and prominent shoulder-faded portrait cutout (`344 px` tall) above Card 01, blue→cyan vertical connector rail (`01 → 04`) into balanced `#0D141D` cards (`29px` title, `28px` body, `32px` padding, `24px` gaps, gold featured border on card #1), and `AI With Aftab` logo footer.
3. **`model_comparison` (`1080 px` wide, natural height)** — Asymmetric obsidian hero with bold `Archivo Black` headline/subtitle on the left (`#F9DF50` glowing accent) and prominent shoulder-faded portrait cutout (`344 px` tall) above the `#0D141D` 3-column comparison matrix (`#06090E` header, yellow/cyan pills, bold `26px` `Inter` text, balanced `32px` row padding), and `AI With Aftab` logo footer.
4. **`text_only` (Native LinkedIn Post)** — Pure plain-English thought leadership posts with tight, clean spacing (consecutive single-newline numbered lists, zero excessive blank gaps, zero jargon, easy to read on mobile).

### Why `1080×1350` (4:5)?
Portrait 4:5 cards occupy the maximum vertical feed space on LinkedIn mobile without clipping, while remaining crisp and balanced on desktop.

---

## 4. Non-Negotiable Quality Standards (Enforced in Code)

Every post — whether generated live by Gemini/Groq or pulled from `scripts/linkedin_content_bank.py` — passes `validate_linkedin_post()`:

1. **Banned AI Cliché Filter:** Automatically rejects any post containing:
   - `"game-changer"`, `"game changer"`, `"revolutionize"`, `"revolutionary"`, `"unlock the power"`, `"delve"`, `"in today's fast-paced world"`, `"unleash"`, `"skyrocket"`, `"let's dive in"`, `"ever-evolving landscape"`, `"tapestry"`, `"beacon"`, `"supercharge"`, `"magic bullet"`, `"secret hack"`.
2. **Zero Fabricated Proof:** Prompts and validators forbid fake revenue claims, invented client counts, unverified ROI percentages, or fabricated testimonials. Example patterns like `"made $100k"` or `"our client grew 10x"` are rejected.
3. **Strict Count-Match Validation:** Any heading, subtitle, or opening hook that claims a number (e.g., `"3-step playbook"`, `"4 checks"`, `"5 rules"`) must exactly match the item count in the rendered card (`items`) and numbered list in the commentary.
4. **LinkedIn `little` Text Safety:** `scripts/linkedin_publisher.py` escapes all 15 reserved LinkedIn `little` text characters (`\ | { } @ [ ] ( ) < > # * _ ~`) inside body copy so posts are never silently truncated mid-sentence, while keeping trailing `#Hashtag` tags clean and unescaped so they render as clickable native LinkedIn hashtags (never `{hashtag|#|Tag}`).
5. **No Raw Markdown Artifacts:** Strips or blocks `**bold**` syntax because LinkedIn renders raw asterisks.
6. **Hashtag Restraint:** 3–5 relevant executive hashtags max, placed cleanly at the end.

---

## 5. Free $0 Setup Guide — Official LinkedIn Developer App (Personal Profile)

> **Security Rule:** NEVER paste your `LINKEDIN_ACCESS_TOKEN` or Client Secret in chat, commits, issues, or `.md` files. Store them strictly inside **GitHub Secrets** (and optionally a local `.env` which is gitignored).

### Step 1: Create Your Free LinkedIn Developer App (3 minutes)
1. Sign in to [LinkedIn Developers — My Apps](https://www.linkedin.com/developers/apps).
2. Click **Create app**.
3. Fill in:
   - **App name:** `Aftab Executive Autopost` (or your personal brand name).
   - **LinkedIn Page:** Link an existing company page you admin (LinkedIn requires associating a Page even when posting to your personal profile — creating a free LinkedIn Page for `AI With Aftab` takes 2 minutes if you don't already have one).
   - **App logo:** Upload `assets/ai_with_aftab_logo.png`.
4. Check the Legal Agreement box and click **Create app**.

### Step 2: Enable Both Free Self-Serve Products (1 minute)
Open your new app → **Products** tab and request/add these two instant self-serve products (no manual approval wait, $0 forever):
1. **Share on LinkedIn** → grants `w_member_social` (create posts & upload images on your personal profile).
2. **Sign In with LinkedIn using OpenID Connect** → grants `openid` and `profile` (lets `check_linkedin.py` fetch your `urn:li:person:...` identifier cleanly).

Confirm both show as **Added products** before moving on.

### Step 3: Generate Your Free Access Token (2 minutes)
Use LinkedIn's official free built-in **OAuth 2.0 Token Generator** (no local redirect server needed):
1. Go to [LinkedIn Developer OAuth 2.0 Tools](https://www.linkedin.com/developers/tools/oauth/token-generator).
2. Select your app from the dropdown.
3. Check **exactly** these 3 scopes:
   - `openid`
   - `profile`
   - `w_member_social`
4. Click **Request access token**, review the consent screen for your personal profile, and approve.
5. Copy the generated token directly to a temporary password manager note (do **not** paste it in chat).

*Note on expiry:* Self-serve LinkedIn OAuth access tokens typically last **60 days**. Set a calendar reminder every **50–55 days** to regenerate the token in OAuth 2.0 Tools and update the single GitHub Secret `LINKEDIN_ACCESS_TOKEN` (2 minutes total, $0 forever).

### Step 4: Discover Your `LINKEDIN_PERSON_URN` Safely (1 minute)
Put `LINKEDIN_ACCESS_TOKEN=...` in your local gitignored `.env` file (or pass it temporarily in your local shell environment), then run:

```powershell
python scripts/check_linkedin.py
```

The diagnostic **never prints your token**. It calls `GET https://api.linkedin.com/v2/userinfo`, verifies your scopes/token health, and prints:
- Account owner name
- `LINKEDIN_PERSON_URN=urn:li:person:<YOUR_ID>`

### Step 5: Save Secrets in GitHub (1 minute)
Open your repository:
`https://github.com/aftabhussa/aiwithaftab-autopost` → **Settings → Secrets and variables → Actions → New repository secret**

Add these **2 new secrets** (reuse your existing `GEMINI_API_KEY` — no extra key needed!):

| GitHub Secret Name | Value |
| --- | --- |
| `LINKEDIN_ACCESS_TOKEN` | Token from LinkedIn OAuth 2.0 Tools |
| `LINKEDIN_PERSON_URN` | Exact `urn:li:person:...` output from `check_linkedin.py` |

*(Optional: delete `LINKEDIN_ACCESS_TOKEN` from your local `.env` once saved in GitHub Secrets.)*

### Step 6: Run Your First Test
1. Go to GitHub **Actions** → **Executive LinkedIn Autopost (Free)** → **Run workflow**.
2. First run with `mode: dry-run` and `count: 3` → inspect previews under `docs/linkedin/`.
3. Once happy with the tone and visual polish, run `mode: live` for 1 test post on your real LinkedIn profile.
4. Confirm it renders cleanly (image crisp, no truncated parentheses, clickable hashtags), then let the schedule run at `~09:27 AM`, `~02:27 PM`, and `~07:27 PM PKT`.

---

## 6. High-Leverage Human Habits (15 Minutes/Day)

Automation ensures steady executive authority. Inbound client trust happens in the comments and DMs:
1. **Reply inside the first 60 minutes** to every thoughtful comment — expand the point rather than posting "Thanks!".
2. **Comment on 5 relevant founder/operator posts/day** (no pitch, just crisp practical perspective).
3. **Keep your LinkedIn Profile Featured section sharp:**
   - Card 1: Short intro on who you help & what you build (`AI Audits · Custom Workflows · Automation Systems`).
   - Card 2: A short summary of your core offers (`AI Audits · Custom Workflows · Team SOPs`).
   - Card 3: One real working system walkthrough (for example, your $0 automated publishing stack or a sanitized architecture breakdown).
4. **DM Conversion Flow:** When someone comments or sends your DM keyword (e.g., `AUDIT` or `WORKFLOW`), ask 2 qualifying questions about their current bottleneck before proposing a short scoping call or simple project brief.

---

## 7. API Maintenance Note
LinkedIn deprecates versioned REST API headers (`Linkedin-Version: YYYYMM`) roughly 12 months after release. This repository defaults to `202611` (supported until November 2027). When LinkedIn rotates versions next year, update `LINKEDIN_API_VERSION` in `.github/workflows/linkedin_autopost.yml` (no code changes needed).
