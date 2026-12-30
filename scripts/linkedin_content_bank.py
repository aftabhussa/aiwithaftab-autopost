"""
Executive LinkedIn Content Bank & Quality Validators for Aftab Hussain (@aiwithaftab).

Covers 6 authority pillars (lead focus: AI_GUARDRAILS + 5 supporting pillars):
  0. AI_GUARDRAILS           — Primary topic: safe AI agents, privacy, approvals, evals, failure stops
  1. BUILD_FOR_BUSINESS      — Real workflow architectures, failure handling, ROI-first builds
  2. AUTOMATION_GUIDE        — SME / agency / e-commerce playbooks, privacy, guardrails, SOPs
  3. MODEL_GUIDANCE          — Which AI model to use & when, cost reality, evals, reliability
  4. CONSULTING_POSITIONING  — High-trust, non-spammy soft CTAs (direct DM keyword)
  5. PERSONAL_BRAND          — Sharp founder POV, building in public, leadership lessons

Enforces strict anti-cliche, no-fake-claims, ASCII-image-field, and exact count-match checks.
"""

from __future__ import annotations

import re
from typing import Dict, List, Optional, Tuple

LINKEDIN_PILLARS: Dict[str, Dict[str, str]] = {
    "ENG_GUARDRAILS": {
        "label": "ENGINEERING & GUARDRAILS",
        "accent": "#29C5E6",
        "hashtags": "#AIGuardrails #AIAgents #LangGraph #MCP",
    },
    "LOCAL_BIZ_ROI": {
        "label": "OPERATIONS & ROI",
        "accent": "#E5B82A",
        "hashtags": "#AIAutomation #n8n #AIAgents #AIGuardrails",
    },
    "DEEP_STACK": {
        "label": "AGENT ARCHITECTURE",
        "accent": "#0E9EF8",
        "hashtags": "#LangChain #LangGraph #AgenticAI #LangSmith #AIAgents",
    },
    "WEEKLY_OFFER": {
        "label": "AVAILABILITY & AUDITS",
        "accent": "#29C5E6",
        "hashtags": "#AIAutomation #AIAgents #AIGuardrails #AgenticAI",
    },
    "AI_GUARDRAILS": {
        "label": "AI GUARDRAILS",
        "accent": "#29C5E6",
        "hashtags": "#AIGuardrails #AIAgents #AIAutomation #LangGraph",
    },
    "BUILD_FOR_BUSINESS": {
        "label": "BUILD FOR BUSINESS",
        "accent": "#1D4ED8",
        "hashtags": "#AIAutomation #AIAgents #LangGraph #n8n",
    },
    "AUTOMATION_GUIDE": {
        "label": "AUTOMATION GUIDE",
        "accent": "#0F766E",
        "hashtags": "#AIAutomation #n8n #AIGuardrails #AIAgents",
    },
    "MODEL_GUIDANCE": {
        "label": "MODEL GUIDANCE",
        "accent": "#B45309",
        "hashtags": "#AIAgents #LangChain #LangSmith #AgenticAI",
    },
    "CONSULTING_POSITIONING": {
        "label": "AI CONSULTING",
        "accent": "#1E3A8A",
        "hashtags": "#AIAutomation #AIAgents #AIGuardrails #n8n",
    },
    "PERSONAL_BRAND": {
        "label": "FOUNDER POV",
        "accent": "#334155",
        "hashtags": "#AgenticAI #AIAgents #AIAutomation #LangGraph",
    },
}

PILLAR_ORDER: List[str] = [
    "ENG_GUARDRAILS",
    "LOCAL_BIZ_ROI",
    "DEEP_STACK",
    "WEEKLY_OFFER",
    "AI_GUARDRAILS",
    "BUILD_FOR_BUSINESS",
    "MODEL_GUIDANCE",
    "CONSULTING_POSITIONING",
    "AUTOMATION_GUIDE",
    "PERSONAL_BRAND",
]

BANNED_CLICHES: Tuple[str, ...] = (
    "game-changer",
    "game changer",
    "revolutionize",
    "revolutionizing",
    "revolutionary",
    "unlock the power",
    "unlock your potential",
    "unlock ",
    "delve",
    "in today's fast-paced world",
    "in todays fast-paced world",
    "fast-paced digital world",
    "unleash",
    "skyrocket",
    "let's dive in",
    "lets dive in",
    "here's the truth:",
    "heres the truth:",
    "dm me 'ai'",
    'dm me "ai"',
    "ever-evolving landscape",
    "tapestry",
    "beacon of",
    "supercharge",
    "magic bullet",
    "secret hack",
    "mind-blowing",
    "paradigm shift",
    "day 1 of",
    "day x of 30",
    "i am learning",
    "i'm learning",
    "currently transitioning",
    "studying ai",
    "taking a course",
)

# Catch fabricated vanity metrics like "made $100k", "client grew 10x", "saved 500 hours/week"
SUSPICIOUS_CLAIM_PATTERNS: Tuple[re.Pattern[str], ...] = (
    re.compile(r"\b(made|earned|generated|added)\s+\$\s?\d{2,}[kKmMbB]?\b", re.IGNORECASE),
    re.compile(r"\bour client\s+(grew|increased|boosted|made|saved)\s+\d+", re.IGNORECASE),
    re.compile(r"\bsaved\s+\d{3,}\s+hours?\s*(a|per|/)\s*week\b", re.IGNORECASE),
    re.compile(r"\b(10x|50x|100x)\s+(your\s+)?(revenue|sales|income|roi)\b", re.IGNORECASE),
    re.compile(r"\b(dozens|hundreds|thousands)\s+of\s+(growing\s+)?(clients|companies|businesses|brands|agencies|founders|startups)\b", re.IGNORECASE),
    re.compile(r"\b\d{2,}\+\s+(clients|companies|businesses|brands|audits)\b", re.IGNORECASE),
    re.compile(r"\btestimonial\b|\bcase study proved\b", re.IGNORECASE),
)

COUNT_CLAIM_RE = re.compile(
    r"(?<!/\s)(?<!/)\b([2-9]|1[0-2])(\s*[-]?\s*(?:[a-z]+\s+){0,2})"
    r"(step|part|rule|check|layer|stage|pillar|principle|mistake|question|filter|habit|lesson|criteria|criterion|option|model|signal|shift|point|way|move|phase|guardrail|item|tool|tip)s?\b",
    flags=re.IGNORECASE,
)

# Normalize smart punctuation on Pillow image fields so TTF fonts never render tofu boxes
_ASCII_MAP = str.maketrans({
    "\u2018": "'",
    "\u2019": "'",
    "\u201c": '"',
    "\u201d": '"',
    "\u2013": "-",
    "\u2014": "-",
    "\u2026": "...",
    "\u00a0": " ",
    "\u2022": "-",
    "\u00b7": "|",
    "\u2192": "->",
})


def to_ascii_clean(text: str) -> str:
    """Normalize punctuation and strip non-ASCII glyphs for crisp Pillow font rendering."""
    normalized = str(text or "").translate(_ASCII_MAP)
    cleaned = normalized.encode("ascii", errors="ignore").decode("ascii")
    return re.sub(r"\s+", " ", cleaned).strip()


def find_banned_cliches(text: str) -> List[str]:
    lower = text.lower()
    return [phrase for phrase in BANNED_CLICHES if phrase in lower]


def find_suspicious_claims(text: str) -> List[str]:
    hits: List[str] = []
    for pat in SUSPICIOUS_CLAIM_PATTERNS:
        m = pat.search(text)
        if m:
            hits.append(m.group(0))
    return hits


def find_count_mismatches(texts: List[str], actual_count: int) -> List[Tuple[str, int, int]]:
    """Return list of (matched_phrase, claimed_count, actual_count) for mismatches."""
    if actual_count <= 0:
        return []
    mismatches: List[Tuple[str, int, int]] = []
    for t in texts:
        if not t:
            continue
        for m in COUNT_CLAIM_RE.finditer(t):
            claimed = int(m.group(1))
            if claimed != actual_count:
                mismatches.append((m.group(0), claimed, actual_count))
    return mismatches


