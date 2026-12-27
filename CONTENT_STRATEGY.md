# High-End Social Media Content Strategy — Aftab Hussain (`@aiwithaftab`)

**Positioning:** AI Agent, Automation & Consultant (`AI AGENT | AUTOMATION | CONSULTANT`)  
**Visual Design System (PERMANENT — Updated 2026-12-27):** Daily feed is **mostly built on Aftab's 2 flagship styles** at `1080×1350` (`4:5`) in `scripts/render_styles.py`:
- **5/10 image slots — Hiring Cyan+Gold Circuit theme** (`hiring_cyan_gold_hero` with exact suit portrait `assets/avatars/aftab_hiring_suit.png` on **Slot 02**, plus 4 full-width no-avatar `hiring_cyan_gold` cards).
- **3/10 image slots — Electric-Blue HUD theme** (`electric_blue_hud_hero` with exact smiling blazer+phone portrait `assets/avatars/aftab_hud_phone.png` on **Slot 07**, plus 2 full-width no-avatar `electric_blue_hud` cards).
- **2/10 contrast slots:** `dark_gold_executive` (no avatar, Slot 10) + `isometric_emerald_light` (no avatar, Slot 15) + **3** white `breaking_news_text` briefs + **2** Urdu Reels.
**Portrait rule:** NEVER generate any new avatar and **do NOT use `avatar_3d_royal_blue.png`**. Reuse ONLY Aftab's exact uploaded portraits. All no-avatar cards use `_fit_big_rows()` (up to `42/34`) with tight spacing and crisp borders. Zero Contra references.  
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

## 2. Daily 15-Post Algorithm & Authority Architecture (`9:00 AM–11:00 PM PKT`)

Each post rotates both **visual style** AND **strategic growth angle** (`SAVE_MAGNET`, `AUTHORITY_TAKE`, `COST_REALITY`, `CLIENT_BLUEPRINT`, `SHARE_WORTHY_INSIGHT`, `DEBATE_HOOK`) so every slot drives a distinct algorithm signal:

| Slot (PKT) | Format | Pillar | Primary Algorithm Signal |
| --- | --- | --- | --- |
| **01** (`09:23`) | `hiring_cyan_gold` (no avatar — cyan+gold circuit) | **AI Guardrails** | **Saves** |
| **02** (`10:23`) | `hiring_cyan_gold_hero` *(★ Hiring Post + suit portrait)* | **AI Income & 2027** *(post #1)* | **Follows & Trust** |
| **03** (`11:23`) | `breaking_news_text` (Roman Urdu FB text + IG News Card) | **AI Guardrails** | **Shares & Reach** |
| **04** (`12:23`) | `electric_blue_hud` (no avatar — electric-blue HUD) | AI Automation | **Saves** |
| **05** (`13:23`) | `hiring_cyan_gold` (no avatar — cyan+gold circuit) | **AI Income & 2027** *(post #2)* | **Saves & DMs** |
| **06** (`14:23`) | **Urdu Voiceover Reel #1** *(voice queue / Gemini)* | **AI Guardrails** | **Discovery / Reach** |
| **07** (`15:23`) | `electric_blue_hud_hero` *(★ HUD Post + blazer/phone)* | AI Tools | **Saves & Shares** |
| **08** (`16:23`) | `breaking_news_text` (Roman Urdu FB text + IG News Card) | AI Business | **Comments & Reach** |
| **09** (`17:23`) | `hiring_cyan_gold` (no avatar — cyan+gold circuit) | **AI Guardrails** | **Shares (broad reach)** |
| **10** (`18:23`) | `dark_gold_executive` (no avatar — dark gold variety) | AI Learning | **Follows & Leads** |
| **11** (`19:23`) | **Urdu Voiceover Reel #2** *(locked pro style)* | **AI Income & 2027** *(mandatory Reel!)* | **Discovery / Followers** |
| **12** (`20:23`) | `breaking_news_text` (Roman Urdu FB text + IG News Card) | **AI Guardrails** | **Debate Comments** |
| **13** (`21:23`) | `electric_blue_hud` (no avatar — electric-blue HUD) | AI Business | **Saves** |
| **14** (`22:23`) | `hiring_cyan_gold` (no avatar — cyan+gold circuit) | **AI Guardrails** | **Credibility & Saves** |
| **15** (`23:23`) | `isometric_emerald_light` (no avatar — emerald contrast) | **AI Income & 2027** *(post #3)* | **Saves & Follows** |

---

## 3. Non-Negotiable Quality Rules (Enforced in Code)
- **Zero hype clichés** (banned: *"game-changer"*, *"revolutionize"*, *"unlock the power"*, *"in today's fast-paced world"*, *"WAIT! 3-SEC HOOK"*).
- **Zero fabricated stats** (no fake revenue numbers, client counts, or invented testimonials).
- **Exact count integrity** (`_fix_mismatched_counts` ensures headings like `"3-part framework"` always match card count).
- **Clean mobile readability:** short 1–2 line paragraphs, strong line-1 hook, sharp A-vs-B / opinion question at the end.
- **Permanent visual lock:** Mostly **Hiring Cyan+Gold Circuit (`5/10` image slots)** + **Electric-Blue HUD (`3/10` image slots)** using ONLY exact uploaded portraits (`aftab_hiring_suit.png` Slot 02, `aftab_hud_phone.png` Slot 07). Do **NOT** use `avatar_3d_royal_blue.png` and never generate new avatars.
- **No spam:** 15 distinct staggered hourly slots driven by **`cron-job.org` (`0 9-23 * * *` `Asia/Karachi`)**, with **0** repeated RSS news URLs and **0** repeated consecutive styles.

---

## 4. High-ROI Weekly Human Habits (15 Minutes/Week)
Automation brings **consistency & reach** — **your real presence converts followers into clients:**
1. **Reply to every comment** inside the first 60 minutes on your two daily Reels (`2:23 PM` & `7:23 PM PKT`) and your two flagship portrait posts (`10:23 AM` & `3:23 PM PKT`).
2. **Pin 3 anchor posts** on both FB & IG:
   - *Who I am & how I help businesses with AI*
   - *Best free AI stack / starting roadmap*
   - *1 real working automation demo* (like this \$0 GitHub autopost system!)
3. **Once a week, check Insights** → double down on the top 2 saved/shared topics and mention them in DMs/Stories.
4. **Update your bio CTA** to point straight to a direct DM keyword (e.g., *"DM 'AUTOMATE' for a free workflow check"*).
