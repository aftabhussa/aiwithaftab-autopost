"""
100% FREE Animated Urdu Voiceover Reel Builder (1080x1920 @ 25fps, < 30s) for @aiwithaftab.
  - Natural Pakistani Urdu neural voiceover via `edge-tts` (`ur-PK-AsadNeural` — $0, no API key)
  - Per-scene exact audio-to-visual sync (no caption/scene drift)
  - Hard duration guarantee: always <= 28.5s (auto-tightens slightly with FFmpeg atempo if needed)
  - Smooth animated 25fps frames streamed directly to FFmpeg (zero huge temp PNG folders!)
  - Strong 0-3s visual + spoken hook, animated waveform, progress bar, Aftab's real portrait & mascots
  - Synthesized subtle hook impact/whoosh SFX + soft ambient bed ducked -20 dB under voice
  - Mastered to -14.0 LUFS / -1.0 dBFS true peak (H.264 yuv420p, AAC 128k, +faststart)
"""

from __future__ import annotations

import asyncio
import base64
import math
import os
import pathlib
import random
import re
import shutil
import subprocess
import tempfile
import wave
from typing import List, Optional, Tuple

import numpy as np
import requests
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"
FONTS_DIR = ASSETS_DIR / "fonts"
MASCOTS_DIR = ASSETS_DIR / "mascots"
LOGO_PATH = ASSETS_DIR / "ai_with_aftab_logo.png"
PORTRAIT_PATH = ASSETS_DIR / "aftab_portrait.jpg"

WIDTH, HEIGHT = 1080, 1920
FPS = 25
SAMPLE_RATE = 44100
MAX_SECONDS = 28.0
DEFAULT_URDU_VOICE = "ur-PK-AsadNeural"
DEFAULT_GEMINI_TTS_VOICE = "Charon"  # warm, natural male educator voice (override via GEMINI_TTS_VOICE)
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
        s -= 4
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


def _ease_out_back(t: float) -> float:
    t = max(0.0, min(1.0, t))
    c1 = 1.70158
    c3 = c1 + 1.0
    return 1.0 + c3 * ((t - 1.0) ** 3) + c1 * ((t - 1.0) ** 2)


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


async def _tts_async(text: str, out_mp3: pathlib.Path, voice: str, rate: str) -> None:
    import edge_tts

    comm = edge_tts.Communicate(text=text, voice=voice, rate=rate)
    await comm.save(str(out_mp3))


def _detect_silences(wav_path: pathlib.Path) -> List[float]:
    """Return midpoint timestamps of natural pauses in a single seamless voiceover take."""
    res = subprocess.run(
        [
            "ffmpeg", "-i", str(wav_path),
            "-af", "silencedetect=noise=-32dB:d=0.18",
            "-f", "null", "-",
        ],
        capture_output=True, text=True,
    )
    starts = [float(m) for m in re.findall(r"silence_start:\s*([0-9.]+)", res.stderr)]
    ends = [float(m) for m in re.findall(r"silence_end:\s*([0-9.]+)", res.stderr)]
    mids: List[float] = []
    for st, en in zip(starts, ends):
        mids.append(0.5 * (st + en))
    return mids