def fix_mismatched_counts(text: str, actual_count: int) -> str:
    """Replace mismatched item-count claims (e.g. '4-step playbook') with actual_count."""
    if actual_count <= 0 or not text:
        return text

    def _repl(match: re.Match) -> str:
        claimed = int(match.group(1))
        if claimed == actual_count:
            return match.group(0)
        suffix = match.group(0)[len(match.group(1)):]
        return f"{actual_count}{suffix}"

    return COUNT_CLAIM_RE.sub(_repl, text)


def validate_linkedin_post(post: dict) -> List[str]:
    """Return list of quality errors; empty list means the post passes every executive gate."""
    errors: List[str] = []
    required = ("id", "pillar", "card_style", "badge", "title", "highlight", "subtitle", "items", "post_text")
    for k in required:
        if k not in post or post[k] in (None, "", []):
            errors.append(f"Missing required field: {k}")
    if errors:
        return errors

    if post["pillar"] not in LINKEDIN_PILLARS:
        errors.append(f"Unknown pillar: {post['pillar']}")

    items = post["items"]
    if not isinstance(items, list) or len(items) < 2 or len(items) > 5:
        errors.append(f"Expected 2-5 items, got {len(items) if isinstance(items, list) else type(items).__name__}")
        return errors

    # Check visual fields for ASCII cleanliness
    combined_visual = " ".join([
        str(post["badge"]),
        str(post["title"]),
        str(post["highlight"]),
        str(post["subtitle"]),
    ])
    for entry in items:
        if isinstance(entry, (list, tuple)):
            combined_visual += " " + " ".join(str(x) for x in entry)
        else:
            combined_visual += " " + str(entry)

    post_text = str(post["post_text"]).strip()
    full_text = f"{combined_visual}\n{post_text}"

    # 1. Zero clichés
    cliches = find_banned_cliches(full_text)
    if cliches:
        errors.append(f"Contains banned cliches: {', '.join(cliches)}")

    # 1b. Do not promote external marketplace names like Contra in posts
    if re.search(r"\bcontra\b", full_text, flags=re.IGNORECASE):
        errors.append("Contains unwanted 'Contra' reference")

    # 2. Zero fake claims
    claims = find_suspicious_claims(full_text)
    if claims:
        errors.append(f"Contains suspicious unverified claim: {', '.join(claims)}")

    # 3. Exact count-match check on visual headline fields (and subtitle)
    mismatches = find_count_mismatches(
        [str(post["title"]), str(post["highlight"]), str(post["subtitle"])],
        len(items),
    )
    if mismatches:
        detail = "; ".join(f"'{p}' claims {c} but items={a}" for p, c, a in mismatches)
        errors.append(f"Count mismatch: {detail}")

    # 4. Also check first 2 non-empty lines of post_text if it opens with a numbered promise
    opening_lines = [ln.strip() for ln in post_text.splitlines() if ln.strip()][:2]
    # Only enforce on numbered headings inside opening lines when the post uses the card items
    text_mismatches = find_count_mismatches(opening_lines, len(items))
    if text_mismatches:
        # Allow if post_text itself contains matching numbered list markers (1., 2., ...)
        numbered_in_body = len(re.findall(r"(?m)^\s*(?:0?[1-9])\s*[.)-]\s+", post_text))
        for phrase, claimed, actual in text_mismatches:
            if numbered_in_body != claimed:
                errors.append(f"Opening text count mismatch: '{phrase}' claims {claimed} (card items={actual}, body numbered={numbered_in_body})")

    # 5. Raw markdown bold artifacts break LinkedIn formatting
    if "**" in post_text:
        errors.append("Contains raw markdown '**' bold markers (LinkedIn renders literal asterisks)")

    # 6. LinkedIn API commentary max length is 3000 chars; target executive sweet spot 400-2400 chars
    if len(post_text) < 280:
        errors.append(f"post_text too short ({len(post_text)} chars, min 280)")
    if len(post_text) > 2600:
        errors.append(f"post_text too long ({len(post_text)} chars, max 2600 before hashtags)")

    # 7. Card style sanity
    if post.get("card_style") not in ("portrait_brief", "saas_framework", "model_comparison", "text_only"):
        errors.append(f"Unknown card_style: {post.get('card_style')}")

    return errors


