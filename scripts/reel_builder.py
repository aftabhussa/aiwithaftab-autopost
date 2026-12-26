"""
Professional Educational Urdu Voiceover Reel Builder (1080x1920 @ 25fps, 30-50s) for @aiwithaftab.
  - NO mascot clutter, NO cheesy "WAIT! 3-SEC HOOK" labels — sleek executive editorial slides
  - Natural single-take Gemini Free-Tier TTS (`gemini-2.5-flash-preview-tts`, voice `Charon`)
  - Pure conversational Pakistani Urdu phonetics for clean, accurate, glitch-free pronunciation
  - Studio-clean voice audio (NO buzzy sine-wave hum, NO aggressive speedup, -14 LUFS / -1.5 dBTP)
  - To-the-point, informative on-screen heading + concise bullet lines per scene
  - Aftab's real headshot on Intro & Outro + crisp alternating Dark Slate / Off-White Editorial slides
  - Encodes cleanly via FFmpeg H.264 yuv420p, AAC 128k, +faststart (safe stderr log file)
"""

from __future__ import annotations

import asyncio
import base64
import math
import os
import pathlib
import re
import shutil
import subprocess
import tempfile
import wave
from typing import List, Optional, Tuple

import requests
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"
FONTS_DIR = ASSETS_DIR / "fonts"
LOGO_PATH = ASSETS_DIR / "ai_with_aftab_logo.png"
PORTRAIT_PATH = ASSETS_DIR / "aftab_portrait.jpg"
CUTOUT_PATH = ASSETS_DIR / "aftab_portrait_cutout.png"

WIDTH, HEIGHT = 1080, 1920
FPS = 25
SAMPLE_RATE = 44100
MAX_SECONDS = 54.0  # Comfortable 30-50s natural pacing (zero rushed speedup!)
DEFAULT_URDU_VOICE = "ur-PK-AsadNeural"
DEFAULT_GEMINI_TTS_VOICE = "Charon"
GEMINI_TTS_MODELS = ("gemini-2.5-flash-preview-tts", "gemini-3.1-flash-tts-preview")


def _font(name: str, size: int) -> ImageFont.FreeTypeFont:
    p = FONTS_DIR / name
    if p.exists():
        return ImageFont.truetype(str(p), size=size)
    for alt in ("Poppins-Black.ttf", "Poppins-Bold.ttf", "BebasNeue-Regular.ttf"):
        ap = FONTS_DIR / alt
        if ap.exists():
            return ImageFont.truetype(str(ap), size=size)
    return ImageFont.load_default()  # type: ignore[return-value]


def _fit(draw: ImageDraw.ImageDraw, text: str, font_name: str, start: int, minimum: int, max_w: int) -> ImageFont.FreeTypeFont:
    s = start
    while s >= minimum:
        f = _font(font_name, s)
        b = draw.textbbox((0, 0), text, font=f)
        if b[2] - b[0] <= max_w:
            return f
        s -= 3
    return _font(font_name, minimum)


def _wrap(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_w: int) -> List[str]:
    words = text.split()
    if not words:
        return []
    out: List[str] = []
    cur = words[0]
    for w in words[1:]:
        cand = f"{cur} {w}"
        if draw.textbbox((0, 0), cand, font=font)[2] <= max_w:
            cur = cand
        else:
            out.append(cur)
            cur = w
    out.append(cur)
    return out