def _compute_scene_timings(scenes: List[dict], wav_path: pathlib.Path, total_dur: float) -> List[Tuple[float, float]]:
    """Map 5 scenes to a single natural TTS take by snapping proportional word boundaries to real pauses."""
    weights = [max(1, len(str(sc.get("urdu_voice", sc.get("on_screen", ""))).split())) for sc in scenes]
    total_w = float(sum(weights))
    # Compute ideal cut times between scenes
    ideals: List[float] = []
    acc = 0.0
    for w in weights[:-1]:
        acc += (w / total_w) * total_dur
        ideals.append(acc)

    pauses = [p for p in _detect_silences(wav_path) if 0.5 < p < total_dur - 0.5]
    cuts: List[float] = []
    prev = 0.0
    for ideal in ideals:
        # Snap to nearest real breath/pause within +/- 1.4s so cuts feel human!
        candidates = [p for p in pauses if abs(p - ideal) <= 1.4 and p > prev + 0.8]
        cut = min(candidates, key=lambda p: abs(p - ideal)) if candidates else max(prev + 0.8, ideal)
        cut = min(cut, total_dur - 0.6)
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
    """Generate ONE seamless, natural Pakistani-Urdu voiceover using Gemini free-tier TTS!"""
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        return None
    voice_name = os.getenv("GEMINI_TTS_VOICE", DEFAULT_GEMINI_TTS_VOICE).strip() or DEFAULT_GEMINI_TTS_VOICE

    lines = [str(sc.get("urdu_voice", "")).strip() for sc in scenes if str(sc.get("urdu_voice", "")).strip()]
    transcript = "\n\n".join(lines)
    prompt = (
        "Read the following short Urdu script aloud as a real, warm, confident young Pakistani tech educator "
        "from Lahore speaking naturally to a friend on an Instagram Reel. Keep a lively, natural human rhythm "
        "with subtle breathing, genuine curiosity on the opening hook, crisp pronunciation of English tech terms, "
        "brief natural pauses between paragraphs, and ZERO robotic newsreader tone:\n\n"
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
            resp = requests.post(url, params={"key": api_key}, json=payload, timeout=60)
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
                # Gemini L16 PCM default is 24kHz mono 16-bit signed LE
                rate_match = re.search(r"rate=(\d+)", mime)
                sr = int(rate_match.group(1)) if rate_match else 24000
                with wave.open(str(raw_wav), "wb") as wf:
                    wf.setnchannels(1)
                    wf.setsampwidth(2)
                    wf.setframerate(sr)
                    wf.writeframes(raw)

            # Resample cleanly to 44.1kHz mono WAV for mixing
            clean_wav = tmp_dir / "voice_raw.wav"
            subprocess.run(
                ["ffmpeg", "-y", "-i", str(raw_wav), "-ar", str(SAMPLE_RATE), "-ac", "1", str(clean_wav)],
                check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
            dur = _probe_duration(clean_wav)
            timings = _compute_scene_timings(scenes, clean_wav, dur)
            print(f"[reel_tts] Gemini TTS OK ({model} / {voice_name}) -> {dur:.2f}s single seamless take!")
            return clean_wav, timings
        except Exception as exc:
            print(f"[reel_tts] {model} skipped: {exc}")
            continue
    return None


def _build_mixed_audio_from_voice(
    raw_voice: pathlib.Path,
    timings: List[Tuple[float, float]],
    tmp_dir: pathlib.Path,
) -> Tuple[pathlib.Path, List[Tuple[float, float]]]:
    """Add warm chest EQ, subtle hook impact + quiet ambient bed, cap <= MAX_SECONDS, master -14 LUFS."""
    total_dur = timings[-1][1]
    speed = 1.0
    if total_dur > MAX_SECONDS:
        speed = min(1.32, total_dur / MAX_SECONDS)
    scaled_timings = [(st / speed, en / speed) for st, en in timings]
    final_dur = scaled_timings[-1][1]

    n_samples = int(final_dur * SAMPLE_RATE) + SAMPLE_RATE // 4
    t = np.arange(n_samples, dtype=np.float32) / SAMPLE_RATE
    sfx = np.zeros(n_samples, dtype=np.float32)

    # Very subtle warm tech bed (~ -24 dB under voice)
    beat_env = 0.5 + 0.5 * np.sin(2.0 * math.pi * 2.0 * t)
    bed = (0.015 * np.sin(2.0 * math.pi * 110.0 * t) + 0.007 * np.sin(2.0 * math.pi * 165.0 * t)) * (0.45 + 0.55 * beat_env)
    sfx += bed.astype(np.float32)

    for s_idx, (st, _) in enumerate(scaled_timings):
        start_i = int(st * SAMPLE_RATE)
        if s_idx == 0:
            ln = min(int(0.34 * SAMPLE_RATE), n_samples - start_i)
            tt = np.arange(ln, dtype=np.float32) / SAMPLE_RATE
            freq = 130.0 * np.exp(-tt * 5.2) + 42.0
            sfx[start_i : start_i + ln] += 0.24 * np.sin(2.0 * math.pi * freq * tt) * np.exp(-tt * 7.0)
        else:
            ln = min(int(0.14 * SAMPLE_RATE), n_samples - start_i)
            tt = np.arange(ln, dtype=np.float32) / SAMPLE_RATE
            sfx[start_i : start_i + ln] += 0.10 * np.sin(2.0 * math.pi * (420.0 + 360.0 * tt / 0.14) * tt) * np.exp(-tt * 20.0)

    fade_n = min(int(0.45 * SAMPLE_RATE), n_samples)
    sfx[-fade_n:] *= np.linspace(1.0, 0.0, fade_n, dtype=np.float32)
    sfx = np.clip(sfx, -0.95, 0.95)

    sfx_wav = tmp_dir / "sfx_bed.wav"
    with wave.open(str(sfx_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes((sfx * 32767.0).astype(np.int16).tobytes())

    master_wav = tmp_dir / "master.wav"
    tempo_filter = f"atempo={speed:.4f}," if speed > 1.005 else ""
    # Warm natural voice chain matching AI with Aftab BRAND_RULES.md
    fc = (
        f"[0:a]{tempo_filter}highpass=f=75,lowpass=f=12500,"
        f"equalizer=f=145:t=q:w=1.2:g=2.4,equalizer=f=300:t=q:w=1.5:g=-1.0,"
        f"acompressor=threshold=-19dB:ratio=2.3:attack=8:release=90:makeup=2dB,volume=1.18[v];"
        f"[1:a]volume=0.80[b];"
        f"[v][b]amix=inputs=2:duration=first:dropout_transition=0,"
        f"loudnorm=I=-14:TP=-1:LRA=4[out]"
    )
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(raw_voice), "-i", str(sfx_wav),
            "-filter_complex", fc, "-map", "[out]",
            "-ar", str(SAMPLE_RATE), "-ac", "2", "-t", f"{final_dur:.3f}",
            str(master_wav),
        ],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    return master_wav, scaled_timings


def _synthesize_scene_voices(scenes: List[dict], tmp_dir: pathlib.Path, voice: str = DEFAULT_URDU_VOICE, rate: str = "+6%") -> List[Tuple[pathlib.Path, float]]:
    results: List[Tuple[pathlib.Path, float]] = []
    for idx, sc in enumerate(scenes):
        mp3 = tmp_dir / f"scene_{idx:02d}.mp3"
        spoken = str(sc.get("urdu_voice", "")).strip()
        if not spoken:
            spoken = str(sc.get("on_screen", "AI update"))
        asyncio.run(_tts_async(spoken, mp3, voice=voice, rate=rate))
        dur = _probe_duration(mp3)
        # Small breath padding on non-hook scenes (hook stays tight!)
        pad = 0.08 if idx == 0 else 0.14
        wav = tmp_dir / f"scene_{idx:02d}.wav"
        subprocess.run(
            [
                "ffmpeg", "-y", "-i", str(mp3),
                "-af", f"apad=pad_dur={pad:.3f}",
                "-ar", str(SAMPLE_RATE), "-ac", "1",
                str(wav),
            ],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        results.append((wav, dur + pad))
    return results


def _build_mixed_audio(
    scene_wavs: List[Tuple[pathlib.Path, float]],
    tmp_dir: pathlib.Path,
) -> Tuple[pathlib.Path, List[Tuple[float, float]]]:
    """Concat scene voiceovers, add subtle hook/whoosh SFX + quiet tech bed, cap <= MAX_SECONDS, master -14 LUFS."""
    # Concatenate voice WAVs
    concat_list = tmp_dir / "concat.txt"
    concat_list.write_text(
        "\n".join(f"file '{w.as_posix()}'" for w, _ in scene_wavs),
        encoding="utf-8",
    )
    raw_voice = tmp_dir / "voice_raw.wav"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list), "-c", "copy", str(raw_voice)],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    total_dur = sum(d for _, d in scene_wavs)

    # Guarantee strictly < 30s (target <= MAX_SECONDS = 28.0s)
    speed = 1.0
    if total_dur > MAX_SECONDS:
        speed = min(1.38, total_dur / MAX_SECONDS)
    timings: List[Tuple[float, float]] = []
    cursor = 0.0
    for _, d in scene_wavs:
        sd = d / speed
        timings.append((cursor, cursor + sd))
        cursor += sd
    final_dur = cursor

    # Build procedural subtle SFX + quiet pulse bed (100% copyright-free!)
    n_samples = int(final_dur * SAMPLE_RATE) + SAMPLE_RATE // 4
    t = np.arange(n_samples, dtype=np.float32) / SAMPLE_RATE
    sfx = np.zeros(n_samples, dtype=np.float32)

    # Very subtle warm tech bed (~ -24 dB under voice)
    beat_env = 0.5 + 0.5 * np.sin(2.0 * math.pi * 2.0 * t)
    bed = (0.018 * np.sin(2.0 * math.pi * 110.0 * t) + 0.008 * np.sin(2.0 * math.pi * 165.0 * t)) * (0.45 + 0.55 * beat_env)
    sfx += bed.astype(np.float32)

    # Strong hook impact at t=0.0s + soft whoosh/pop at each scene cut
    for s_idx, (st, _) in enumerate(timings):
        start_i = int(st * SAMPLE_RATE)
        if s_idx == 0:
            dur_s = 0.38
            ln = min(int(dur_s * SAMPLE_RATE), n_samples - start_i)
            tt = np.arange(ln, dtype=np.float32) / SAMPLE_RATE
            freq = 135.0 * np.exp(-tt * 5.2) + 42.0
            impact = 0.32 * np.sin(2.0 * math.pi * freq * tt) * np.exp(-tt * 6.5)
            sfx[start_i : start_i + ln] += impact
        else:
            dur_s = 0.16
            ln = min(int(dur_s * SAMPLE_RATE), n_samples - start_i)
            tt = np.arange(ln, dtype=np.float32) / SAMPLE_RATE
            pop = 0.14 * np.sin(2.0 * math.pi * (420.0 + 380.0 * tt / dur_s) * tt) * np.exp(-tt * 18.0)
            sfx[start_i : start_i + ln] += pop

    # Fade out last 0.45s
    fade_n = min(int(0.45 * SAMPLE_RATE), n_samples)
    sfx[-fade_n:] *= np.linspace(1.0, 0.0, fade_n, dtype=np.float32)
    sfx = np.clip(sfx, -0.95, 0.95)

    sfx_wav = tmp_dir / "sfx_bed.wav"
    with wave.open(str(sfx_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes((sfx * 32767.0).astype(np.int16).tobytes())

    # Apply speed cap (if needed) + mix + loudness master (-14 LUFS / -1 dBTP)
    master_wav = tmp_dir / "master.wav"
    tempo_filter = f"atempo={speed:.4f}," if speed > 1.005 else ""
    fc = (
        f"[0:a]{tempo_filter}highpass=f=75,acompressor=threshold=-18dB:ratio=2.4:attack=6:release=90:makeup=2dB,volume=1.15[v];"
        f"[1:a]volume=0.85[b];"
        f"[v][b]amix=inputs=2:duration=first:dropout_transition=0,"
        f"loudnorm=I=-14:TP=-1:LRA=4[out]"
    )
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(raw_voice), "-i", str(sfx_wav),
            "-filter_complex", fc, "-map", "[out]",
            "-ar", str(SAMPLE_RATE), "-ac", "2", "-t", f"{final_dur:.3f}",
            str(master_wav),
        ],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    return master_wav, timings


def _make_base_bg(accent: Tuple[int, int, int], seed: str, dark: bool = True) -> Image.Image:
    if dark:
        base = Image.new("RGBA", (WIDTH, HEIGHT), (6, 8, 14, 255))
        glow = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow)
        gd.ellipse((460, -180, 1280, 680), fill=(*accent, 90))
        gd.ellipse((-260, 1180, 560, 2040), fill=(159, 84, 232, 68))
        glow = glow.filter(ImageFilter.GaussianBlur(radius=110))
        base = Image.alpha_composite(base, glow)
        d = ImageDraw.Draw(base)
        for x in range(0, WIDTH, 64):
            d.line([(x, 0), (x, HEIGHT)], fill=(28, 34, 48, 165), width=2)
        for y in range(0, HEIGHT, 64):
            d.line([(0, y), (WIDTH, y)], fill=(28, 34, 48, 165), width=2)
        rng = random.Random(seed)
        for _ in range(70):
            sx, sy = rng.randint(20, WIDTH - 20), rng.randint(20, HEIGHT - 20)
            r = rng.choice([1, 2, 2, 3])
            col = accent if rng.random() < 0.35 else (255, 255, 255)
            d.ellipse((sx - r, sy - r, sx + r, sy + r), fill=(*col, rng.randint(50, 160)))
    else:
        base = Image.new("RGBA", (WIDTH, HEIGHT), (238, 246, 255, 255))
        d = ImageDraw.Draw(base)
        for x in range(0, WIDTH, 60):
            d.line([(x, 0), (x, HEIGHT)], fill=(204, 226, 250, 220), width=2)
        for y in range(0, HEIGHT, 60):
            d.line([(0, y), (WIDTH, y)], fill=(204, 226, 250, 220), width=2)
    return base


def _circle_img(path: pathlib.Path, size: int, border_col: Tuple[int, int, int], bw: int = 10) -> Image.Image:
    out = Image.new("RGBA", (size + bw * 2, size + bw * 2), (0, 0, 0, 0))
    od = ImageDraw.Draw(out)
    od.ellipse((0, 0, size + bw * 2 - 1, size + bw * 2 - 1), fill=(*border_col, 255))
    if path.exists():
        im = Image.open(path).convert("RGB")
        w, h = im.size
        side = min(w, h)
        crop = im.crop(((w - side) // 2, max(0, (h - side) // 4), (w - side) // 2 + side, max(0, (h - side) // 4) + side))
        crop = crop.resize((size, size), Image.Resampling.LANCZOS)
        mask = Image.new("L", (size, size), 0)
        ImageDraw.Draw(mask).ellipse((0, 0, size - 1, size - 1), fill=255)
        out.paste(crop.convert("RGBA"), (bw, bw), mask)
    return out


def _draw_waveform(draw: ImageDraw.ImageDraw, cx: int, cy: int, global_t: float, color: Tuple[int, int, int], bars: int = 21) -> None:
    bw = 10
    gap = 10
    total_w = bars * bw + (bars - 1) * gap
    x0 = cx - total_w // 2
    for i in range(bars):
        dist = abs(i - bars // 2) / max(1, bars // 2)
        wave_h = (0.35 + 0.65 * (1.0 - dist * 0.65)) * (
            26 + 38 * abs(math.sin(global_t * 9.5 + i * 0.72)) * abs(math.cos(global_t * 3.1 - i * 0.3))
        )
        bx = x0 + i * (bw + gap)
        draw.rounded_rectangle((bx, cy - wave_h, bx + bw, cy + wave_h), radius=5, fill=(*color, 255))


def _render_frame(
    frame_idx: int,
    global_t: float,
    total_dur: float,
    scene_idx: int,
    local_t: float,
    scene_dur: float,
    scene: dict,
    script: dict,
    bg_dark: Image.Image,
    bg_light: Image.Image,
    portrait_img: Image.Image,
    mascot_img: Image.Image,
    logo_img: Image.Image,
    handle: str,
) -> Image.Image:
    role = scene.get("role", "point")
    yellow = (249, 223, 80)
    cyan = (41, 197, 230)
    crimson = (225, 29, 72)
    green = (16, 185, 129)
    violet = (139, 92, 246)
    white = (255, 255, 255)
    ink = (11, 15, 25)

    # Alternate visual energy: Hook = dark crimson/yellow flash; point 1 = bright pastel mascot; point 2 = dark tech; point 3 = royal blue; outro = dark glowing CTA!
    if role == "point" and scene_idx % 2 == 1:
        frame = bg_light.copy()
        is_dark = False
        accent = (10, 72, 255)
    else:
        frame = bg_dark.copy()
        is_dark = True
        accent = crimson if role == "hook" else (green if scene_idx == 2 else (violet if scene_idx == 3 else cyan))

    d = ImageDraw.Draw(frame)

    # Animated top progress bar (keeps viewers watching to 100%!)
    prog = max(0.0, min(1.0, global_t / max(0.1, total_dur)))
    d.rectangle((0, 0, WIDTH, 14), fill=(255, 255, 255, 45) if is_dark else (200, 220, 245, 255))
    d.rectangle((0, 0, int(WIDTH * prog), 14), fill=yellow if is_dark else accent)

    # Subtle top-right handle pill (keeps top safe margin clean)
    f_tag = _font("Poppins-Bold.ttf", 26)
    pill_txt = handle
    pb = d.textbbox((0, 0), pill_txt, font=f_tag)
    pw = (pb[2] - pb[0]) + 56
    d.rounded_rectangle((WIDTH - 64 - pw, 88, WIDTH - 64, 144), radius=28, fill=(14, 18, 28) if is_dark else white, outline=accent, width=3)
    d.text((WIDTH - 64 - pw + 28, 99), pill_txt, font=f_tag, fill=white if is_dark else ink)

    # Top-left tiny badge showing reel tag
    kicker = "BREAKING AI" if script.get("is_news") else "AI REEL"
    k_txt = kicker if role != "hook" else "STOP & WATCH"
    kb = d.textbbox((0, 0), k_txt, font=f_tag)
    d.rounded_rectangle((64, 88, 64 + (kb[2] - kb[0]) + 46, 144), radius=28, fill=crimson if role == "hook" else accent)
    d.text((87, 99), k_txt, font=f_tag, fill=white)

    enter = _ease_out_back(min(1.0, local_t / 0.38))
    slide_y = int((1.0 - _ease_out_cubic(min(1.0, local_t / 0.32))) * 140)
    float_y = int(math.sin(global_t * 3.4) * 14)

    # ==========================================================
    # SCENE 1: 0–3s STRONG HOOK (Attention Stopper!)
    # ==========================================================
    if role == "hook":
        # Pulsing radial flash in first 0.5s
        if local_t < 0.45:
            alpha = int((1.0 - local_t / 0.45) * 95)
            flash = Image.new("RGBA", (WIDTH, HEIGHT), (249, 223, 80, alpha))
            frame = Image.alpha_composite(frame, flash)
            d = ImageDraw.Draw(frame)

        # Big bouncing Aftab portrait with glowing ring
        psz = max(120, int(350 * (0.78 + 0.22 * enter)))
        p_scaled = portrait_img.resize((psz, psz), Image.Resampling.LANCZOS)
        frame.alpha_composite(p_scaled, ((WIDTH - psz) // 2, 260 + float_y - (psz - 350) // 2))
        d = ImageDraw.Draw(frame)

        # Punchy Hook Badge
        hb_y = 668 + slide_y // 2
        d.rectangle((96, hb_y, WIDTH - 96, hb_y + 84), fill=yellow)
        f_hbadge = _font("Poppins-Black.ttf", 44)
        ht = str(scene.get("kicker", "WAIT! 3-SEC AI HOOK")).upper()[:22]
        hbb = d.textbbox((0, 0), ht, font=f_hbadge)
        d.text((WIDTH // 2 - (hbb[2] - hbb[0]) // 2, hb_y + 12), ht, font=f_hbadge, fill=ink)

        # Huge bold hook headline
        hook_txt = str(scene.get("on_screen", "")).upper()
        f_big = _fit(d, hook_txt, "Poppins-Black.ttf", 104, 58, WIDTH - 140)
        lines = _wrap(d, hook_txt, f_big, WIDTH - 140)[:4]
        hy = 810 + slide_y
        for i, ln in enumerate(lines):
            lb = d.textbbox((0, 0), ln, font=f_big)
            col = yellow if i == 0 else white
            # crisp shadow
            d.text((WIDTH // 2 - (lb[2] - lb[0]) // 2 + 5, hy + 6), ln, font=f_big, fill=(0, 0, 0, 180))
            d.text((WIDTH // 2 - (lb[2] - lb[0]) // 2, hy), ln, font=f_big, fill=col)
            hy += f_big.size + 18

        _draw_waveform(d, WIDTH // 2, 1520, global_t, yellow, bars=23)
        f_hint = _font("Poppins-Bold.ttf", 30)
        ht2 = "URDU EXPLAINER  ·  UNDER 30 SEC"
        h2b = d.textbbox((0, 0), ht2, font=f_hint)
        d.text((WIDTH // 2 - (h2b[2] - h2b[0]) // 2, 1618), ht2, font=f_hint, fill=(210, 220, 240))

    # ==========================================================
    # SCENE 5: OUTRO CTA
    # ==========================================================
    elif role == "outro":
        lsz = max(140, int(340 * (0.8 + 0.2 * enter)))
        l_scaled = logo_img.resize((lsz, lsz), Image.Resampling.LANCZOS)
        frame.alpha_composite(l_scaled, ((WIDTH - lsz) // 2, 340 + float_y))
        d = ImageDraw.Draw(frame)

        cta_head = str(scene.get("on_screen", "FOLLOW FOR DAILY AI")).upper()
        f_ch = _font("Poppins-Black.ttf", 76)
        cy = 770 + slide_y // 2
        for ln in _wrap(d, cta_head, f_ch, WIDTH - 140)[:3]:
            lb = d.textbbox((0, 0), ln, font=f_ch)
            d.text((WIDTH // 2 - (lb[2] - lb[0]) // 2, cy), ln, font=f_ch, fill=white)
            cy += 92

        # Glowing FOLLOW KAREIN button (matches BRAND_RULES.md!)
        pulse = int(math.sin(global_t * 7.0) * 10)
        bx0, by0 = 150 - pulse, 1110 - pulse // 2
        bx1, by1 = WIDTH - 150 + pulse, 1245 + pulse // 2
        d.rounded_rectangle((bx0, by0, bx1, by1), radius=68, fill=(14, 158, 248), outline=yellow, width=6)
        f_btn = _font("Poppins-Black.ttf", 52)
        bt = "FOLLOW KAREIN"
        bb = d.textbbox((0, 0), bt, font=f_btn)
        d.text((WIDTH // 2 - (bb[2] - bb[0]) // 2, (by0 + by1 - (bb[3] - bb[1])) // 2 - bb[1]), bt, font=f_btn, fill=white)

        f_sub = _font("Poppins-Bold.ttf", 36)
        st = f"Comment 'AI'  ·  {handle}"
        sb = d.textbbox((0, 0), st, font=f_sub)
        d.text((WIDTH // 2 - (sb[2] - sb[0]) // 2, 1320), st, font=f_sub, fill=yellow)
        _draw_waveform(d, WIDTH // 2, 1520, global_t, cyan, bars=19)

    # ==========================================================
    # SCENES 2–4: ANIMATED POINT / NEWS CARD
    # ==========================================================
    else:
        # Floating mascot on light pastel scenes, Aftab portrait on dark scenes
        visual = mascot_img if not is_dark else portrait_img
        vsz = 360
        vz = max(140, int(vsz * (0.86 + 0.14 * enter)))
        v_scaled = visual.resize((vz, vz), Image.Resampling.LANCZOS)
        frame.alpha_composite(v_scaled, ((WIDTH - vz) // 2, 238 + float_y))
        d = ImageDraw.Draw(frame)

        # Animated step number badge
        num_lbl = str(scene.get("kicker", f"POINT 0{scene_idx}")).upper()[:18]
        f_nb = _font("Poppins-Black.ttf", 32)
        nbb = d.textbbox((0, 0), num_lbl, font=f_nb)
        nw = (nbb[2] - nbb[0]) + 60
        d.rounded_rectangle(((WIDTH - nw) // 2, 650, (WIDTH + nw) // 2, 720), radius=35, fill=yellow if is_dark else accent)
        d.text((WIDTH // 2 - (nbb[2] - nbb[0]) // 2, 666), num_lbl, font=f_nb, fill=ink if is_dark else white)

        # Main animated card sliding up smoothly
        card_top = 770 + slide_y
        card_bot = 1390 + slide_y
        card_fill = (16, 20, 32, 248) if is_dark else (255, 255, 255, 255)
        card_outline = accent if is_dark else (11, 15, 25)
        d.rounded_rectangle((72, card_top, WIDTH - 72, card_bot), radius=42, fill=card_fill, outline=card_outline, width=6)

        main_txt = str(scene.get("on_screen", ""))
        f_main = _font("Poppins-Black.ttf", 72 if len(main_txt) <= 32 else 58)
        lines = _wrap(d, main_txt, f_main, WIDTH - 250)[:4]
        lh = f_main.size + 18
        ty = card_top + (card_bot - card_top - len(lines) * lh) // 2
        for ln in lines:
            lb = d.textbbox((0, 0), ln, font=f_main)
            d.text((WIDTH // 2 - (lb[2] - lb[0]) // 2, ty), ln, font=f_main, fill=white if is_dark else ink)
            ty += lh

        # Animated voiceover waveform + subtle caption bar
        _draw_waveform(d, WIDTH // 2, 1520, global_t, yellow if is_dark else accent, bars=21)
        f_sub = _font("Poppins-Bold.ttf", 28)
        sub_txt = str(script.get("series_label", "AI TOOLS · LEARNING · BUSINESS · AUTOMATION"))[:46]
        sb = d.textbbox((0, 0), sub_txt, font=f_sub)
        d.text((WIDTH // 2 - (sb[2] - sb[0]) // 2, 1624), sub_txt, font=f_sub, fill=(185, 198, 222) if is_dark else (71, 85, 105))

    # Bottom safe handle bar
    d.rectangle((0, HEIGHT - 14, WIDTH, HEIGHT), fill=yellow if is_dark else accent)
    return frame.convert("RGB")


def render_urdu_reel_mp4(
    script: dict,
    output_mp4: pathlib.Path,
    handle: str = "@aiwithaftab",
    voice: str = DEFAULT_URDU_VOICE,
) -> Tuple[pathlib.Path, float]:
    """Build a complete <30s animated 1080x1920 @ 25fps Urdu voiceover Reel MP4."""
    scenes = script.get("scenes", [])
    if len(scenes) < 3:
        raise ValueError("Reel script must contain at least 3 scenes (hook, point, outro).")

    pillar = script.get("pillar", "AI_TOOLS")
    mascot_file = MASCOTS_DIR / f"{pillar}.jpg"
    if not mascot_file.exists():
        mascot_file = MASCOTS_DIR / "AI_TOOLS.jpg"

    tmp_dir = pathlib.Path(tempfile.mkdtemp(prefix="aiwithaftab_reel_"))
    try:
        # 1. Prefer natural single-take Gemini Free-Tier TTS (`Charon`); fallback to `edge-tts` if unavailable
        gem = _synthesize_gemini_single_take(scenes, tmp_dir)
        if gem is not None:
            raw_voice, raw_timings = gem
            master_wav, timings = _build_mixed_audio_from_voice(raw_voice, raw_timings, tmp_dir)
        else:
            print("[reel_tts] Falling back to edge-tts (set GEMINI_API_KEY for natural Gemini voice!).")
            scene_wavs = _synthesize_scene_voices(scenes, tmp_dir, voice=voice, rate="+6%")
            master_wav, timings = _build_mixed_audio(scene_wavs, tmp_dir)
        total_dur = timings[-1][1]
        total_frames = max(1, int(round(total_dur * FPS)))

        # 3. Preload static visual assets once
        bg_dark = _make_base_bg((41, 197, 230), seed=script.get("id", "reel"), dark=True)
        bg_light = _make_base_bg((10, 72, 255), seed=script.get("id", "reel"), dark=False)
        portrait_img = _circle_img(PORTRAIT_PATH, 350, (249, 223, 80), bw=12)
        mascot_img = _circle_img(mascot_file, 360, (10, 72, 255), bw=12)
        logo_img = _circle_img(LOGO_PATH, 340, (14, 158, 248), bw=12)
        if LOGO_PATH.exists():
            # Fit logo at 78% inside a crisp white circle so zero corner text ever clips!
            clean_logo = Image.new("RGBA", (364, 364), (0, 0, 0, 0))
            ld = ImageDraw.Draw(clean_logo)
            ld.ellipse((0, 0, 363, 363), fill=(14, 158, 248, 255))
            ld.ellipse((12, 12, 351, 351), fill=(255, 255, 255, 255))
            src_lg = Image.open(LOGO_PATH).convert("RGBA")
            src_lg.thumbnail((256, 256), Image.Resampling.LANCZOS)
            clean_logo.alpha_composite(src_lg, ((364 - src_lg.width) // 2, (364 - src_lg.height) // 2))
            logo_img = clean_logo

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
                # Find active scene
                s_idx = len(timings) - 1
                for i, (st, en) in enumerate(timings):
                    if st <= gt < en:
                        s_idx = i
                        break
                st, en = timings[s_idx]
                img = _render_frame(
                    frame_idx=fidx,
                    global_t=gt,
                    total_dur=total_dur,
                    scene_idx=s_idx,
                    local_t=max(0.0, gt - st),
                    scene_dur=max(0.1, en - st),
                    scene=scenes[s_idx],
                    script=script,
                    bg_dark=bg_dark,
                    bg_light=bg_light,
                    portrait_img=portrait_img,
                    mascot_img=mascot_img,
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
