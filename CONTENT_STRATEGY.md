# High-End Social Media Content Strategy — Aftab Hussain (`@aiwithaftab`)

**Positioning:** AI Agent, Automation & Consultant (`AI AGENT | AUTOMATION | CONSULTANT`)  
**Visual Design System (PERMANENT — Updated 2026-12-27):** Strictly use the **4 approved `@aiwithaftab` themes** at `1080×1350` (`4:5`) in `scripts/render_styles.py`: `dark_gold_executive`, `royal_blue_tech`, `isometric_emerald_light`, `electric_blue_hud` (+ clean white `breaking_news_text` brief with circular headshot). **Real-photo fade rule (4 slots/day — 1 unique photo per theme):**
- **Slot 01 (`09:23`):** `electric_blue_hud_photo` (`assets/avatars/aftab_polo_hud.png`)
- **Slot 02 (`10:23`):** `dark_gold_executive_hero` (`assets/avatars/aftab_navy_kurta_gold.png`)
- **Slot 05 (`13:23`):** `isometric_emerald_photo` (`assets/avatars/aftab_mustard_laptop.png`)
- **Slot 09 (`17:23`):** `royal_blue_tech_photo` (`assets/avatars/aftab_black_kurta_blue.png`)
All remaining **6 image slots/day** stay full-width, big-font, tight-spacing cards with no photo. **NEVER generate any new avatar and do NOT use `avatar_3d_royal_blue.png`.** Zero Contra references.  
**Goal:** Maximum followers, saves, shares, comments, and qualified consulting DMs on Facebook (`AI With Aftab`) & Instagram (`@aiwithaftab`) — powered **100% automatically for \$0/month**.

---

## 1. Content Pillars (Why People Follow You)

| Pillar | Weight | What You Own | Audience Benefit |
| --- | :---: | --- | --- |
| **AI Guardrails** *(Primary)* | **40% (6/15/day)** | Prompt injection, RAG grounding, PII privacy, human-in-the-loop, JSON validation, cost caps, evals, audit logs | Builds executive trust & positions you as a production AI Consultant |
| **AI Income & 2027** *(Mandatory)* | **27% (3 posts + 1 Reel/day)** | Step-by-step ways to make money with AI, how to get into AI in 2027, realistic earning potential ladder *(NO 100% claims!)* | Drives highest saves, shares & discovery reach honestly |
| **AI for Business** | 13% (2/15) | Lead capture, support triage, SOPs, sales ops, real ROI | Attracts founders & consulting clients |
| **AI Tools & Models** | 7% (1/15) | Practical picks, free vs paid reality, which model & when | Stops tool overwhelm & wasted subscriptions |
| **AI Learning** | 7% (1/15) | Frameworks, prompting, RAG, evals, roadmaps for students & pros | Turns viewers into confident builders |
| **AI Automation Skills** | 7% (1/15) | Webhooks, APIs, JSON, AI agents, zero-budget cloud bots | Proves hands-on engineering credibility |

---

## 2. Daily Audience-First Growth Architecture *(Updated 2026-12-30 After Live Meta Insights Audit)*

Data showed **spoken Urdu Reels drove real discovery** (`89` unique viewers & `2` saves on IG for `0:22` `ENTER AI IN 2027`), while silent `6s` Motion MP4s only got `1` unique viewer on FB. Therefore:

### A. 4 Bold Static Faded-Photo Designs/Day (`daily_autopost.yml` — `11:23, 14:23, 18:23, 21:23 PKT`)
| Slot (PKT) | Visual Design | Topic Focus | Algorithm Goal |
| --- | --- | --- | --- |
| **01** (`11:23`) | `electric_blue_hud_photo` *(polo fade)* | **Free GitHub Repos & Growing AI Tools** | **Saves & Shares** |
| **02** (`14:23`) | `dark_gold_executive_hero` *(navy kurta fade)* | **How AI Agents Work & Video Editing (Antigravity/Claude/ChatGPT)** | **Shares & Follows** |
| **03** (`18:23`) | `isometric_emerald_photo` *(mustard laptop fade)* | **AI Income Streams & Daily Office Routine** | **Comments & DMs** |
| **04** (`21:23`) | `royal_blue_tech_photo` *(black kurta fade)* | **New AI Model Feature Launches & Copy-Paste Prompts** | **Follows & Saves** |

### B. 2 Spoken Cloned-Voice Urdu Reels/Day (`voice_queue_reels.yml` — `1:43 PM & 8:43 PM PKT`)
- Strictly consumes unused WAV + JSON pairs in `assets/voice_queue/` (`reel_04..reel_09` ready!) — 3-layer zero-repeat lock, auto-stops cleanly when queue completes.

### 4-Part Hook & Follow-Conversion Formula (Enforced in `ai_generator.py`)
1. **Line 1 Hook:** Specific time saved, pain point, or curiosity contrast *(never `"Most people..."` or dry jargon)*.
2. **Saveable Body:** Tight numbered steps, real repo/tool names, or copy-paste prompt workflow.
3. **Value-Driven Follow Trigger:** Recurring daily promise tied to **`@aiwithaftab`**.
4. **Comment Magnet:** Easy 1-word keyword (`REPO`, `2027`, `GUIDE`) or A-vs-B poll (`A: ChatGPT / B: Claude`).

### Technical Guards
- **Zero-Repeat Lock:** `60`-post title window, `used_ids` tracking, caption-opener dedupe, `4`-set rotating hashtags/pillar.
- **Zero Outbound URLs in Captions:** Source links go in the **first Facebook comment**.
- **Exact Handle Lock:** `@ai_with_aftab` automatically converted to **`@aiwithaftab`**.

---

## 3. Non-Negotiable Quality Rules (Enforced in Code)
- **Zero hype clichés** (banned: *"game-changer"*, *"revolutionize"*, *"unlock the power"*, *"in today's fast-paced world"*, *"WAIT! 3-SEC HOOK"*).
- **Zero fabricated stats** (no fake revenue numbers, client counts, or invented testimonials).
- **Exact count integrity** (`_fix_mismatched_counts` ensures headings like `"3-part framework"` always match card count).
- **Clean mobile readability:** short 1–2 line paragraphs, strong line-1 hook, sharp A-vs-B / opinion question at the end.
- **Permanent visual lock:** 4 unique real-photo fade slots/day (`Slots 01, 02, 05, 09` — 1 per theme), plus 6 full-width no-photo big-font cards. Do **NOT** use `avatar_3d_royal_blue.png` and never generate new avatars.
- **No spam:** 15 distinct staggered hourly slots driven by **`cron-job.org` (`0 9-23 * * *` `Asia/Karachi`)**, with **0** repeated RSS news URLs and **0** repeated consecutive styles.

---

## 4. High-ROI Weekly Human Habits (15 Minutes/Week)
Automation brings **consistency & reach** — **your real presence converts followers into clients:**
1. **Reply to every comment** inside the first 60 minutes on your two daily Reels (`2:23 PM` & `7:23 PM PKT`) and your hero-portrait post (`10:23 AM PKT`).
2. **Pin 3 anchor posts** on both FB & IG:
   - *Who I am & how I help businesses with AI*
   - *Best free AI stack / starting roadmap*
   - *1 real working automation demo* (like this \$0 GitHub autopost system!)
3. **Once a week, check Insights** → double down on the top 2 saved/shared topics and mention them in DMs/Stories.
4. **Update your bio CTA** to point straight to a direct DM keyword (e.g., *"DM 'AUTOMATE' for a free workflow check"*).