def _ease_out_cubic(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


def _probe_duration(path: pathlib.Path) -> float:
    cmd = [
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return float(res.stdout.strip())


def _detect_silences(wav_path: pathlib.Path) -> List[float]:
    res = subprocess.run(
        [
            "ffmpeg", "-i", str(wav_path),
            "-af", "silencedetect=noise=-34dB:d=0.22",
            "-f", "null", "-",
        ],
        capture_output=True, text=True,
    )
    starts = [float(m) for m in re.findall(r"silence_start:\s*([0-9.]+)", res.stderr)]
    ends = [float(m) for m in re.findall(r"silence_end:\s*([0-9.]+)", res.stderr)]
    return [0.5 * (st + en) for st, en in zip(starts, ends)]


def _compute_scene_timings(scenes: List[dict], wav_path: pathlib.Path, total_dur: float) -> List[Tuple[float, float]]:
    weights = [max(1, len(str(sc.get("urdu_voice", sc.get("heading", ""))).split())) for sc in scenes]
    total_w = float(sum(weights))
    ideals: List[float] = []
    acc = 0.0
    for w in weights[:-1]:
        acc += (w / total_w) * total_dur
        ideals.append(acc)

    pauses = [p for p in _detect_silences(wav_path) if 1.0 < p < total_dur - 1.0]
    cuts: List[float] = []
    prev = 0.0
    for ideal in ideals:
        candidates = [p for p in pauses if abs(p - ideal) <= 1.8 and p > prev + 1.5]
        cut = min(candidates, key=lambda p: abs(p - ideal)) if candidates else max(prev + 1.5, ideal)
        cut = min(cut, total_dur - 1.2)
        cuts.append(cut)
        prev = cut

    timings: List[Tuple[float, float]] = []
    cur = 0.0
    for c in cuts:
        timings.append((cur, c))
        cur = c
    timings.append((cur, total_dur))
    return timings


def _synthesize_gemini_single_take(scenes: List[dict], tmp_dir: pathlib.Path) -> Optional[Tuple[pathlib.Path, List[Tuple[float, float]]]]:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        return None
    voice_name = os.getenv("GEMINI_TTS_VOICE", DEFAULT_GEMINI_TTS_VOICE).strip() or DEFAULT_GEMINI_TTS_VOICE

    paragraphs = [str(sc.get("urdu_voice", "")).strip() for sc in scenes if str(sc.get("urdu_voice", "")).strip()]
    transcript = "\n\n".join(paragraphs)
    # Concise, calm, unambiguous speaking instruction (never leaks into transcript)
    prompt = (
        "Read only the Urdu transcript below aloud in a calm, clear, warm Pakistani male educator voice "
        "at a comfortable, steady conversational pace. Pause briefly between paragraphs. No hype or shouting.\n\n"
        f"{transcript}"
    )

    for model in GEMINI_TTS_MODELS:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "responseModalities": ["AUDIO"],
                "speechConfig": {
                    "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice_name}}
                },
            },
        }
        try:
            resp = requests.post(url, params={"key": api_key}, json=payload, timeout=75)
            if resp.status_code != 200:
                print(f"[reel_tts] {model} HTTP {resp.status_code}: {resp.text[:160]}")
                continue
            part = resp.json()["candidates"][0]["content"]["parts"][0]["inlineData"]
            mime = part.get("mimeType", "")
            raw = base64.b64decode(part["data"])
            raw_wav = tmp_dir / "gemini_raw.wav"
            if "wav" in mime.lower():
                raw_wav.write_bytes(raw)
            else:
                rate_match = re.search(r"rate=(\d+)", mime)
                sr = int(rate_match.group(1)) if rate_match else 24000
                with wave.open(str(raw_wav), "wb") as wf:
                    wf.setnchannels(1)
                    wf.setsampwidth(2)
                    wf.setframerate(sr)
                    wf.writeframes(raw)

            clean_wav = tmp_dir / "voice_raw.wav"
            subprocess.run(
                ["ffmpeg", "-y", "-i", str(raw_wav), "-ar", str(SAMPLE_RATE), "-ac", "1", str(clean_wav)],
                check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
            dur = _probe_duration(clean_wav)
            timings = _compute_scene_timings(scenes, clean_wav, dur)
            print(f"[reel_tts] Gemini TTS OK ({model} / {voice_name}) -> {dur:.2f}s single clean take")
            return clean_wav, timings
        except Exception as exc:
            print(f"[reel_tts] {model} skipped: {exc}")
            continue
    return None


async def _tts_async(text: str, out_mp3: pathlib.Path, voice: str, rate: str) -> None:
    import edge_tts

    await edge_tts.Communicate(text=text, voice=voice, rate=rate).save(str(out_mp3))


def _synthesize_edge_fallback(scenes: List[dict], tmp_dir: pathlib.Path, voice: str) -> Tuple[pathlib.Path, List[Tuple[float, float]]]:
    wavs: List[Tuple[pathlib.Path, float]] = []
    for idx, sc in enumerate(scenes):
        mp3 = tmp_dir / f"edge_{idx:02d}.mp3"
        txt = str(sc.get("urdu_voice", sc.get("heading", ""))).strip()
        asyncio.run(_tts_async(txt, mp3, voice=voice, rate="+2%"))
        dur = _probe_duration(mp3)
        pad = 0.25
        wav = tmp_dir / f"edge_{idx:02d}.wav"
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(mp3), "-af", f"apad=pad_dur={pad:.2f}", "-ar", str(SAMPLE_RATE), "-ac", "1", str(wav)],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        wavs.append((wav, dur + pad))

    clist = tmp_dir / "concat.txt"
    clist.write_text("\n".join(f"file '{w.as_posix()}'" for w, _ in wavs), encoding="utf-8")
    merged = tmp_dir / "voice_raw.wav"
    subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(clist), "-c", "copy", str(merged)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    timings: List[Tuple[float, float]] = []
    cur = 0.0
    for _, d in wavs:
        timings.append((cur, cur + d))
        cur += d
    return merged, timings