# ------------------------------------------------------------------------------
# Handcrafted Executive Content Bank (15 evergreen posts, 3 per pillar)
# ------------------------------------------------------------------------------
EXECUTIVE_CONTENT_BANK: List[dict] = [
    # --- BONUS SCHEDULED FRESH TOPICS (Verified + High-Authority) ---
    {
        "id": "li_bonus_01",
        "pillar": "DEEP_STACK",
        "card_style": "text_only",
        "badge": "LANGSMITH EVALS",
        "title": "TRACE VS EVAL GAP",
        "highlight": "3 EVAL LOOP STEPS",
        "subtitle": "Nearly 90% trace agents. Only 52% actually evaluate them before shipping.",
        "items": [
            ("SAVE TRACES", "Capture real messy inputs, tool calls, and silent failures from production runs."),
            ("BUILD DATASET", "Turn 30 to 50 recurring edge cases into a repeatable regression test set."),
            ("SCORE CHANGES", "Run deterministic code checks first, then scoped LLM-as-a-judge checks."),
        ],
        "cta": "DISCUSS @AIWITHAFTAB",
        "post_text": (
            "Nearly 90% of teams trace their AI agents. Only 52% actually evaluate them.\n\n"
            "According to LangChain's State of Agent Engineering report (~89% observability vs 52% offline evals), most teams can see when an agent breaks - they just cannot prove a fix didn't break something else.\n\n"
            "Tracing shows you yesterday's mistake. Evaluation prevents tomorrow's regression.\n\n"
            "A practical 3-step LangSmith loop closes the gap without enterprise bloat:\n"
            "1. Save real traces: Collect messy customer messages, failed tool calls, and edge cases from live runs.\n"
            "2. Build a small dataset: Group 30 to 50 realistic scenarios into a fixed test set you re-run on every change.\n"
            "3. Score with code first: Use deterministic checks for schemas, routing, and math - reserve LLM-as-a-judge strictly for tone or completeness.\n\n"
            "My rule stays simple: no prompt or graph update ships on vibes alone.\n\n"
            "Are you already running offline evals on your agents, or still debugging strictly from traces?"
        ),
    },
    {
        "id": "li_bonus_02",
        "pillar": "ENG_GUARDRAILS",
        "card_style": "saas_framework",
        "badge": "ARCHITECTURE",
        "title": "AGENTEXECUTOR IS DEAD",
        "highlight": "3 MIDDLEWARE HOOKS",
        "subtitle": "Replace scattered prompt rules with deterministic middleware checkpoints.",
        "items": [
            ("BEFORE MODEL", "Strip PII, normalize text, and inject strict dynamic policy rules upfront."),
            ("WRAP TOOLS", "Enforce Pydantic schemas, RBAC scopes, step limits, and human approval gates."),
            ("AFTER MODEL", "Check citations, banned phrasing, and output format before any send."),
        ],
        "cta": "DISCUSS @AIWITHAFTAB",
        "post_text": (
            "Legacy AgentExecutor loops didn't fail because models were weak.\n\n"
            "They failed because every safety rule lived scattered across giant prompts, ad-hoc try/except blocks, and fragile callbacks.\n\n"
            "Modern agent middleware moves control into 3 predictable lifecycle hooks:\n"
            "1. Before-model hook: Clean untrusted text, redact sensitive fields, and trim bloated context before calling the API.\n"
            "2. Tool-call hook: Validate every argument with Pydantic, block unauthorized writes, cap retries, and pause for human approval on high-risk actions.\n"
            "3. After-model hook: Run deterministic policy checks on format, tone, and required fields before results leave the graph.\n\n"
            "The model handles ambiguity. Middleware handles enforcement.\n\n"
            "If you migrated off AgentExecutor, which guardrail was the biggest relief to move into middleware?"
        ),
    },
    {
        "id": "li_bonus_03",
        "pillar": "ENG_GUARDRAILS",
        "card_style": "model_comparison",
        "badge": "COST ROUTING",
        "title": "SMART MODEL ROUTING",
        "highlight": "3 COMPLEXITY TIERS",
        "subtitle": "Single-model agents burn budget sending simple triage to frontier models.",
        "table_headers": ("TIER", "BEST TASK TYPE", "COST TRAP"),
        "items": [
            ("FAST TIER", "Intent tagging, extraction, simple triage", "Too weak for multi-step logic"),
            ("BALANCED", "Drafting, summaries, scoped tool calls", "Overkill for yes/no routing"),
            ("REASONING", "Hard planning, edge cases, code fixes", "Slow and expensive per run"),
        ],
        "cta": "DISCUSS @AIWITHAFTAB",
        "post_text": (
            "Sending every intake message to a flagship reasoning model is like taking a freight truck to buy milk.\n\n"
            "Single-model agents quietly burn budget and add unnecessary latency on routine steps. Smart routing fixes that by matching task complexity to 3 clear tiers:\n"
            "1. Fast tier: Handle classification, intent tagging, spam checks, and clean field extraction at a fraction of the cost and latency.\n"
            "2. Balanced tier: Handle standard drafting, ticket summaries, and bounded single-loop tool calls once inputs are structured.\n"
            "3. Reasoning tier: Escalate only when confidence drops, multi-step conflicts appear, or complex code/planning is actually required.\n\n"
            "Put a plain deterministic router in front of the models, trace token spend in LangSmith, and keep every escalation measurable.\n\n"
            "Do your production workflows route by task complexity, or still run one default model end-to-end?"
        ),
    },
    # --- SLOT 1: ENG_GUARDRAILS (Engineering & Guardrails for CTOs / founders) ---
    {
        "id": "li_eng_01",
        "pillar": "ENG_GUARDRAILS",
        "card_style": "saas_framework",
        "badge": "AI GUARDRAILS",
        "title": "INDIRECT INJECTION",
        "highlight": "3 MIDDLEWARE DEFENSES",
        "subtitle": "Treat every PDF, email, and web snippet as untrusted input.",
        "items": [
            ("STRIP MARKUP", "Sanitize hidden text and comments before content enters model context."),
            ("SPLIT TOOLS", "Isolate read-only parsing tools from write, email, or payment actions."),
            ("SCHEMA GATE", "Validate every tool call with Pydantic types and deterministic code rules."),
        ],
        "cta": "DISCUSS @AIWITHAFTAB",
        "post_text": (
            "Most teams defend their chat box and forget the document parser.\n\n"
            "An agent that reads vendor PDFs, support emails, or scraped web pages is exposed to indirect prompt injection. Hidden text inside an invoice footer can quietly tell the model to change a payout flag, skip a check, or exfiltrate CRM notes.\n\n"
            "Keyword filters miss rephrased instructions. Reliable systems move enforcement out of the prompt and into middleware hooks:\n"
            "1. Strip markup: Remove hidden text and untrusted HTML before content reaches model context.\n"
            "2. Split tools: Separate read-only parsing tools from write, send, or billing permissions.\n"
            "3. Schema gate: Validate every tool argument with Pydantic models and deterministic code checks.\n\n"
            "The model suggests. Deterministic code decides.\n\n"
            "Where does untrusted text enter your workflows today without strict tool separation?"
        ),
    },
    {
        "id": "li_eng_02",
        "pillar": "ENG_GUARDRAILS",
        "card_style": "model_comparison",
        "badge": "SYSTEM DESIGN",
        "title": "RELIABLE AI SPLIT",
        "highlight": "70 / 20 / 10 SPLIT",
        "subtitle": "Fragile prompt wrappers fail in production. Put each job in the right layer.",
        "table_headers": ("LAYER", "OWNS THIS WORK", "FAILS IF SKIPPED"),
        "items": [
            ("70% CODE", "Math, dates, routing, Pydantic schemas, retries", "Silent drift and broken APIs"),
            ("20% AGENT", "Triage, extraction, drafting inside strict scopes", "Unbounded loops and risk"),
            ("10% HUMAN", "Pricing, refunds, urgent calls, final approvals", "Lost trust and bad sends"),
        ],
        "cta": "DISCUSS @AIWITHAFTAB",
        "post_text": (
            "Teams often ask a language model to do jobs that plain Python already solves with 100% accuracy.\n\n"
            "Fragile prompt wrappers fail in production because there is no boundary between reasoning and execution. My default architecture follows a 3-layer split:\n"
            "1. 70% deterministic code: Math, dates, routing, Pydantic validation, retries, and spend caps.\n"
            "2. 20% scoped agent: Reading messy messages, summarizing notes, and choosing from approved tools.\n"
            "3. 10% human approval: Pricing quotes, refunds, legal replies, and urgent escalations.\n\n"
            "Pair that with continuous LangSmith evals before shipping changes, and debugging turns from guesswork into engineering.\n\n"
            "Which part of your current workflow is still sitting inside a prompt that really belongs in plain code?"
        ),
    },
    # --- SLOT 2: LOCAL_BIZ_ROI (Business pain & ROI — 1 calm soft CTA/day) ---
    {
        "id": "li_biz_roi_01",
        "pillar": "LOCAL_BIZ_ROI",
        "card_style": "portrait_brief",
        "badge": "SPEED TO LEAD",
        "title": "STOP MISSED JOBS",
        "highlight": "3 FIXES UNDER 60S",
        "subtitle": "Missed evening inquiry -> fast triage, slot hold, and dispatcher alert.",
        "items": [
            ("INSTANT REPLY", "Respond under 60 seconds when a homeowner submits a form or misses a call."),
            ("SMART TRIAGE", "Collect unit type, zip code, and urgency before your team calls back."),
            ("SAFE APPROVAL", "Route emergencies straight to on-call tech. Hold pricing for human review."),
        ],
        "cta": "SEE SERVICES ON PROFILE",
        "post_text": (
            "At 8:40 PM, a homeowner with a dead AC fills out three quote forms.\n\n"
            "Before: That lead sits in an inbox until 9:00 AM. By morning, the first company that replied already booked the visit.\n\n"
            "After, 3 simple workflow checks close the gap:\n"
            "1. Instant reply: Respond in under 60 seconds so the homeowner knows a real team saw the request.\n"
            "2. Smart triage: Ask three short questions (issue type, zip code, urgency) and check real calendar openings.\n"
            "3. Safe approval: Escalate true emergencies to your on-call tech while pricing and discounts wait for your team.\n\n"
            "No guesswork. No double-booked vans. No voicemail leaks after hours.\n\n"
            "If slow follow-up or after-hours intake is leaking jobs, happy to share the architecture."
        ),
    },
    {
        "id": "li_biz_roi_02",
        "pillar": "LOCAL_BIZ_ROI",
        "card_style": "portrait_brief",
        "badge": "CLINIC OPS",
        "title": "CLEAN PATIENT INTAKE",
        "highlight": "3 BOOKING SAFEGUARDS",
        "subtitle": "Manual forms and double-bookings -> checked slots and staff-reviewed replies.",
        "items": [
            ("SLOT CHECK", "Verify provider hours, room availability, and buffer times before confirming."),
            ("INTAKE SYNC", "Turn messy form notes into clean checklists without manual copy-paste."),
            ("STAFF GATE", "Flag medical questions, quotes, or reschedules for front-desk approval."),
        ],
        "cta": "DM 'WORKFLOW' TO TALK",
        "post_text": (
            "Front-desk teams at dental clinics and med spas rarely lose bookings because of poor service.\n\n"
            "They lose them between missed calls, manual intake forms, and back-and-forth texts while checking open rooms.\n\n"
            "Here are 3 booking safeguards that keep schedules full without risking mistakes:\n"
            "1. Slot check: Confirm provider hours and buffer times directly against the real calendar before holding a spot.\n"
            "2. Intake sync: Organize patient form notes cleanly so staff stop retyping details into two systems.\n"
            "3. Staff gate: Keep pricing quotes, sensitive questions, and final confirmations with your front desk.\n\n"
            "Faster intake builds trust while keeping your team firmly in control.\n\n"
            "If slow follow-up or manual intake is leaking bookings, happy to share the architecture."
        ),
    },
    # --- SLOT 3: DEEP_STACK (Deep stack authority — text-only) ---
    {
        "id": "li_stack_01",
        "pillar": "DEEP_STACK",
        "card_style": "text_only",
        "badge": "DEEP STACK",
        "title": "PICK THE RIGHT LAYER",
        "highlight": "3 AGENT PATTERNS",
        "subtitle": "Match the framework strictly to how predictable the workflow actually is.",
        "items": [
            ("CREATE_AGENT", "Bounded single-loop tool calling with strict middleware hooks and retry caps."),
            ("LANGGRAPH", "Stateful graphs with branches, persistence, and human-in-the-loop interrupts."),
            ("DEEP AGENTS", "Long-horizon research or coding with scoped context files and sandbox rules."),
        ],
        "cta": "DISCUSS @AIWITHAFTAB",
        "post_text": (
            "Picking the heaviest agent framework is the fastest way to debug nondeterminism.\n\n"
            "Not every workflow needs autonomous planning. Match the abstraction strictly to how predictable the process actually is:\n"
            "1. LangChain create_agent: Best for bounded, single-loop tool calling where the task finishes in a few steps and middleware hooks enforce input, output, and retry limits.\n"
            "2. LangGraph stateful graphs: Best for production business flows that require explicit branches, typed state, persistence across pauses, and human-in-the-loop interrupts before irreversible writes.\n"
            "3. Deep Agents (AGENTS and SKILL markdown specs): Best for long-horizon research, code, or multi-artifact workflows where scoped context files, sub-task delegation, and sandbox boundaries keep reasoning focused.\n\n"
            "My default engineering rule stays boring: 70% deterministic code, 20% scoped agent, 10% human approval - backed by continuous LangSmith evals before any prompt or graph change ships.\n\n"
            "If a simple router plus two typed Python functions solves the job, skip the autonomous loop entirely.\n\n"
            "What triggered your team to move from a single agent loop to an explicit stateful graph?"
        ),
    },
    {
        "id": "li_stack_02",
        "pillar": "DEEP_STACK",
        "card_style": "text_only",
        "badge": "TOOL SAFETY",
        "title": "MCP TOOL SAFETY",
        "highlight": "3 HARD BOUNDARIES",
        "subtitle": "Never give one agent shared read and write credentials to production systems.",
        "items": [
            ("READ VS WRITE", "Split lookup tools from send, delete, refund, or booking mutations."),
            ("LEAST PRIVILEGE", "Scope every API token to the single table, inbox, or folder required."),
            ("CIRCUIT BREAKER", "Enforce max steps, token budgets, and LangSmith alerts on every run."),
        ],
        "cta": "DISCUSS @AIWITHAFTAB",
        "post_text": (
            "Connecting ten MCP tools to one autonomous agent looks impressive in a demo.\n\n"
            "In production, one ambiguous instruction turns shared credentials into a silent incident.\n\n"
            "Three hard boundaries keep tool-calling agents predictable:\n"
            "1. Read vs write separation: Lookup tools run automatically. Any tool that sends an email, modifies a booking, issues a refund, or updates billing requires a separate gate and human approval.\n"
            "2. Least-privilege RBAC: Scope every token to the exact table, inbox, or folder the task needs - never an admin master key.\n"
            "3. Cost and loop circuit breakers: Set strict step limits, retry caps, daily API spend ceilings, and LangSmith tracing alerts so stuck graphs stop loudly instead of silently burning budget.\n\n"
            "Reliable AI is 70% deterministic code, 20% scoped agent, and 10% human approval.\n\n"
            "Which write action in your workflows would you never let an agent execute without a human interrupt?"
        ),
    },
    # --- WEEKLY OFFER: Calm availability post (Thursdays Slot 03 ONLY) ---
    {
        "id": "li_offer_01",
        "pillar": "WEEKLY_OFFER",
        "card_style": "text_only",
        "badge": "AVAILABILITY",
        "title": "HOW I CAN HELP",
        "highlight": "3 CORE BUILDS",
        "subtitle": "Practical AI systems and guardrails built for reliability, not hype.",
        "items": [
            ("AI GUARDRAILS", "Audit prompts, tool scopes, Pydantic schemas, and human approval gates."),
            ("LEAD WORKFLOWS", "Speed-to-lead triage, intake sync, and after-hours routing for service teams."),
            ("AGENT SYSTEMS", "Custom Python, n8n, LangGraph, MCP, and LangSmith eval pipelines."),
        ],
        "cta": "SEE SERVICES ON PROFILE",
        "post_text": (
            "I keep my sales posts rare so the feed stays focused on real engineering.\n\n"
            "Here is the quick summary of what I build and audit for founders, local service businesses, clinics, and B2B ops teams:\n"
            "1. AI Guardrails & Audits: Review existing automations for prompt injection gaps, loose tool permissions, missing schema checks, and runaway API costs.\n"
            "2. Lead & Intake Automation: Build under-60-second follow-up, call/form triage, calendar slot checks, and front-desk approval gates (built for HVAC, roofing, plumbing, dental, and med spas).\n"
            "3. Custom Agent Systems: Architect production workflows with Python, Pydantic, n8n, LangChain, LangGraph, MCP, and continuous LangSmith evals.\n\n"
            "My build standard never changes: 70% deterministic code, 20% scoped agent, 10% human approval.\n\n"
            "If you want a practical audit or a reliable workflow built without hype, check Services on my profile or send me a DM with WORKFLOW or GUARDRAIL."
        ),
    },
    # --- LEAD PILLAR: AI_GUARDRAILS (6 posts — images + text + comparison!) ---
    {
        "id": "li_guard_01",
        "pillar": "AI_GUARDRAILS",
        "card_style": "saas_framework",
        "badge": "AI GUARDRAILS",
        "title": "AI GUARDRAIL STACK",
        "highlight": "4 SAFETY LAYERS",
        "subtitle": "Never connect an AI agent straight to customers or live data without checks.",
        "items": [
            ("INPUT FILTER", "Block sensitive IDs, passwords, and weird prompt tricks before the AI runs."),
            ("SCHEMA CHECK", "Force strict JSON output so broken text never crashes downstream tools."),
            ("POLICY GATE", "Run simple code rules for tone, banned words, limits, and exact counts."),
            ("HUMAN REVIEW", "Send refunds, legal replies, or low-confidence cases to a real person."),
        ],
        "cta": "DM 'GUARDRAIL' TO DISCUSS",
        "post_text": (
            "An AI agent without guardrails is a mistake waiting to happen.\n\n"
            "Before you let AI touch emails, leads, or live tools, add these 4 simple safety layers:\n"
            "1. Input filter: Remove client passwords, IDs, and card numbers before sending data to AI.\n"
            "2. Schema check: Ask for strict JSON fields so messy replies never break your apps.\n"
            "3. Policy gate: Check length, tone, banned words, and facts using plain code rules.\n"
            "4. Human review: Keep a person approving refunds, pricing, and risky client messages.\n\n"
            "Strong guardrails let your team move fast without losing customer trust.\n\n"
            "Which safety layer is missing from your current AI workflow?"
        ),
    },
    {
        "id": "li_guard_02",
        "pillar": "AI_GUARDRAILS",
        "card_style": "portrait_brief",
        "badge": "AI GUARDRAILS",
        "title": "BEFORE AN AI ACTS",
        "highlight": "3 SAFETY CHECKS",
        "subtitle": "A fast AI agent is useless if one wrong click hurts your clients or budget.",
        "items": [
            ("LEAST ACCESS", "Give the agent only the one folder, tool, or scope it truly needs."),
            ("SPEND CAP", "Set hard daily token and API dollar limits so loops cannot drain funds."),
            ("STOP BUTTON", "Keep clear logs and a one-step pause switch for every live automation."),
        ],
        "cta": "DM 'GUARDRAIL' TO DISCUSS",
        "post_text": (
            "Before turning on any AI agent in your business, check 3 basic rules.\n\n"
            "If any answer is no, keep it in draft mode until you fix it:\n"
            "1. Least access: Only grant the exact permission needed. Never hand over full admin keys.\n"
            "2. Spend cap: One stuck loop can burn API credit fast. Set hard monthly and daily alerts.\n"
            "3. Stop button: Log every action and make it easy for your team to pause the agent in seconds.\n\n"
            "Good AI consulting is not just about making agents work. It is about keeping them safe when things go wrong.\n\n"
            "If you want a quick check on your AI agent guardrails, DM me GUARDRAIL."
        ),
    },
    {
        "id": "li_guard_03",
        "pillar": "AI_GUARDRAILS",
        "card_style": "text_only",
        "badge": "AI GUARDRAILS",
        "title": "WHY AI AGENTS FAIL",
        "highlight": "3 MISSING RULES",
        "subtitle": "Most failures happen because teams skip simple limits before launch.",
        "items": [
            ("NO LIMITS", "The agent gets vague goals instead of clear allowed and blocked actions."),
            ("NO TEST SET", "Teams ship after one happy demo instead of testing 10 messy inputs."),
            ("NO FALLBACK", "When the model is unsure, it guesses instead of asking a human."),
        ],
        "cta": "DM 'GUARDRAIL' TO DISCUSS",
        "post_text": (
            "Most AI agent demos look great on a slide and break in real work.\n\n"
            "The model is rarely the main problem. Usually 3 simple guardrails are missing:\n"
            "1. Clear limits: Write down exactly what the AI is allowed to do and what it must never do.\n"
            "2. Real tests: Test 10 messy past emails or briefs before launch, not one clean example.\n"
            "3. Safe fallback: If the AI is unsure or data is missing, stop and ask a human instead of guessing.\n\n"
            "Teams trust AI when it behaves predictably on bad days, not just good days.\n\n"
            "Which one of these 3 checks would save your team the most headaches right now?"
        ),
    },
    {
        "id": "li_guard_04",
        "pillar": "AI_GUARDRAILS",
        "card_style": "model_comparison",
        "badge": "AI GUARDRAILS",
        "title": "AI GUARDRAIL TYPES",
        "highlight": "4-CHECK FIELD GUIDE",
        "subtitle": "Use the right safety check for the exact risk your workflow faces.",
        "items": [
            ("INPUT RULES", "Block PII, secrets & bad prompts", "Stops leaks before model runs"),
            ("OUTPUT CHECK", "Validate JSON, counts & tone", "Catches wrong format & claims"),
            ("HUMAN GATE", "Approve refunds, quotes & sends", "Adds slight delay for high trust"),
            ("SPEND + LOGS", "API caps, retries & audit trail", "Prevents silent loop bills"),
        ],
        "table_headers": ("GUARDRAIL", "WHAT IT STOPS", "KEY TRADEOFF"),
        "cta": "DM 'GUARDRAIL' TO DISCUSS",
        "post_text": (
            "Not every AI task needs the same guardrail.\n\n"
            "Match your safety check to the real business risk:\n"
            "1. Input rules: Strip phone numbers, IDs, and passwords before calling any AI API.\n"
            "2. Output checks: Verify JSON fields, exact counts, and banned words with plain code.\n"
            "3. Human gate: Require one-click approval for money, legal replies, or public promises.\n"
            "4. Spend caps and logs: Cap API usage and record every run so issues are easy to trace.\n\n"
            "Light tasks need light checks. Risky actions need hard stops.\n\n"
            "Where are you adding human approval inside your AI workflows right now?"
        ),
    },
    {
        "id": "li_guard_05",
        "pillar": "AI_GUARDRAILS",
        "card_style": "text_only",
        "badge": "AI GUARDRAILS",
        "title": "DATA PRIVACY RULES",
        "highlight": "3 SAFE HABITS",
        "subtitle": "Help your team use AI safely without leaking customer information.",
        "items": [
            ("STRIP IDS", "Remove names, emails, CNIC, and bank info before pasting prompts."),
            ("BUSINESS TIER", "Use API or business settings that do not train on your inputs."),
            ("APPROVED LIST", "Give staff 2 cleared tools so nobody uses random free apps."),
        ],
        "cta": "DM 'GUARDRAIL' TO DISCUSS",
        "post_text": (
            "Telling your team not to use AI does not keep your data safe.\n\n"
            "People still use it quietly on personal accounts. Set 3 plain privacy rules instead:\n"
            "1. Strip personal details: Never paste client names, ID numbers, passwords, or payment info.\n"
            "2. Use business terms: Pick API or team plans that opt out of training on your company data.\n"
            "3. Share an approved list: Name the 2 tools cleared for work so staff stop guessing.\n\n"
            "Clear rules beat strict bans because your team actually follows them.\n\n"
            "Does your team already have a one-page AI safety rule sheet?"
        ),
    },
    {
        "id": "li_guard_06",
        "pillar": "AI_GUARDRAILS",
        "card_style": "portrait_brief",
        "badge": "AI GUARDRAILS",
        "title": "STOP BAD AI ANSWERS",
        "highlight": "3 SIMPLE FIXES",
        "subtitle": "Reduce made-up facts and wrong claims before anything reaches a client.",
        "items": [
            ("SOURCE ONLY", "Tell the AI to answer only from your attached docs or live facts."),
            ("SAY UNKNOWN", "Allow 'Not found in source' so the model stops inventing answers."),
            ("VERIFY NUMBERS", "Double-check prices, dates, and counts in code or by hand."),
        ],
        "cta": "DM 'GUARDRAIL' TO DISCUSS",
        "post_text": (
            "AI models hate leaving blanks. If you do not give them an exit, they guess.\n\n"
            "Here are 3 simple guardrails to cut made-up answers fast:\n"
            "1. Ground on real sources: Feed only verified company docs, FAQs, or live links into the prompt.\n"
            "2. Allow 'I do not know': Explicitly tell the AI to flag missing info instead of filling gaps.\n"
            "3. Verify hard facts: Always check prices, dates, links, and counts with code or a human eye.\n\n"
            "Accuracy builds trust far faster than speed alone.\n\n"
            "How do you double-check AI output before sending it to a client?"
        ),
    },

    # --- PILLAR 1: BUILD_FOR_BUSINESS (3 posts) ---
    {
        "id": "li_build_01",
        "pillar": "BUILD_FOR_BUSINESS",
        "card_style": "saas_framework",
        "badge": "SYSTEM ARCHITECTURE",
        "title": "RELIABLE AI WORKFLOW",
        "highlight": "4-LAYER BUILD PATTERN",
        "subtitle": "Most business automations fail because they skip validation and fallback routing.",
        "items": [
            ("01 | TRIGGER", "Webhook, form submit, or scheduled cron pulls clean structured input."),
            ("02 | AI STEP", "LLM returns strict JSON schema only - never freeform prose to downstream apps."),
            ("03 | GUARDRAIL", "Code checks required fields, length limits, and policy rules before acting."),
            ("04 | FALLBACK", "Low-confidence or failed calls route to a human queue with full error logs."),
        ],
        "table_headers": ("LAYER", "ROLE", "FAILURE FIX"),
        "cta": "BUILD RELIABLE SYSTEMS | @AIWITHAFTAB",
        "post_text": (
            "Most teams blame the AI model when a business automation breaks.\n\n"
            "Nine times out of ten, the model was fine. The architecture around it was missing.\n\n"
            "When I build an AI workflow for a business, I structure it as a 4-layer system:\n\n"
            "1. Trigger layer: Collect clean, predictable inputs via webhook, form, or schedule. Garbage input guarantees noisy output.\n"
            "2. AI layer: Ask the model for strict JSON with explicit keys. Downstream tools should never parse conversational paragraphs.\n"
            "3. Guardrail layer: Run plain deterministic code to verify required fields, count integrity, banned words, and formatting.\n"
            "4. Fallback layer: If an API times out or confidence drops, fail gracefully into a human review queue and log the payload.\n\n"
            "Notice how little of that depends on chasing the newest model release.\n\n"
            "Reliable operations come from boring engineering wrapped around capable models.\n\n"
            "Where do your current automations break most often: input quality, prompt drift, or silent API failures?"
        ),
    },
    {
        "id": "li_build_02",
        "pillar": "BUILD_FOR_BUSINESS",
        "card_style": "portrait_brief",
        "badge": "BUILD BREAKDOWN",
        "title": "ZERO-DOLLAR OPS STACK",
        "highlight": "3 PARTS, NO BLOAT",
        "subtitle": "You rarely need an expensive enterprise suite to automate recurring publishing or reporting.",
        "items": [
            ("SCHEDULER", "GitHub Actions cron runs reliably on a set timetable with full execution logs."),
            ("LOGIC + RENDER", "Small Python scripts fetch RSS/data, enforce rules, and generate branded assets."),
            ("STATE + AUDIT", "Versioned JSON history in Git prevents duplicate runs and preserves rollback."),
        ],
        "cta": "AI SYSTEMS CONSULTANT | @AIWITHAFTAB",
        "post_text": (
            "Founders often ask whether they need four paid automation subscriptions before shipping their first internal workflow.\n\n"
            "Usually, the answer is no.\n\n"
            "Before paying recurring SaaS seats, I map every lightweight workflow onto 3 components:\n\n"
            "1. A predictable scheduler (GitHub Actions works well for daily or weekly jobs with clear run logs).\n"
            "2. Small, readable Python scripts that handle fetching, validation, formatting, and API calls.\n"
            "3. A simple state file in version control so the system remembers what already ran and never duplicates work.\n\n"
            "That exact pattern runs our own multi-channel publishing workflow at minimal ongoing infrastructure cost.\n\n"
            "Paid tools make total sense when non-technical staff need drag-and-drop editing every day. Otherwise, simple code is cheaper to maintain and easier to debug.\n\n"
            "What recurring task in your business still justifies paying for a bloated software seat?"
        ),
    },
    {
        "id": "li_build_03",
        "pillar": "BUILD_FOR_BUSINESS",
        "card_style": "saas_framework",
        "badge": "ROI-FIRST DESIGN",
        "title": "BEFORE YOU AUTOMATE",
        "highlight": "3-GATE AUDIT CHECK",
        "subtitle": "Automating a messy manual habit just produces mistakes faster.",
        "items": [
            ("01 | FREQUENCY", "Does this task happen daily or weekly with consistent inputs?"),
            ("02 | CLARITY", "Can a new hire execute it from a 1-page SOP without guessing?"),
            ("03 | BLAST RADIUS", "If the output is wrong once, can a human catch or reverse it easily?"),
        ],
        "cta": "AUDIT FIRST, BUILD SECOND | @AIWITHAFTAB",
        "post_text": (
            "Automating a broken process does not save time.\n\n"
            "It just moves the confusion upstream and makes it harder to notice.\n\n"
            "Before writing a single prompt or connecting a webhook, I run every candidate workflow through 3 gates:\n\n"
            "1. Frequency: High-volume, repeatable work pays back fast. Rare edge cases usually stay manual.\n"
            "2. Clarity: If your own team cannot write the decision rules on one page, an LLM will improvise the wrong ones.\n"
            "3. Blast radius: Internal drafts and triage are great early candidates. Unreviewed billing, legal replies, and outbound promises are not.\n\n"
            "Pick the boring, high-frequency task with clear inputs and low downside.\n\n"
            "Ship that cleanly, earn trust from your team, then widen the scope.\n\n"
            "Which workflow on your team passes all three gates right now?"
        ),
    },

    # --- PILLAR 2: MODEL_GUIDANCE (3 posts) ---
    {
        "id": "li_model_01",
        "pillar": "MODEL_GUIDANCE",
        "card_style": "model_comparison",
        "badge": "EXECUTIVE BRIEF",
        "title": "WHICH AI MODEL",
        "highlight": "5-OPTION FIELD GUIDE",
        "subtitle": "Stop paying for every subscription. Match the workload to the right tool.",
        "items": [
            ("ChatGPT", "All-round planning, voice, brainstorming", "Verify factual links before publishing"),
            ("Claude", "Long-form writing, nuance, code edits", "Watch context limits on giant repos"),
            ("Gemini", "Google Workspace, long docs, multimodal", "Keep prompts tight for crisp tone"),
            ("Perplexity", "Cited web research & vendor checks", "Read primary sources, not just summaries"),
            ("Local Models", "Private internal data & offline drafts", "Hardware cost & lower top-end reasoning"),
        ],
        "table_headers": ("MODEL", "BEST WORKLOAD", "EXECUTIVE WATCHOUT"),
        "cta": "SAVE THIS BRIEF | @AIWITHAFTAB",
        "post_text": (
            "Most teams do not have an AI capability problem.\n\n"
            "They have a model-routing problem.\n\n"
            "One subscription rarely wins every task, and buying five seats for everyone wastes budget without lifting output quality.\n\n"
            "Here is the practical 5-option guide I share with founders and ops leads:\n\n"
            "1. ChatGPT: Solid daily generalist for structured planning, quick drafts, and live voice thinking. Always double-check factual links.\n"
            "2. Claude: Strong default for clear writing, code refactoring, and policy-sensitive editing where tone matters.\n"
            "3. Gemini: Best fit when your team lives in Google Docs/Drive or processes very long PDFs, audio, and video context.\n"
            "4. Perplexity: Useful first stop for cited web research and comparing vendors quickly — still open the source link before citing publicly.\n"
            "5. Local models (e.g., open-weight runtimes): Worth considering when strict data residency matters more than peak reasoning.\n\n"
            "Pick one primary model for daily work, one specialist for research or privacy, and review usage quarterly.\n\n"
            "Which single model covers the largest share of your team's real work right now?"
        ),
    },
    {
        "id": "li_model_02",
        "pillar": "MODEL_GUIDANCE",
        "card_style": "portrait_brief",
        "badge": "COST REALITY",
        "title": "MODEL EVALS MATTER",
        "highlight": "3 SIMPLE CHECKS",
        "subtitle": "Public leaderboards rarely tell you how a model behaves on your real client inputs.",
        "items": [
            ("REAL SAMPLES", "Test 10 messy past inputs from your own inbox, docs, or CRM."),
            ("FAILURE MODES", "Count hallucinations, tone slips, and broken JSON formatting."),
            ("COST PER TASK", "Compare token cost plus human cleanup minutes, not API price alone."),
        ],
        "cta": "TEST BEFORE YOU SWITCH | @AIWITHAFTAB",
        "post_text": (
            "Benchmark charts on social feeds are entertaining.\n\n"
            "They are also terrible buying guides for an actual business.\n\n"
            "Before switching your team or production workflow to a newly released model, run 3 lightweight checks:\n\n"
            "1. Pull 10 real, messy inputs from your actual operations (support emails, raw briefs, PDF invoices). Clean toy prompts hide weaknesses.\n"
            "2. Score failure modes directly: Did it invent facts? Break your JSON schema? Drift into stiff corporate tone?\n"
            "3. Measure total cost per task: API tokens are often tiny compared to the minutes your team spends fixing bad drafts.\n\n"
            "A slightly more expensive model that needs zero rework almost always beats a cheaper model that forces manual editing.\n\n"
            "Evaluation does not need a research lab. A clean spreadsheet with 10 real cases gives you better judgment than a dozen hype threads.\n\n"
            "How does your team test a new AI model before rolling it out?"
        ),
    },
    {
        "id": "li_model_03",
        "pillar": "MODEL_GUIDANCE",
        "card_style": "model_comparison",
        "badge": "BUDGET GUIDE",
        "title": "FREE VS PAID AI",
        "highlight": "3-TIER SPEND MAP",
        "subtitle": "Only upgrade seats when a clear bottleneck eats real weekly hours.",
        "items": [
            ("FREE TIER", "Individual drafts, research & testing", "Rate limits & weaker privacy defaults"),
            ("SEAT PLAN", "Daily operators, writers & engineers", "Review unused seats every 60 days"),
            ("API + CODE", "Repeatable team workflows & pipelines", "Add spend caps & prompt logging"),
        ],
        "table_headers": ("TIER", "WHEN IT MAKES SENSE", "KEY GUARDRAIL"),
        "cta": "SPEND ON ROI | @AIWITHAFTAB",
        "post_text": (
            "A simple rule keeps AI software budgets sane:\n\n"
            "Never pay for curiosity. Pay for removed bottlenecks.\n\n"
            "Here is the 3-tier spend map I recommend to small businesses and agencies:\n\n"
            "1. Free tier: Fine for solo exploration, early prompting practice, and low-volume drafting using non-sensitive data.\n"
            "2. Paid seat plans: Worth it for people using AI every day on core deliverables, especially when stronger models and business privacy terms apply.\n"
            "3. API billing: Often far cheaper and cleaner than extra seats once a task runs automatically on a schedule or connects to your CRM.\n\n"
            "Set monthly budget alerts on API keys from day one, and audit team seat activity every two months.\n\n"
            "Are most of your AI costs currently going to daily operators, unused seats, or automated API workflows?"
        ),
    },

    # --- PILLAR 3: CONSULTING_POSITIONING (3 posts) ---
    {
        "id": "li_consult_01",
        "pillar": "CONSULTING_POSITIONING",
        "card_style": "portrait_brief",
        "badge": "WORKING WITH ME",
        "title": "WHAT AN AI AUDIT",
        "highlight": "3-PART DELIVERABLE",
        "subtitle": "Clarity before code. Know which workflows belong in AI and which should stay human.",
        "items": [
            ("WORKFLOW MAP", "Pinpoint repetitive bottlenecks across leads, support, content, and ops."),
            ("BUILD PRIORITY", "Rank opportunities by implementation effort, privacy risk, and reliability."),
            ("ACTION ROADMAP", "Walk away with concrete specs your team can run - or hire me to build."),
        ],
        "cta": "DM 'AUDIT' TO DISCUSS",
        "post_text": (
            "Most founders do not need a vague strategy deck about the future of AI.\n\n"
            "They need to know which two workflows to automate this month, what data should stay off public models, and how to ship without adding operational risk.\n\n"
            "That is why every consulting engagement I run starts with a focused 3-part AI audit:\n\n"
            "1. Workflow map: We trace where hours actually leak across lead handling, onboarding, reporting, and client delivery.\n"
            "2. Priority filter: Each idea is scored on repeatability, data privacy exposure, and ease of human review.\n"
            "3. Concrete roadmap: Clear tool choices, architecture notes, and build specs you can hand to your own team — or have me implement.\n\n"
            "Zero hype, zero bloated retainers for tools you will never touch.\n\n"
            "If you are a founder or agency operator exploring AI automation this quarter, DM me AUDIT for a brief fit check."
        ),
    },
    {
        "id": "li_consult_02",
        "pillar": "CONSULTING_POSITIONING",
        "card_style": "saas_framework",
        "badge": "CONSULTING FIT",
        "title": "WHEN TO HIRE HELP",
        "highlight": "3 CLEAR SIGNALS",
        "subtitle": "Do not outsource prematurely. Hire an AI builder once the pain is concrete.",
        "items": [
            ("01 | REPEATABLE PAIN", "Your team repeats the same copy-paste or reporting task every week."),
            ("02 | TOOL SPRAWL", "Staff use 4 different AI apps with zero shared SOPs or quality checks."),
            ("03 | SHIPPED GAP", "You already have ideas on paper, but internal bandwidth keeps stalling builds."),
        ],
        "cta": "DM 'WORKFLOW' TO DISCUSS",
        "post_text": (
            "Honest advice from an AI consultant:\n\n"
            "Not every company should hire external AI help yet.\n\n"
            "If your team has not documented its core operations or only wants to experiment with prompts, stay lightweight and learn internally first.\n\n"
            "Bringing in a dedicated consultant usually makes sense when 3 signals show up:\n\n"
            "1. Repeatable pain: The same manual triage, content, or reporting step shows up on your team calendar every single week.\n"
            "2. Tool sprawl: People are pasting business data into random personal accounts with no SOPs or review standards.\n"
            "3. Execution gap: You know what should be built, but your ops lead does not have the engineering time to ship and harden it.\n\n"
            "If two or more of those sound familiar, I help founders scope practical builds, set guardrails, and deploy working systems.\n\n"
            "Send a DM with WORKFLOW if you want an honest second pair of eyes on your bottleneck."
        ),
    },
    {
        "id": "li_consult_03",
        "pillar": "CONSULTING_POSITIONING",
        "card_style": "text_only",
        "badge": "CLIENT APPROACH",
        "title": "HOW I SCOPE BUILDS",
        "highlight": "3 NON-NEGOTIABLES",
        "subtitle": "Simple architecture, team ownership, and documented guardrails on every handoff.",
        "items": [
            ("PLAIN DOCS", "Every workflow ships with a short SOP any operator can follow."),
            ("OWNERSHIP", "Code, prompts, and keys live in the client's own repo and accounts."),
            ("HUMAN CONTROL", "Clear approval checkpoints wherever customer trust is on the line."),
        ],
        "cta": "DM 'BUILD' TO GET STARTED",
        "post_text": (
            "A quick principle behind how I work with clients on AI automation:\n\n"
            "You should never become dependent on your consultant just to understand how your own workflow runs.\n\n"
            "Every system I design or build follows 3 non-negotiables:\n\n"
            "1. Plain documentation: A crisp one-page guide covering inputs, outputs, costs, and what to do if an API fails.\n"
            "2. Full client ownership: Repositories, credentials, and prompt templates stay strictly inside your own accounts — zero vendor lock-in.\n"
            "3. Human control: Automated drafts and internal routing run freely; high-stakes customer or financial actions keep a human approval step.\n\n"
            "Good consulting should leave a team more capable and independent than before the engagement started.\n\n"
            "Planning a custom AI workflow build or team audit? Happy to trade notes — DM me BUILD to talk through your workflow."
        ),
    },

    # --- PILLAR 4: AUTOMATION_GUIDE (3 posts) ---
    {
        "id": "li_auto_01",
        "pillar": "AUTOMATION_GUIDE",
        "card_style": "saas_framework",
        "badge": "SME PLAYBOOK",
        "title": "AUTOMATE THIS FIRST",
        "highlight": "4 LOW-RISK STARTERS",
        "subtitle": "Start with internal leverage before handing live customer conversations to AI.",
        "items": [
            ("01 | LEAD SUMMARY", "Turn raw inquiry forms into structured briefs inside Slack or email."),
            ("02 | MEETING NOTES", "Extract decisions, owners, and deadlines into your project tracker."),
            ("03 | DRAFT REPLIES", "Pre-write FAQ support drafts for human review and one-click send."),
            ("04 | OPS DIGEST", "Compile weekly status or news updates into one clean executive brief."),
        ],
        "cta": "SME AUTOMATION GUIDE | @AIWITHAFTAB",
        "post_text": (
            "Small businesses often try to automate the hardest customer-facing task first.\n\n"
            "That usually creates anxiety for the team and awkward moments for buyers.\n\n"
            "Instead, start with these 4 low-risk internal automations:\n\n"
            "1. Lead briefs: Parse incoming form submissions into clean summaries with urgency, scope, and suggested next step before a human replies.\n"
            "2. Meeting action logs: Convert transcripts into explicit decisions, owners, and due dates — posted right into your tracker.\n"
            "3. Draft support replies: Let AI prepare responses from your approved FAQ docs while your team reviews and hits send.\n"
            "4. Weekly ops digest: Pull recurring updates or industry news into one concise Monday brief.\n\n"
            "Every one of these saves cognitive load without putting brand reputation on autopilot.\n\n"
            "Once your team trusts those drafts, then decide where deeper automation belongs.\n\n"
            "Which of these four would immediately free up the most mental bandwidth for your team?"
        ),
    },
    {
        "id": "li_auto_02",
        "pillar": "AUTOMATION_GUIDE",
        "card_style": "portrait_brief",
        "badge": "DATA HYGIENE",
        "title": "TEAM AI PRIVACY",
        "highlight": "4 GROUND RULES",
        "subtitle": "Clear boundaries help teams use AI confidently without leaking sensitive records.",
        "items": [
            ("REDACT PII", "Strip customer names, CNIC/IDs, phone numbers, and credentials before prompting."),
            ("BUSINESS PLANS", "Check vendor data-training opt-out terms before pasting client material."),
            ("LEAST ACCESS", "Give automated API keys only the specific scope and folder they need."),
            ("SOP FIRST", "Keep a 1-page approved-tools list so staff do not install random plugins."),
        ],
        "cta": "PRIVACY BY DESIGN | @AIWITHAFTAB",
        "post_text": (
            "Banning AI across a small company rarely works.\n\n"
            "Staff simply use it quietly on personal phones with zero guardrails.\n\n"
            "A far smarter move is writing 4 plain ground rules everyone understands:\n\n"
            "1. Redact sensitive identifiers: Customer names, IDs, payment details, passwords, and API keys never go into a prompt box.\n"
            "2. Know the plan terms: Use business tiers or API settings that explicitly opt out of training on client inputs.\n"
            "3. Apply least-privilege access: If a workflow only posts updates or reads one folder, its token should only have that exact permission.\n"
            "4. Publish an approved list: Remove guesswork by naming which tools are cleared for internal drafts, research, and code.\n\n"
            "Good governance accelerates adoption because smart employees finally know what is safe.\n\n"
            "Does your team have a written one-page AI usage policy yet?"
        ),
    },
    {
        "id": "li_auto_03",
        "pillar": "AUTOMATION_GUIDE",
        "card_style": "saas_framework",
        "badge": "E-COMMERCE SOP",
        "title": "HUMAN-IN-THE-LOOP",
        "highlight": "3 GUARDRAIL POINTS",
        "subtitle": "Fast AI drafts plus structured human approval beat both slow manual work and reckless bots.",
        "items": [
            ("01 | INPUT CHECK", "Classify intent and flag refunds, complaints, or high-value orders."),
            ("02 | CONFIDENCE GATE", "Auto-prepare standard FAQs; route edge cases straight to support staff."),
            ("03 | WEEKLY REVIEW", "Sample outputs once a week and tighten SOPs based on real edits."),
        ],
        "cta": "SAFE E-COM AUTOMATION | @AIWITHAFTAB",
        "post_text": (
            "E-commerce founders face a false choice: handle every message manually, or let an unsupervised bot frustrate paying customers.\n\n"
            "The middle path is much stronger: human-in-the-loop automation with 3 guardrail points:\n\n"
            "1. Input check: Tag incoming inquiries cleanly (order status, sizing, damaged item, refund request). High-emotion tickets skip straight to a person.\n"
            "2. Confidence gate: Use AI to draft accurate replies from your live shipping and return policies, letting staff approve sensitive exceptions in seconds.\n"
            "3. Weekly edit review: Read the drafts your team had to rewrite. Those edits tell you exactly which policy line or prompt rule needs sharpening.\n\n"
            "Speed matters in e-commerce. Trust matters more.\n\n"
            "Where do you draw the line between automated drafts and live human replies in your customer support?"
        ),
    },

    # --- PILLAR 5: PERSONAL_BRAND (3 posts) ---
    {
        "id": "li_brand_01",
        "pillar": "PERSONAL_BRAND",
        "card_style": "portrait_brief",
        "badge": "FOUNDER POV",
        "title": "TRUST BEATS NOISE",
        "highlight": "3 BRAND PRINCIPLES",
        "subtitle": "Generic AI posts look identical. Real judgment and clear trade-offs still stand out.",
        "items": [
            ("SHOW WORK", "Share actual architectures, checklists, and decisions - not vague predictions."),
            ("ADMIT LIMITS", "Explain what broke and when NOT to use AI. Buyers trust restraint."),
            ("WRITE PLAINLY", "Drop corporate buzzwords. Clear thinking reads faster on every screen."),
        ],
        "cta": "BUILD IN PUBLIC | @AIWITHAFTAB",
        "post_text": (
            "Feeds are flooded with AI-generated commentary that sounds confident and says very little.\n\n"
            "Ironically, that makes authentic personal brands easier to spot than ever.\n\n"
            "When building your reputation in the AI era, 3 principles matter far more than posting volume:\n\n"
            "1. Show your actual work: Explain how you structured a system, chose between tools, or solved a messy constraint.\n"
            "2. Admit the limits: Saying where AI fails — or when a simple spreadsheet beats an agent — signals real experience.\n"
            "3. Write plainly: Decision-makers skim fast. Concrete nouns and honest trade-offs beat loud adjectives every single time.\n\n"
            "Automation can help you stay consistent. Only your lived perspective earns trust.\n\n"
            "What kind of technical or founder post actually makes you stop scrolling on LinkedIn?"
        ),
    },
    {
        "id": "li_brand_02",
        "pillar": "PERSONAL_BRAND",
        "card_style": "text_only",
        "badge": "CAREER LEVERAGE",
        "title": "SKILLS THAT COMPOUND",
        "highlight": "3 DURABLE HABITS",
        "subtitle": "Tool buttons change every quarter. Problem framing and systems thinking last.",
        "items": [
            ("FRAMING", "Turn vague business complaints into clear inputs, constraints, and outputs."),
            ("VALIDATION", "Build the habit of checking claims, counts, and edge cases before shipping."),
            ("DISTRIBUTION", "Document what you learn clearly so the right opportunities find you."),
        ],
        "cta": "FOLLOW @AIWITHAFTAB",
        "post_text": (
            "New AI apps ship every week.\n\n"
            "If your entire edge is memorizing where a button sits inside one interface, you are rebuilding from scratch every quarter.\n\n"
            "Three skills compound regardless of which model leads next year:\n\n"
            "1. Problem framing: Translating a fuzzy founder headache into clean inputs, guardrails, and measurable outputs.\n"
            "2. Validation taste: Spotting subtle errors, hallucinated numbers, and brittle workflows before customers ever see them.\n"
            "3. Clear writing: Explaining technical tradeoffs in plain business language so teams and clients actually act.\n\n"
            "Tools multiply judgment. They do not replace it.\n\n"
            "Which durable skill are you sharpening most intentionally right now?"
        ),
    },
    {
        "id": "li_brand_03",
        "pillar": "PERSONAL_BRAND",
        "card_style": "saas_framework",
        "badge": "BUILDING IN PUBLIC",
        "title": "QUIET CONSISTENCY",
        "highlight": "3 WEEKLY RHYTHMS",
        "subtitle": "Showing up thoughtfully beats posting constantly with nothing new to say.",
        "items": [
            ("01 | CAPTURE", "Save real questions clients, peers, or students ask during the week."),
            ("02 | DISTILL", "Turn one real bottleneck into a concise brief, checklist, or comparison."),
            ("03 | ENGAGE", "Spend 15 focused minutes replying with substance inside the first hour."),
        ],
        "cta": "CONNECT WITH @AIWITHAFTAB",
        "post_text": (
            "More posts rarely fix weak positioning.\n\n"
            "On LinkedIn especially, publishing 2 to 3 thoughtful, practitioner-grade pieces a day — or even a few times a week — outperforms noisy filler.\n\n"
            "Here is the 3-step rhythm that keeps content grounded in real work:\n\n"
            "1. Capture: Keep a running note of real questions that come up in client calls, engineering sessions, and DMs.\n"
            "2. Distill: Convert one concrete lesson into a visual brief or crisp text post — zero recycled textbook theory.\n"
            "3. Engage: Spend real human minutes replying thoughtfully to comments and adding perspective to peer threads.\n\n"
            "Consistency gets you remembered. Specificity gets you hired.\n\n"
            "What is one real question someone asked you this week that deserves a clear public answer?"
        ),
    },
]


def get_pillar_balanced_bank() -> List[dict]:
    """Return bank interleaved evenly across all 5 executive pillars."""
    buckets: Dict[str, List[dict]] = {p: [] for p in PILLAR_ORDER}
    for post in EXECUTIVE_CONTENT_BANK:
        buckets[post["pillar"]].append(post)
    ordered: List[dict] = []
    max_len = max((len(v) for v in buckets.values()), default=0)
    for idx in range(max_len):
        for pillar in PILLAR_ORDER:
            if idx < len(buckets[pillar]):
                ordered.append(buckets[pillar][idx])
    return ordered