def _master_clean_voice(raw_voice: pathlib.Path, timings: List[Tuple[float, float]], tmp_dir: pathlib.Path) -> Tuple[pathlib.Path, List[Tuple[float, float]]]:
    """Studio-clean voice mastering: zero buzzy hum, gentle EQ & compression, smooth fade, -14 LUFS."""
    total_dur = timings[-1][1]
    # Only apply tiny gentle tempo adjustment if voice somehow exceeds 54s
    speed = 1.0
    if total_dur > MAX_SECONDS:
        speed = min(1.18, total_dur / MAX_SECONDS)
    scaled = [(st / speed, en / speed) for st, en in timings]
    final_dur = scaled[-1][1]

    tempo = f"atempo={speed:.4f}," if speed > 1.01 else ""
    fade_out_start = max(0.2, final_dur - 0.35)
    # Clean broadcast voice chain (zero synthetic sine drone / zero clipping!)
    af = (
        f"{tempo}highpass=f=70,lowpass=f=13500,"
        f"equalizer=f=150:t=q:w=1.2:g=1.8,"
        f"acompressor=threshold=-20dB:ratio=2.0:attack=10:release=110:makeup=1.5dB,"
        f"afade=t=in:st=0:d=0.06,afade=t=out:st={fade_out_start:.3f}:d=0.35,"
        f"loudnorm=I=-14:TP=-1.5:LRA=5"
    )
    master = tmp_dir / "master.wav"
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(raw_voice),
            "-af", af, "-ar", str(SAMPLE_RATE), "-ac", "2",
            str(master),
        ],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    return master, scaled


def _build_backgrounds() -> Tuple[Image.Image, Image.Image]:
    # Clean executive dark slate-navy canvas
    dark = Image.new("RGBA", (WIDTH, HEIGHT), (10, 14, 24, 255))
    glow = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse((420, -180, 1300, 680), fill=(29, 78, 216, 72))
    gd.ellipse((-240, 1280, 560, 2140), fill=(14, 165, 233, 42))
    glow = glow.filter(ImageFilter.GaussianBlur(radius=120))
    dark = Image.alpha_composite(dark, glow)
    dd = ImageDraw.Draw(dark)
    for x in range(60, WIDTH, 60):
        dd.line([(x, 0), (x, HEIGHT)], fill=(30, 41, 59, 120), width=1)
    for y in range(60, HEIGHT, 60):
        dd.line([(0, y), (WIDTH, y)], fill=(30, 41, 59, 120), width=1)

    # Clean off-white editorial dot-grid canvas
    light = Image.new("RGBA", (WIDTH, HEIGHT), (246, 248, 252, 255))
    ld = ImageDraw.Draw(light)
    for x in range(54, WIDTH, 54):
        for y in range(54, HEIGHT, 54):
            ld.ellipse((x - 1, y - 1, x + 1, y + 1), fill=(203, 213, 225, 195))
    return dark, light


def _faded_cutout(target_h: int, fade_bottom_pct: float = 0.34, opacity: float = 1.0) -> Image.Image:
    """Large transparent portrait cutout with smooth 22% shoulder-side + bottom alpha fade (zero circle!)."""
    if CUTOUT_PATH.exists():
        im = Image.open(CUTOUT_PATH).convert("RGBA")
    elif PORTRAIT_PATH.exists():
        im = Image.open(PORTRAIT_PATH).convert("RGBA")
    else:
        return Image.new("RGBA", (1, 1), (0, 0, 0, 0))
    scale = target_h / max(1, im.height)
    nw = max(1, int(round(im.width * scale)))
    nh = max(1, int(round(target_h)))
    im = im.resize((nw, nh), Image.Resampling.LANCZOS)
    r, g, b, a = im.split()
    fade_start = int(nh * (1.0 - max(0.05, min(0.85, fade_bottom_pct))))
    fade_len = max(1, nh - fade_start)
    lut_y = [1.0 if y < fade_start else max(0.0, 1.0 - ((y - fade_start) / fade_len) ** 1.3) for y in range(nh)]
    side_fade = max(1, int(nw * 0.22))
    lut_x = [
        min(1.0, (x / side_fade) ** 1.45, ((nw - 1 - x) / side_fade) ** 1.45)
        for x in range(nw)
    ]
    apx = a.load()
    for y in range(nh):
        my = lut_y[y] * opacity
        for x in range(nw):
            m = my * lut_x[x]
            if m < 0.999:
                apx[x, y] = int(apx[x, y] * m)
    return Image.merge("RGBA", (r, g, b, a))


def _clean_logo_badge(size: int = 240) -> Image.Image:
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(out)
    d.ellipse((0, 0, size - 1, size - 1), fill=(29, 78, 216, 255))
    d.ellipse((10, 10, size - 11, size - 11), fill=(255, 255, 255, 255))
    if LOGO_PATH.exists():
        lg = Image.open(LOGO_PATH).convert("RGBA")
        inner = int(size * 0.72)
        lg.thumbnail((inner, inner), Image.Resampling.LANCZOS)
        out.alpha_composite(lg, ((size - lg.width) // 2, (size - lg.height) // 2))
    return out


def _draw_top_bar(draw: ImageDraw.ImageDraw, topic: str, handle: str, prog: float, is_dark: bool, accent: Tuple[int, int, int]) -> None:
    # Subtle progress bar along very top
    draw.rectangle((0, 0, WIDTH, 12), fill=(30, 41, 59) if is_dark else (219, 234, 254))
    draw.rectangle((0, 0, int(WIDTH * max(0.0, min(1.0, prog))), 12), fill=(249, 223, 80) if is_dark else accent)

    f_tag = _font("Poppins-Bold.ttf", 24)
    tb = draw.textbbox((0, 0), topic, font=f_tag)
    draw.rounded_rectangle((72, 92, 72 + (tb[2] - tb[0]) + 48, 146), radius=27, fill=accent if is_dark else (219, 234, 254))
    draw.text((96, 103), topic, font=f_tag, fill=(255, 255, 255) if is_dark else accent)

    hb = draw.textbbox((0, 0), handle, font=f_tag)
    draw.text((WIDTH - 72 - (hb[2] - hb[0]), 103), handle, font=f_tag, fill=(203, 213, 225) if is_dark else (71, 85, 105))


def _render_frame(
    global_t: float,
    total_dur: float,
    scene_idx: int,
    local_t: float,
    scene: dict,
    script: dict,
    bg_dark: Image.Image,
    bg_light: Image.Image,
    portrait_img: Image.Image,
    logo_img: Image.Image,
    handle: str,
) -> Image.Image:
    role = scene.get("role", "point")
    royal = (29, 78, 216)
    sky = (56, 189, 248)
    yellow = (249, 223, 80)
    navy = (15, 23, 42)
    slate = (71, 85, 105)
    white = (255, 255, 255)

    # Executive alternation: Intro=dark, Point 1=light, Point 2=dark, Point 3=light, Takeaway=dark, Outro=dark
    is_dark = role in ("intro", "outro") or (scene_idx % 2 == 0)
    accent = royal if not is_dark else sky
    frame = (bg_dark if is_dark else bg_light).copy()
    d = ImageDraw.Draw(frame)

    prog = global_t / max(0.1, total_dur)
    topic = str(script.get("topic", "AI GUIDE")).upper()[:20]
    _draw_top_bar(d, topic, handle, prog, is_dark, royal if is_dark else royal)

    ease = _ease_out_cubic(min(1.0, local_t / 0.36))
    slide_y = int((1.0 - ease) * 65)

    bullets = [str(b).strip() for b in scene.get("bullets", []) if str(b).strip()][:3]
    heading = str(scene.get("heading", scene.get("on_screen", ""))).strip()
    label = str(scene.get("label", scene.get("kicker", f"POINT 0{scene_idx}"))).upper()[:20]

    # ==========================================================
    # INTRO (Clean authoritative opening — NO "WAIT! 3-SEC HOOK"!)
    # ==========================================================
    if role == "intro":
        # Subtle cyan (#38BDF8) + warm gold (#FACC15) rim halo behind the LARGE faded portrait cutout
        halo = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
        hd = ImageDraw.Draw(halo)
        hd.ellipse((180, 220, 620, 740), fill=(56, 189, 248, 72))
        hd.ellipse((460, 240, 900, 760), fill=(250, 204, 21, 56))
        halo = halo.filter(ImageFilter.GaussianBlur(radius=95))
        frame = Image.alpha_composite(frame, halo)

        # Large transparent portrait cutout fading smoothly into the dark canvas (NO circle!)
        px = (WIDTH - portrait_img.width) // 2
        py = 195 + slide_y // 2
        frame.alpha_composite(portrait_img, (px, py))

        # Compact dark chest pill (never covers face)
        fn = _font("ArchivoBlack-Regular.ttf", 22)
        fr = _font("JetBrainsMono-Bold.ttf", 14)
        nt = "AFTAB HUSSAIN"
        rt = "AI AGENT | AUTOMATION | CONSULTANT"
        nb = ImageDraw.Draw(frame).textbbox((0, 0), nt, font=fn)
        rb = ImageDraw.Draw(frame).textbbox((0, 0), rt, font=fr)
        nw = max(nb[2] - nb[0], rb[2] - rb[0]) + 60
        nh = 70
        nx, ny = (WIDTH - nw) // 2, py + portrait_img.height - 102
        pill = Image.new("RGBA", frame.size, (0, 0, 0, 0))
        pd = ImageDraw.Draw(pill)
        pd.rounded_rectangle((nx, ny + 4, nx + nw, ny + nh + 4), radius=34, fill=(0, 0, 0, 140))
        pd.rounded_rectangle((nx, ny, nx + nw, ny + nh), radius=34, fill=(6, 9, 14, 238), outline=(56, 189, 248, 170), width=2)
        frame = Image.alpha_composite(frame, pill)
        d = ImageDraw.Draw(frame)
        d.text((WIDTH // 2 - (nb[2] - nb[0]) // 2, ny + 10), nt, font=fn, fill=white)
        d.text((WIDTH // 2 - (rb[2] - rb[0]) // 2, ny + 40), rt, font=fr, fill=(250, 204, 21))

        # Direct informative headline
        f_h = _fit(d, heading, "ArchivoBlack-Regular.ttf", 78, 46, WIDTH - 140)
        lines = _wrap(d, heading, f_h, WIDTH - 140)[:3]
        hy = ny + 96
        for ln in lines:
            lb = d.textbbox((0, 0), ln, font=f_h)
            d.text((WIDTH // 2 - (lb[2] - lb[0]) // 2, hy), ln, font=f_h, fill=white)
            hy += f_h.size + 14

        # Subtle accent line + informative sub-bullets
        hy += 18
        d.rectangle((WIDTH // 2 - 90, hy, WIDTH // 2 + 90, hy + 8), fill=yellow)
        hy += 44
        if bullets:
            f_bl = _font("Poppins-Bold.ttf", 34)
            for btxt in bullets[:2]:
                bb = d.textbbox((0, 0), btxt, font=f_bl)
                bw = min(WIDTH - 160, bb[2] - bb[0] + 64)
                d.rounded_rectangle(((WIDTH - bw) // 2, hy, (WIDTH + bw) // 2, hy + 78), radius=18, fill=(22, 32, 52), outline=(41, 197, 230), width=2)
                for ln in _wrap(d, btxt, f_bl, bw - 40)[:1]:
                    lb = d.textbbox((0, 0), ln, font=f_bl)
                    d.text((WIDTH // 2 - (lb[2] - lb[0]) // 2, hy + 18), ln, font=f_bl, fill=(226, 232, 240))
                hy += 102

    # ==========================================================
    # OUTRO (Clean professional follow card)
    # ==========================================================
    elif role == "outro":
        frame.alpha_composite(logo_img, ((WIDTH - logo_img.width) // 2, 350 + slide_y // 2))
        d = ImageDraw.Draw(frame)

        f_h = _fit(d, heading, "Poppins-Black.ttf", 72, 46, WIDTH - 160)
        hy = 670 + slide_y
        for ln in _wrap(d, heading, f_h, WIDTH - 160)[:2]:
            lb = d.textbbox((0, 0), ln, font=f_h)
            d.text((WIDTH // 2 - (lb[2] - lb[0]) // 2, hy), ln, font=f_h, fill=white)
            hy += f_h.size + 16

        if bullets:
            f_sub = _font("Poppins-Bold.ttf", 32)
            st = bullets[0]
            sb = d.textbbox((0, 0), st, font=f_sub)
            d.text((WIDTH // 2 - (sb[2] - sb[0]) // 2, hy + 18), st, font=f_sub, fill=(148, 163, 184))

        # Crisp follow button (subtle, classy)
        bx0, by0, bx1, by1 = 210, 1080, WIDTH - 210, 1196
        d.rounded_rectangle((bx0, by0, bx1, by1), radius=58, fill=royal, outline=yellow, width=4)
        f_btn = _font("Poppins-Black.ttf", 44)
        bt = f"FOLLOW {handle.upper()}"
        bb = d.textbbox((0, 0), bt, font=f_btn)
        d.text((WIDTH // 2 - (bb[2] - bb[0]) // 2, by0 + (by1 - by0 - (bb[3] - bb[1])) // 2 - bb[1]), bt, font=f_btn, fill=white)

        f_small = _font("Poppins-Bold.ttf", 28)
        cm = "Comment the next AI topic you want explained"
        cb = d.textbbox((0, 0), cm, font=f_small)
        d.text((WIDTH // 2 - (cb[2] - cb[0]) // 2, 1260), cm, font=f_small, fill=yellow)

    # ==========================================================
    # CONTENT SLIDES (To-the-point heading + crisp informative bullets!)
    # ==========================================================
    else:
        # Clean step eyebrow label
        f_lbl = _font("JetBrainsMono-Bold.ttf", 28)
        d.text((76, 360 + slide_y // 2), f"// {label}", font=f_lbl, fill=yellow if is_dark else royal)
        d.rectangle((76, 412 + slide_y // 2, 196, 420 + slide_y // 2), fill=yellow if is_dark else royal)

        # Big crisp slide heading
        f_h = _fit(d, heading, "Poppins-Black.ttf", 78, 46, WIDTH - 152)
        hy = 468 + slide_y
        for ln in _wrap(d, heading, f_h, WIDTH - 152)[:3]:
            d.text((76, hy), ln, font=f_h, fill=white if is_dark else navy)
            hy += f_h.size + 14

        # Informative elevated cards for each concrete bullet
        card_y = max(hy + 48, 760 + slide_y)
        card_fill = (20, 28, 46) if is_dark else white
        card_border = (51, 65, 85) if is_dark else (203, 213, 225)
        num_bg = yellow if is_dark else royal
        num_ink = navy if is_dark else white
        txt_col = white if is_dark else navy

        active_bullets = bullets if bullets else [heading]
        for i, btxt in enumerate(active_bullets, start=1):
            ch = 165
            if not is_dark:
                d.rounded_rectangle((72, card_y + 6, WIDTH - 72, card_y + ch + 6), radius=24, fill=(218, 226, 238))
            d.rounded_rectangle((72, card_y, WIDTH - 72, card_y + ch), radius=24, fill=card_fill, outline=card_border, width=3)
            # Crisp bullet number chip
            d.rounded_rectangle((106, card_y + 52, 168, card_y + 114), radius=16, fill=num_bg)
            f_n = _font("Poppins-Black.ttf", 34)
            d.text((126, card_y + 62), str(i), font=f_n, fill=num_ink)
            f_b = _font("Poppins-Bold.ttf", 36)
            blines = _wrap(d, btxt, f_b, WIDTH - 320)[:2]
            blh = 46
            by = card_y + (ch - len(blines) * blh) // 2
            for ln in blines:
                d.text((196, by), ln, font=f_b, fill=txt_col)
                by += blh
            card_y += ch + 30

        # Tiny minimal progress dots at bottom showing slide position (clean editorial touch)
        n_total = len(script.get("scenes", []))
        dot_gap = 28
        dx0 = WIDTH // 2 - ((n_total - 1) * dot_gap) // 2
        for di in range(n_total):
            col = (yellow if is_dark else royal) if di == scene_idx else ((51, 65, 85) if is_dark else (203, 213, 225))
            r = 10 if di == scene_idx else 7
            d.ellipse((dx0 + di * dot_gap - r, 1660 - r, dx0 + di * dot_gap + r, 1660 + r), fill=col)

    # Clean bottom brand strip
    d.rectangle((0, HEIGHT - 12, WIDTH, HEIGHT), fill=yellow if is_dark else royal)
    return frame.convert("RGB")


def render_urdu_reel_mp4(
    script: dict,
    output_mp4: pathlib.Path,
    handle: str = "@aiwithaftab",
    voice: str = DEFAULT_URDU_VOICE,
) -> Tuple[pathlib.Path, float]:
    """Build a smooth, professional 30-50s Urdu voiceover educational Reel MP4 (1080x1920 @ 25fps)."""
    scenes = script.get("scenes", [])
    if len(scenes) < 3:
        raise ValueError("Reel script must contain at least 3 scenes.")

    tmp_dir = pathlib.Path(tempfile.mkdtemp(prefix="aiwithaftab_reel_"))
    try:
        gem = _synthesize_gemini_single_take(scenes, tmp_dir)
        if gem is not None:
            raw_voice, raw_timings = gem
        else:
            print("[reel_tts] Falling back to edge-tts.")
            raw_voice, raw_timings = _synthesize_edge_fallback(scenes, tmp_dir, voice=voice)

        master_wav, timings = _master_clean_voice(raw_voice, raw_timings, tmp_dir)
        total_dur = timings[-1][1]
        total_frames = max(1, int(round(total_dur * FPS)))

        bg_dark, bg_light = _build_backgrounds()
        portrait_img = _faded_cutout(target_h=680, fade_bottom_pct=0.38, opacity=1.0)
        logo_img = _clean_logo_badge(240)

        output_mp4.parent.mkdir(parents=True, exist_ok=True)
        ffmpeg_log = tmp_dir / "ffmpeg.log"
        ffmpeg_cmd = [
            "ffmpeg", "-y",
            "-f", "rawvideo", "-vcodec", "rawvideo",
            "-s", f"{WIDTH}x{HEIGHT}", "-pix_fmt", "rgb24", "-r", str(FPS),
            "-i", "-",
            "-i", str(master_wav),
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "26",
            "-pix_fmt", "yuv420p", "-r", str(FPS), "-fps_mode", "cfr",
            "-c:a", "aac", "-b:a", "128k",
            "-shortest", "-movflags", "+faststart",
            str(output_mp4),
        ]
        log_fh = ffmpeg_log.open("wb")
        proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=log_fh)
        assert proc.stdin is not None

        pipe_error = None
        try:
            for fidx in range(total_frames):
                gt = fidx / FPS
                s_idx = len(timings) - 1
                for i, (st, en) in enumerate(timings):
                    if st <= gt < en:
                        s_idx = i
                        break
                st, _ = timings[s_idx]
                img = _render_frame(
                    global_t=gt,
                    total_dur=total_dur,
                    scene_idx=s_idx,
                    local_t=max(0.0, gt - st),
                    scene=scenes[s_idx],
                    script=script,
                    bg_dark=bg_dark,
                    bg_light=bg_light,
                    portrait_img=portrait_img,
                    logo_img=logo_img,
                    handle=handle,
                )
                try:
                    proc.stdin.write(img.tobytes())
                except (BrokenPipeError, OSError) as exc:
                    pipe_error = exc
                    break
        finally:
            try:
                proc.stdin.close()
            except OSError:
                pass

        ret = proc.wait()
        log_fh.close()
        stderr_txt = ffmpeg_log.read_text(encoding="utf-8", errors="replace") if ffmpeg_log.exists() else ""
        if ret != 0 or pipe_error is not None:
            raise RuntimeError(f"FFmpeg reel encode failed ({ret}, {pipe_error}): {stderr_txt[-800:]}")

        final_dur = _probe_duration(output_mp4)
        return output_mp4, final_dur
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)
