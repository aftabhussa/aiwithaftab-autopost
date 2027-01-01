"""
Professional Motion-Graphics Urdu Voiceover Reel Builder (1080x1920 @ 25fps, 30-50s) for @aiwithaftab.

Production features ($0/month, pure Pillow + numpy + FFmpeg — GitHub Actions ready!):
  - Natural single-take Gemini Free-Tier TTS (`gemini-2.5-flash-preview-tts`, voice `Charon`)
    with automatic `edge-tts` fallback
  - Custom warm lo-fi/editorial tech music bed (soft Rhodes-style chords, ZERO harsh sine hum!)
  - True RMS speech-activity AUTO-DUCKING (music smoothly ducks to -24 dB during speech
    and swells to -15 dB during pauses, transitions, Intro opening, and Outro tail)
  - Synthesized motion-graphics SFX synced to the timeline:
      whoosh (transitions), pop (bullet/bar entrances), click (arrow snaps),
      riser (chart reveals), chime (takeaway & Outro CTA)
  - Dynamic script-driven motion graphics (6 distinct visual layouts):
      intro, flow_diagram, bar_chart, line_trend, comparison, checklist, outro
  - Bold kinetic typography (highlighted keywords, animated underline sweep, count-up numbers)
  - Self-drawing arrows, node connectors, live voice-reactive equalizer strip
  - 4 smooth rotating transitions (push-slide, diagonal accent wipe, zoom-fade, cross-dissolve)
  - Broadcast master mix: FFmpeg H.264 yuv420p, AAC 128k, -14 LUFS / -1.5 dBTP, +faststart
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
from typing import Dict, List, Optional, Tuple

import numpy as np
import requests
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"
FONTS_DIR = ASSETS_DIR / "fonts"
LOGO_PATH = ASSETS_DIR / "ai_with_aftab_logo.png"
PORTRAIT_PATH = ASSETS_DIR / "aftab_portrait.jpg"
CUTOUT_PATH = ASSETS_DIR / "aftab_portrait_cutout.png"

WIDTH, HEIGHT = 1080, 1920
FPS = 25
SAMPLE_RATE = 44100
MAX_SECONDS = 54.0
TRANS_DUR = 0.30  # Smooth 300ms transitions (~7-8 frames at 25fps)

DEFAULT_URDU_VOICE = "ur-PK-AsadNeural"
DEFAULT_GEMINI_TTS_VOICE = "Charon"
GEMINI_TTS_MODELS = ("gemini-3.1-flash-tts-preview", "gemini-2.5-flash-preview-tts")

# Official brand tokens
BG_DARK = (7, 10, 18)
BG_LIGHT = (245, 248, 253)
SURFACE_CARD_DARK = (15, 23, 38)
SURFACE_CARD_LIGHT = (255, 255, 255)
CYAN = (41, 197, 230)
BLUE = (14, 158, 248)
ROYAL = (29, 78, 216)
YELLOW = (249, 223, 80)
GOLD = (229, 184, 42)
EMERALD = (16, 185, 129)
CRIMSON = (239, 68, 68)
NAVY = (15, 23, 42)
SLATE = (71, 85, 105)
MUTED = (148, 163, 184)
WHITE = (255, 255, 255)
RIM_CYAN = (56, 189, 248)
RIM_GOLD = (250, 204, 21)

ROLE_PILL_TEXT = "AI AGENT | AUTOMATION | CONSULTANT"


# ==============================================================================
# FONT & TEXT HELPERS
# ==============================================================================
def _font(name: str, size: int, variation: str | None = None) -> ImageFont.FreeTypeFont:
    p = FONTS_DIR / name
    if p.exists():
        f = ImageFont.truetype(str(p), size=size)
        if variation and hasattr(f, "set_variation_by_name"):
            try:
                f.set_variation_by_name(variation)
            except Exception:
                pass
        return f
    for alt in ("ArchivoBlack-Regular.ttf", "Poppins-Black.ttf", "Poppins-Bold.ttf", "JetBrainsMono-Bold.ttf"):
        ap = FONTS_DIR / alt
        if ap.exists():
            return ImageFont.truetype(str(ap), size=size)
    return ImageFont.load_default()  # type: ignore[return-value]


def _inter(size: int, weight: str = "Bold") -> ImageFont.FreeTypeFont:
    if (FONTS_DIR / "Inter.ttf").exists():
        return _font("Inter.ttf", size, variation=weight)
    return _font("Poppins-Bold.ttf", size)


def _archivo(size: int) -> ImageFont.FreeTypeFont:
    return _font("ArchivoBlack-Regular.ttf", size)


def _mono(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    return _font("JetBrainsMono-Bold.ttf" if bold else "JetBrainsMono-Regular.ttf", size)


def _text_size(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont) -> Tuple[int, int]:
    b = draw.textbbox((0, 0), text, font=font)
    return b[2] - b[0], b[3] - b[1]


def _fit(draw: ImageDraw.ImageDraw, text: str, font_name: str, start: int, minimum: int, max_w: int) -> ImageFont.FreeTypeFont:
    s = start
    while s >= minimum:
        f = _font(font_name, s)
        if _text_size(draw, text, f)[0] <= max_w:
            return f
        s -= 2
    return _font(font_name, minimum)


def _wrap(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_w: int) -> List[str]:
    words = text.split()
    if not words:
        return []
    out: List[str] = []
    cur = words[0]
    for w in words[1:]:
        cand = f"{cur} {w}"
        if _text_size(draw, cand, font)[0] <= max_w:
            cur = cand
        else:
            out.append(cur)
            cur = w
    out.append(cur)
    return out


# ==============================================================================
# EASING CURVES
# ==============================================================================
def _clamp01(t: float) -> float:
    return 0.0 if t < 0.0 else (1.0 if t > 1.0 else t)


def _ease_out_cubic(t: float) -> float:
    t = _clamp01(t)
    return 1.0 - (1.0 - t) ** 3


def _ease_out_back(t: float, overshoot: float = 1.35) -> float:
    t = _clamp01(t)
    c3 = overshoot + 1.0
    return 1.0 + c3 * ((t - 1.0) ** 3) + overshoot * ((t - 1.0) ** 2)


def _ease_in_out_cubic(t: float) -> float:
    t = _clamp01(t)
    return 4 * t * t * t if t < 0.5 else 1 - ((-2 * t + 2) ** 3) / 2


# ==============================================================================
# TTS & TIMING
# ==============================================================================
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
            resp = requests.post(url, params={"key": api_key}, json=payload, timeout=45)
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


# ==============================================================================
# PRO AUDIO ENGINE: WARM MUSIC BED + SCRIPT-SYNCED DUCKING + SFX
# ==============================================================================
def _read_wav_float(path: pathlib.Path) -> np.ndarray:
    with wave.open(str(path), "rb") as wf:
        n_ch = wf.getnchannels()
        n_fr = wf.getnframes()
        raw = wf.readframes(n_fr)
    data = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if n_ch == 2:
        return data.reshape(-1, 2).mean(axis=1)
    return data


def _write_stereo_wav(path: pathlib.Path, left: np.ndarray, right: np.ndarray) -> None:
    peak = max(float(np.max(np.abs(left))), float(np.max(np.abs(right))), 1e-6)
    if peak > 0.96:
        scale = 0.96 / peak
        left = left * scale
        right = right * scale
    inter = np.empty((len(left) * 2,), dtype=np.int16)
    inter[0::2] = np.clip(left * 32767.0, -32768, 32767).astype(np.int16)
    inter[1::2] = np.clip(right * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(inter.tobytes())


def _lowpass_smooth(x: np.ndarray, window: int) -> np.ndarray:
    """Fast box/triangular smoothing low-pass filter (pure numpy, zero scipy needed)."""
    if window <= 1:
        return x
    k = np.hanning(window + 2)[1:-1]
    k /= np.sum(k)
    return np.convolve(x, k, mode="same")


def _synth_music_bed(n_samples: int, seed: int = 42) -> Tuple[np.ndarray, np.ndarray]:
    """Warm, modern Rhodes-style corporate-tech ambient bed (Fmaj7 -> Dm7 -> Bbmaj7 -> C6, 96 BPM)."""
    rng = np.random.default_rng(seed)
    t = np.arange(n_samples, dtype=np.float32) / SAMPLE_RATE
    left = np.zeros(n_samples, dtype=np.float32)
    right = np.zeros(n_samples, dtype=np.float32)

    # Chord progression in Hz (warm low-mid voicing, never shrill)
    chords = [
        [174.61, 220.00, 261.63, 329.63],  # Fmaj7
        [146.83, 174.61, 220.00, 261.63],  # Dm7
        [116.54, 174.61, 220.00, 293.66],  # Bbmaj7
        [130.81, 164.81, 196.00, 220.00],  # C6
    ]
    bar_dur = 2.50  # 96 BPM, 4 beats per bar
    n_bars = int(math.ceil((n_samples / SAMPLE_RATE) / bar_dur)) + 1

    for bar in range(n_bars):
        chord = chords[bar % len(chords)]
        start_s = int(bar * bar_dur * SAMPLE_RATE)
        dur_s = int((bar_dur + 0.35) * SAMPLE_RATE)
        end_s = min(n_samples, start_s + dur_s)
        if start_s >= n_samples:
            break
        seg_len = end_s - start_s
        lt = np.arange(seg_len, dtype=np.float32) / SAMPLE_RATE

        # Soft swelling electric-piano pad envelope (zero abrupt clicks!)
        env = np.minimum(lt / 0.14, 1.0) * np.exp(-lt * 0.52)
        pad_l = np.zeros(seg_len, dtype=np.float32)
        pad_r = np.zeros(seg_len, dtype=np.float32)
        for ni, freq in enumerate(chord):
            # Subtle stereo detune chorus
            det = 0.28 * (ni - 1.5)
            tone_l = 0.65 * np.sin(2 * np.pi * (freq + det) * lt) + 0.18 * np.sin(2 * np.pi * (freq * 2) * lt) * np.exp(-lt * 1.4)
            tone_r = 0.65 * np.sin(2 * np.pi * (freq - det) * lt) + 0.18 * np.sin(2 * np.pi * (freq * 2) * lt) * np.exp(-lt * 1.4)
            gain = 0.22 if ni == 0 else 0.14
            pad_l += tone_l * gain
            pad_r += tone_r * gain
        left[start_s:end_s] += pad_l * env
        right[start_s:end_s] += pad_r * env

        # Soft rhythmic pluck arpeggio (clean subtle tech energy)
        beat = bar_dur / 4.0
        for bi in range(4):
            ps = start_s + int(bi * beat * SAMPLE_RATE)
            pe = min(n_samples, ps + int(0.45 * SAMPLE_RATE))
            if ps >= n_samples:
                break
            pt = np.arange(pe - ps, dtype=np.float32) / SAMPLE_RATE
            f_arp = chord[(bi + bar) % len(chord)] * 2.0
            penv = np.minimum(pt / 0.012, 1.0) * np.exp(-pt * 7.2)
            pluck = (0.8 * np.sin(2 * np.pi * f_arp * pt) + 0.15 * np.sin(2 * np.pi * f_arp * 2 * pt)) * penv * 0.075
            pan = 0.65 if bi % 2 == 0 else 0.35
            left[ps:pe] += pluck * pan
            right[ps:pe] += pluck * (1.0 - pan)

        # Gentle deep sub-kick pulse on beats 1 & 3 (feels modern & rhythmic without drowning voice)
        for bi in (0, 2):
            ks = start_s + int(bi * beat * SAMPLE_RATE)
            ke = min(n_samples, ks + int(0.18 * SAMPLE_RATE))
            if ks >= n_samples:
                break
            kt = np.arange(ke - ks, dtype=np.float32) / SAMPLE_RATE
            kfreq = 92.0 * np.exp(-kt * 18.0) + 46.0
            kphase = 2 * np.pi * np.cumsum(kfreq) / SAMPLE_RATE
            kick = np.sin(kphase) * np.exp(-kt * 16.0) * 0.18
            left[ks:ke] += kick
            right[ks:ke] += kick

        # Ultra-soft airy shaker tick on off-beats
        for bi in (0.5, 1.5, 2.5, 3.5):
            hs = start_s + int(bi * beat * SAMPLE_RATE)
            he = min(n_samples, hs + int(0.055 * SAMPLE_RATE))
            if hs >= n_samples:
                break
            ht = np.arange(he - hs, dtype=np.float32) / SAMPLE_RATE
            noise = rng.standard_normal(he - hs).astype(np.float32)
            noise = np.diff(noise, prepend=0.0)  # Gentle high-pass tilt
            tick = noise * np.exp(-ht * 68.0) * 0.022
            left[hs:he] += tick
            right[hs:he] += tick

    # Silky warm low-pass roll-off so voice owns 1-4 kHz clarity
    left = _lowpass_smooth(left, 27)
    right = _lowpass_smooth(right, 27)

    # Normalize bed nicely to RMS ~ 0.14 before ducking
    rms = max(float(np.sqrt(np.mean(0.5 * (left * left + right * right)))), 1e-6)
    norm = 0.14 / rms
    left *= norm
    right *= norm

    # Smooth fade in/out over whole track
    fade_in = min(n_samples, int(0.28 * SAMPLE_RATE))
    fade_out = min(n_samples, int(0.75 * SAMPLE_RATE))
    left[:fade_in] *= np.linspace(0, 1, fade_in, dtype=np.float32)
    right[:fade_in] *= np.linspace(0, 1, fade_in, dtype=np.float32)
    left[-fade_out:] *= np.linspace(1, 0, fade_out, dtype=np.float32)
    right[-fade_out:] *= np.linspace(1, 0, fade_out, dtype=np.float32)
    return left, right


def _compute_duck_gain(voice: np.ndarray) -> np.ndarray:
    """True speech-activity sidechain envelope: ducks music during Urdu speech, swells on pauses."""
    hop = int(0.02 * SAMPLE_RATE)  # 20ms analysis window
    n_hops = int(math.ceil(len(voice) / hop))
    padded = np.pad(voice, (0, n_hops * hop - len(voice)))
    frames = padded.reshape(n_hops, hop)
    rms = np.sqrt(np.mean(frames * frames, axis=1) + 1e-12)

    # Speech threshold relative to track peak RMS
    ref = max(float(np.percentile(rms, 90)), 0.04)
    active = np.clip((rms - ref * 0.10) / (ref * 0.28), 0.0, 1.0)

    # Asymmetric follower: fast duck attack (~60ms), silky release (~420ms)
    att = 0.42
    rel = 0.065
    env = np.zeros_like(active)
    cur = 0.0
    for i, a in enumerate(active):
        if a > cur:
            cur = cur + att * (a - cur)
        else:
            cur = cur + rel * (a - cur)
        env[i] = cur

    # Duck smoothly between 0.34 (pauses/transitions/outro) and 0.105 (active speech)
    gain_hops = 0.34 * (1.0 - env) + 0.105 * env
    x_old = np.linspace(0, 1, n_hops, dtype=np.float32)
    x_new = np.linspace(0, 1, len(voice), dtype=np.float32)
    return np.interp(x_new, x_old, gain_hops).astype(np.float32)


def _compute_frame_rms_env(voice: np.ndarray, total_frames: int) -> np.ndarray:
    """Per-video-frame voice RMS [0..1] for live audio-reactive equalizer bars."""
    env = np.zeros(total_frames, dtype=np.float32)
    spf = max(1, SAMPLE_RATE // FPS)
    for fi in range(total_frames):
        st = fi * spf
        en = min(len(voice), st + spf)
        if st >= len(voice):
            break
        seg = voice[st:en]
        env[fi] = float(np.sqrt(np.mean(seg * seg) + 1e-12))
    p95 = max(float(np.percentile(env, 95)), 0.05)
    norm = np.clip(env / p95, 0.0, 1.0)
    # Smooth visually so bars dance organically
    out = np.zeros_like(norm)
    cur = 0.0
    for i, v in enumerate(norm):
        cur = cur + (0.65 if v > cur else 0.25) * (v - cur)
        out[i] = cur
    return out


def _sfx_whoosh(rng: np.random.Generator, dur: float = 0.28) -> Tuple[np.ndarray, np.ndarray]:
    n = int(dur * SAMPLE_RATE)
    t = np.linspace(0, 1, n, dtype=np.float32)
    noise = rng.standard_normal(n).astype(np.float32)
    # Soft swept smoothing simulates bandpass filter movement without scipy
    low = _lowpass_smooth(noise, 45)
    mid = _lowpass_smooth(noise, 14)
    high = _lowpass_smooth(noise, 5)
    swept = (1 - t) * low + 1.15 * np.sin(np.pi * t) * (mid - low) + t * (high - mid) * 0.55
    env = np.maximum(0.0, np.sin(np.pi * t)) ** 1.6
    sig = swept * env * 0.34
    pan_l = np.sqrt(np.clip(1.0 - t * 0.8, 0.1, 1.0))
    pan_r = np.sqrt(np.clip(0.2 + t * 0.8, 0.1, 1.0))
    return sig * pan_l, sig * pan_r


def _sfx_pop(dur: float = 0.085, freq: float = 340.0) -> Tuple[np.ndarray, np.ndarray]:
    n = int(dur * SAMPLE_RATE)
    t = np.arange(n, dtype=np.float32) / SAMPLE_RATE
    f = freq * (1.0 + 0.9 * np.exp(-t * 58.0))
    ph = 2 * np.pi * np.cumsum(f) / SAMPLE_RATE
    sig = np.sin(ph) * np.exp(-t * 42.0) * np.minimum(t / 0.004, 1.0) * 0.19
    return sig, sig


def _sfx_click(dur: float = 0.032) -> Tuple[np.ndarray, np.ndarray]:
    n = int(dur * SAMPLE_RATE)
    t = np.arange(n, dtype=np.float32) / SAMPLE_RATE
    sig = (np.sin(2 * np.pi * 1280.0 * t) + 0.4 * np.sin(2 * np.pi * 2460.0 * t)) * np.exp(-t * 140.0) * 0.085
    return sig, sig


def _sfx_chime(dur: float = 0.52) -> Tuple[np.ndarray, np.ndarray]:
    n = int(dur * SAMPLE_RATE)
    t = np.arange(n, dtype=np.float32) / SAMPLE_RATE
    env = np.minimum(t / 0.015, 1.0) * np.exp(-t * 5.2)
    sig = (
        0.55 * np.sin(2 * np.pi * 523.25 * t) +
        0.35 * np.sin(2 * np.pi * 659.25 * t) +
        0.25 * np.sin(2 * np.pi * 783.99 * t)
    ) * env * 0.11
    return sig * 0.92, sig * 1.0


def _sfx_riser(rng: np.random.Generator, dur: float = 0.42) -> Tuple[np.ndarray, np.ndarray]:
    n = int(dur * SAMPLE_RATE)
    t = np.linspace(0, 1, n, dtype=np.float32)
    noise = _lowpass_smooth(rng.standard_normal(n).astype(np.float32), 16)
    tone = np.sin(2 * np.pi * np.cumsum(260.0 + 520.0 * (t ** 2)) / SAMPLE_RATE) * 0.06
    env = (t ** 1.8) * np.minimum((1.0 - t) / 0.08, 1.0)
    sig = (noise * 0.20 + tone) * env
    return sig * 0.95, sig * 1.0


def _mix_sfx_at(left: np.ndarray, right: np.ndarray, time_s: float, clip: Tuple[np.ndarray, np.ndarray], gain: float = 1.0) -> None:
    cl, cr = clip
    st = int(max(0.0, time_s) * SAMPLE_RATE)
    if st >= len(left):
        return
    en = min(len(left), st + len(cl))
    ln = en - st
    left[st:en] += cl[:ln] * gain
    right[st:en] += cr[:ln] * gain


def _master_audio_with_music_and_sfx(
    raw_voice_wav: pathlib.Path,
    timings: List[Tuple[float, float]],
    scene_visuals: List[str],
    tmp_dir: pathlib.Path,
) -> Tuple[pathlib.Path, List[Tuple[float, float]], np.ndarray]:
    """Master clean voice + ducked ambient Rhodes bed + script-synced SFX -> -14 LUFS WAV."""
    total_dur = timings[-1][1]
    speed = 1.0
    if total_dur > MAX_SECONDS:
        speed = min(1.16, total_dur / MAX_SECONDS)
    scaled = [(st / speed, en / speed) for st, en in timings]
    final_dur = scaled[-1][1] + 0.45  # Give Outro music a clean brief breath!
    scaled[-1] = (scaled[-1][0], final_dur)

    # 1) Clean studio voice chain (EQ clarity + gentle compression + tempo guard)
    tempo = f"atempo={speed:.4f}," if speed > 1.01 else ""
    voice_clean = tmp_dir / "voice_clean.wav"
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(raw_voice_wav),
            "-af", (
                f"{tempo}highpass=f=70,lowpass=f=13500,"
                "equalizer=f=160:t=q:w=1.2:g=1.6,"
                "equalizer=f=3200:t=q:w=1.4:g=1.5,"
                "acompressor=threshold=-20dB:ratio=2.2:attack=8:release=110:makeup=1.5dB,"
                "apad=pad_dur=0.50,"
                "loudnorm=I=-15:TP=-2.0:LRA=5"
            ),
            "-ar", str(SAMPLE_RATE), "-ac", "1",
            str(voice_clean),
        ],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )

    voice = _read_wav_float(voice_clean)
    n_samples = int(round(final_dur * SAMPLE_RATE))
    if len(voice) < n_samples:
        voice = np.pad(voice, (0, n_samples - len(voice)))
    else:
        voice = voice[:n_samples]

    # 2) Synthesize warm music bed + compute true voice-activity ducking envelope
    mus_l, mus_r = _synth_music_bed(n_samples, seed=108)
    duck = _compute_duck_gain(voice)
    mix_l = voice.copy() + mus_l * duck
    mix_r = voice.copy() + mus_r * duck

    # 3) Place crisp motion-graphics SFX aligned with real visual animations & cuts
    rng = np.random.default_rng(77)
    whoosh = _sfx_whoosh(rng, 0.28)
    riser = _sfx_riser(rng, 0.40)
    click = _sfx_click()
    chime = _sfx_chime()
    pops = [_sfx_pop(0.08, 320 + i * 48) for i in range(4)]

    # Soft intro opening pop + subtle riser
    _mix_sfx_at(mix_l, mix_r, 0.04, pops[0], gain=0.9)
    _mix_sfx_at(mix_l, mix_r, 0.25, pops[1], gain=0.65)

    for si, (st, en) in enumerate(scaled):
        vis = scene_visuals[si]
        if si > 0:
            _mix_sfx_at(mix_l, mix_r, max(0.0, st - 0.14), whoosh, gain=0.92)
        if vis in ("bar_chart", "line_trend"):
            _mix_sfx_at(mix_l, mix_r, max(0.0, st + 0.04), riser, gain=0.68)
            for bi in range(3):
                _mix_sfx_at(mix_l, mix_r, st + 0.34 + bi * 0.22, pops[bi % 4], gain=0.58)
        elif vis == "flow_diagram":
            for ni in range(4):
                _mix_sfx_at(mix_l, mix_r, st + 0.18 + ni * 0.28, pops[ni % 4], gain=0.62)
                if ni < 3:
                    _mix_sfx_at(mix_l, mix_r, st + 0.36 + ni * 0.28, click, gain=0.85)
        elif vis == "comparison":
            _mix_sfx_at(mix_l, mix_r, st + 0.18, pops[0], gain=0.68)
            _mix_sfx_at(mix_l, mix_r, st + 0.46, click, gain=0.85)
            _mix_sfx_at(mix_l, mix_r, st + 0.56, pops[2], gain=0.72)
        elif vis == "checklist":
            for bi in range(3):
                _mix_sfx_at(mix_l, mix_r, st + 0.18 + bi * 0.24, pops[bi % 4], gain=0.55)
        elif vis == "outro":
            _mix_sfx_at(mix_l, mix_r, st + 0.14, chime, gain=0.95)
        # Subtle chime on second-to-last Key Takeaway slide too
        if si == len(scaled) - 2 and vis != "outro":
            _mix_sfx_at(mix_l, mix_r, st + 0.20, chime, gain=0.62)

    pre_master = tmp_dir / "pre_master.wav"
    _write_stereo_wav(pre_master, mix_l, mix_r)

    master = tmp_dir / "master.wav"
    fade_out_st = max(0.3, final_dur - 0.55)
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(pre_master),
            "-af", f"afade=t=in:st=0:d=0.05,afade=t=out:st={fade_out_st:.3f}:d=0.55,loudnorm=I=-14:TP=-1.5:LRA=6",
            "-ar", str(SAMPLE_RATE), "-ac", "2",
            str(master),
        ],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )

    total_frames = max(1, int(round(final_dur * FPS)))
    rms_env = _compute_frame_rms_env(voice, total_frames)
    return master, scaled, rms_env


# ==============================================================================
# VISUAL ASSETS, BACKGROUNDS & VECTOR PRIMITIVES
# ==============================================================================
def _build_base_backgrounds() -> Tuple[Image.Image, Image.Image]:
    dark = Image.new("RGBA", (WIDTH, HEIGHT), (*BG_DARK, 255))
    glow = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse((380, -160, 1280, 700), fill=(*BLUE, 66))
    gd.ellipse((-260, 1220, 560, 2060), fill=(*CYAN, 48))
    gd.ellipse((620, 1080, 1260, 1740), fill=(*GOLD, 24))
    glow = glow.filter(ImageFilter.GaussianBlur(radius=120))
    dark = Image.alpha_composite(dark, glow)
    # True alpha-composited subtle 15% opacity blueprint grid (NEVER overwrites background alpha!)
    grid_layer = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    dd = ImageDraw.Draw(grid_layer)
    for x in range(0, WIDTH, 64):
        dd.line([(x, 0), (x, HEIGHT)], fill=(255, 255, 255, 38), width=1)
    for y in range(0, HEIGHT, 64):
        dd.line([(0, y), (WIDTH, y)], fill=(255, 255, 255, 38), width=1)
    dark = Image.alpha_composite(dark, grid_layer)

    light = Image.new("RGBA", (WIDTH, HEIGHT), (*BG_LIGHT, 255))
    lg = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    lgd = ImageDraw.Draw(lg)
    lgd.ellipse((520, -140, 1260, 560), fill=(191, 219, 254, 96))
    lgd.ellipse((-200, 1340, 500, 1980), fill=(186, 230, 253, 84))
    lg = lg.filter(ImageFilter.GaussianBlur(radius=110))
    light = Image.alpha_composite(light, lg)
    dot_layer = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    ld = ImageDraw.Draw(dot_layer)
    for x in range(54, WIDTH, 54):
        for y in range(54, HEIGHT, 54):
            ld.ellipse((x - 1, y - 1, x + 1, y + 1), fill=(100, 116, 139, 38))
    light = Image.alpha_composite(light, dot_layer)
    return dark, light


def _faded_cutout(target_h: int = 660, side_fade_ratio: float = 0.22, bottom_start_ratio: float = 0.62) -> Image.Image:
    if CUTOUT_PATH.exists():
        src = Image.open(CUTOUT_PATH).convert("RGBA")
    elif PORTRAIT_PATH.exists():
        src = Image.open(PORTRAIT_PATH).convert("RGBA")
    else:
        return Image.new("RGBA", (1, 1), (0, 0, 0, 0))
    scale = target_h / max(1, src.height)
    tw = max(1, int(round(src.width * scale)))
    resized = src.resize((tw, target_h), Image.Resampling.LANCZOS)

    fade = Image.new("L", (tw, target_h), 255)
    fd = ImageDraw.Draw(fade)
    side_fade = max(1, int(tw * side_fade_ratio))
    for x in range(side_fade):
        val = int(255 * ((x / side_fade) ** 1.45))
        fd.line([(x, 0), (x, target_h)], fill=val)
        fd.line([(tw - 1 - x, 0), (tw - 1 - x, target_h)], fill=val)

    bstart = int(target_h * bottom_start_ratio)
    span = max(1, target_h - bstart)
    bramp = Image.new("L", (tw, target_h), 255)
    bd = ImageDraw.Draw(bramp)
    for y in range(bstart, target_h):
        t = (y - bstart) / span
        bd.line([(0, y), (tw, y)], fill=int(255 * (1.0 - (t ** 1.3))))

    alpha = resized.getchannel("A")
    out = resized.copy()
    out.putalpha(ImageChops.multiply(alpha, ImageChops.multiply(fade, bramp)))
    return out


def _clean_logo_badge(size: int = 230) -> Image.Image:
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(out)
    d.ellipse((0, 0, size - 1, size - 1), fill=(*BLUE, 255))
    d.ellipse((9, 9, size - 10, size - 10), fill=(10, 14, 17, 255))
    if LOGO_PATH.exists():
        lg = Image.open(LOGO_PATH).convert("RGBA")
        inner = int(size * 0.78)
        lg.thumbnail((inner, inner), Image.Resampling.LANCZOS)
        out.alpha_composite(lg, ((size - lg.width) // 2, (size - lg.height) // 2))
    return out


def _draw_arrow_segment(
    draw: ImageDraw.ImageDraw,
    p0: Tuple[float, float],
    p1: Tuple[float, float],
    progress: float,
    color: Tuple[int, int, int],
    width: int = 7,
    head_len: float = 22.0,
) -> None:
    """Self-drawing straight arrow from p0 -> p1 with crisp arrowhead."""
    progress = _ease_out_cubic(_clamp01(progress))
    if progress <= 0.02:
        return
    x0, y0 = p0
    x1, y1 = p1
    ex = x0 + (x1 - x0) * progress
    ey = y0 + (y1 - y0) * progress
    draw.line([(x0, y0), (ex, ey)], fill=(*color, 255), width=width)
    dx, dy = x1 - x0, y1 - y0
    dist = max(math.hypot(dx, dy), 1e-6)
    ux, uy = dx / dist, dy / dist
    px, py = -uy, ux
    if progress > 0.25:
        hl = min(head_len, dist * progress * 0.45)
        hw = hl * 0.58
        tip = (ex, ey)
        left_pt = (ex - ux * hl + px * hw, ey - uy * hl + py * hw)
        right_pt = (ex - ux * hl - px * hw, ey - uy * hl - py * hw)
        draw.polygon([tip, left_pt, right_pt], fill=(*color, 255))


def _draw_curved_arrow(
    draw: ImageDraw.ImageDraw,
    p0: Tuple[float, float],
    ctrl: Tuple[float, float],
    p2: Tuple[float, float],
    progress: float,
    color: Tuple[int, int, int],
    width: int = 6,
    head_len: float = 20.0,
) -> None:
    """Self-drawing smooth quadratic Bezier arrow."""
    progress = _ease_out_cubic(_clamp01(progress))
    if progress <= 0.03:
        return
    steps = max(6, int(28 * progress))
    pts: List[Tuple[float, float]] = []
    for i in range(steps + 1):
        t = (i / steps) * progress
        mt = 1.0 - t
        x = mt * mt * p0[0] + 2 * mt * t * ctrl[0] + t * t * p2[0]
        y = mt * mt * p0[1] + 2 * mt * t * ctrl[1] + t * t * p2[1]
        pts.append((x, y))
    draw.line(pts, fill=(*color, 255), width=width, joint="curve")
    if len(pts) >= 2:
        dx = pts[-1][0] - pts[-2][0]
        dy = pts[-1][1] - pts[-2][1]
        dist = max(math.hypot(dx, dy), 1e-6)
        ux, uy = dx / dist, dy / dist
        px, py = -uy, ux
        ex, ey = pts[-1]
        draw.polygon(
            [
                (ex + ux * 6, ey + uy * 6),
                (ex - ux * head_len + px * (head_len * 0.56), ey - uy * head_len + py * (head_len * 0.56)),
                (ex - ux * head_len - px * (head_len * 0.56), ey - uy * head_len - py * (head_len * 0.56)),
            ],
            fill=(*color, 255),
        )


def _draw_top_hud(frame: Image.Image, topic: str, handle: str, prog: float, is_dark: bool) -> None:
    d = ImageDraw.Draw(frame)
    track = (30, 41, 59) if is_dark else (219, 234, 254)
    fill_bar = YELLOW if is_dark else ROYAL
    d.rectangle((0, 0, WIDTH, 14), fill=track)
    bw = int(WIDTH * _clamp01(prog))
    d.rectangle((0, 0, bw, 14), fill=fill_bar)
    if bw > 10:
        d.ellipse((bw - 11, -4, bw + 11, 18), fill=CYAN if is_dark else ROYAL)

    f_tag = _mono(24, bold=True)
    tb = d.textbbox((0, 0), topic, font=f_tag)
    pill_w = (tb[2] - tb[0]) + 46
    if is_dark:
        d.rounded_rectangle((64, 74, 64 + pill_w, 130), radius=28, fill=(13, 21, 35), outline=(*CYAN, 180), width=2)
        d.text((87, 90), topic, font=f_tag, fill=CYAN)
    else:
        d.rounded_rectangle((64, 74, 64 + pill_w, 130), radius=28, fill=(219, 234, 254), outline=ROYAL, width=2)
        d.text((87, 90), topic, font=f_tag, fill=ROYAL)

    hb = d.textbbox((0, 0), handle, font=f_tag)
    d.text((WIDTH - 64 - (hb[2] - hb[0]), 90), handle, font=f_tag, fill=(226, 232, 240) if is_dark else SLATE)


def _draw_bottom_eq_and_dots(
    frame: Image.Image,
    scene_idx: int,
    n_scenes: int,
    amp: float,
    global_t: float,
    is_dark: bool,
) -> None:
    """Live voice-reactive audio equalizer strip + slide progress dots inside IG safe zone."""
    d = ImageDraw.Draw(frame)
    # 16 symmetric live equalizer bars driven by Aftab's real RMS voice amplitude
    n_bars = 16
    bar_w = 10
    gap = 10
    tot_w = n_bars * bar_w + (n_bars - 1) * gap
    x0 = (WIDTH - tot_w) // 2
    cy = 1656
    for i in range(n_bars):
        center_weight = 1.0 - abs((i - (n_bars - 1) / 2.0) / ((n_bars - 1) / 2.0)) * 0.55
        shimmer = 0.55 + 0.45 * math.sin(global_t * 14.0 + i * 0.72)
        h = int(10 + (amp * 46 * center_weight * shimmer))
        col = CYAN if (is_dark and i % 3 != 0) else (YELLOW if is_dark else (ROYAL if i % 2 == 0 else BLUE))
        bx = x0 + i * (bar_w + gap)
        d.rounded_rectangle((bx, cy - h // 2, bx + bar_w, cy + h // 2), radius=5, fill=col)

    # Progress indicator dots
    dot_gap = 28
    dx0 = WIDTH // 2 - ((n_scenes - 1) * dot_gap) // 2
    dy = 1720
    for di in range(n_scenes):
        if di == scene_idx:
            d.rounded_rectangle((dx0 + di * dot_gap - 16, dy - 7, dx0 + di * dot_gap + 16, dy + 7), radius=7, fill=YELLOW if is_dark else ROYAL)
        else:
            d.ellipse((dx0 + di * dot_gap - 6, dy - 6, dx0 + di * dot_gap + 6, dy + 6), fill=(71, 85, 105) if is_dark else (203, 213, 225))

    d.rectangle((0, HEIGHT - 12, WIDTH, HEIGHT), fill=YELLOW if is_dark else ROYAL)


# ==============================================================================
# YOUTUBE SHORTS STUDIO AVATAR PRESENTER (Animated Cutout OR Lip-Sync Video!)
# ==============================================================================
AVATAR_DISC_SIZE = 196


class _AvatarVideoStreamer:
    """Memory-safe FFmpeg sequential reader for optional lip-synced avatar MP4 clips."""

    def __init__(self, video_path: pathlib.Path, size: int = AVATAR_DISC_SIZE) -> None:
        self.video_path = video_path
        self.size = size
        self.frame_bytes = size * size * 3
        self.proc: Optional[subprocess.Popen] = None
        self.last_idx = -1
        self.last_img: Optional[Image.Image] = None
        self._mask = Image.new("L", (size, size), 0)
        ImageDraw.Draw(self._mask).ellipse((0, 0, size - 1, size - 1), fill=255)
        self._open_pipe()

    def _open_pipe(self) -> None:
        self.close()
        vf = (
            f"fps={FPS},"
            f"scale={self.size}:{self.size}:force_original_aspect_ratio=increase,"
            f"crop={self.size}:{self.size}"
        )
        cmd = [
            "ffmpeg", "-v", "error", "-stream_loop", "-1", "-i", str(self.video_path),
            "-vf", vf, "-f", "rawvideo", "-pix_fmt", "rgb24", "-",
        ]
        self.proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)

    def get_frame(self, target_idx: int) -> Optional[Image.Image]:
        if self.proc is None or self.proc.stdout is None:
            return self.last_img
        if target_idx <= self.last_idx and self.last_img is not None:
            return self.last_img
        # Advance sequentially (handles transition lookahead gracefully with <1 MB RAM)
        steps = min(60, target_idx - self.last_idx)
        raw = None
        for _ in range(steps):
            chunk = self.proc.stdout.read(self.frame_bytes)
            if len(chunk) < self.frame_bytes:
                break
            raw = chunk
            self.last_idx += 1
        if raw is not None:
            rgb = Image.frombytes("RGB", (self.size, self.size), raw)
            rgba = rgb.convert("RGBA")
            rgba.putalpha(self._mask)
            self.last_img = rgba
        return self.last_img

    def close(self) -> None:
        if self.proc is not None:
            try:
                if self.proc.stdout:
                    self.proc.stdout.close()
                self.proc.terminate()
                self.proc.wait(timeout=2)
            except Exception:
                pass
            self.proc = None


def _build_circular_avatar(size: int = AVATAR_DISC_SIZE) -> Image.Image:
    """Create a crisp circular head-and-shoulders studio avatar cutout of Aftab Hussain."""
    disc = Image.new("RGBA", (size, size), (*BG_DARK, 255))
    # Subtle studio radial tint behind portrait
    d = ImageDraw.Draw(disc)
    d.ellipse((0, 0, size - 1, size - 1), fill=(15, 29, 52, 255))
    glow = _make_soft_orb(int(size * 1.15), (*BLUE, 95))
    disc.alpha_composite(glow, ((size - glow.width) // 2, int(size * 0.05)))

    src_path = CUTOUT_PATH if CUTOUT_PATH.exists() else PORTRAIT_PATH
    if src_path.exists():
        src = Image.open(src_path).convert("RGBA")
        # Crop upper head-and-shoulders tightly so Aftab reads clearly even at 196px
        cw = src.width
        ch = min(src.height, int(src.width * 0.96))
        crop = src.crop((0, 0, cw, ch)).resize((int(size * 1.04), int(size * 1.00)), Image.Resampling.LANCZOS)
        disc.alpha_composite(crop, ((size - crop.width) // 2, int(size * 0.06)))

    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, size - 1, size - 1), fill=255)
    disc.putalpha(mask)
    return disc


def _draw_avatar_presenter_bar(
    frame: Image.Image,
    avatar_img: Image.Image,
    scene_idx: int,
    n_scenes: int,
    amp: float,
    global_t: float,
    is_dark: bool,
    handle: str,
) -> None:
    """YouTube Shorts-safe bottom-left animated Studio Avatar Presenter bar (keeps right buttons clear!)."""
    # Center-left placement keeps x > 920 completely clear of YouTube Like/Comment/Share buttons
    # and keeps y > 1690 completely clear of YouTube bottom title/handle overlay!
    cx, cy = 158, 1528
    base_sz = AVATAR_DISC_SIZE
    # Alive breathing + subtle speaking bounce synced to voiceover RMS
    scale = 1.0 + 0.022 * amp + 0.008 * math.sin(global_t * 2.5)
    bob_y = int(-3.5 * amp + 1.5 * math.sin(global_t * 2.2))

    # Nameplate card extending cleanly from avatar right edge to x=900 (clear of YT right buttons!)
    plate_x1, plate_y1, plate_x2, plate_y2 = 228, 1466, 900, 1590
    _paste_rounded_box(
        frame,
        (plate_x1, plate_y1, plate_x2, plate_y2),
        radius=34,
        fill=(10, 16, 28, 242) if is_dark else (255, 255, 255, 246),
        outline=(*(CYAN if is_dark else ROYAL), int(155 + 85 * amp)),
        width=3,
        shadow_alpha=95 if is_dark else 26,
    )
    d = ImageDraw.Draw(frame)

    # Speaking dot + name + handle inside nameplate (clear of pulsing outer ring!)
    dot_col = (249, 223, 80) if amp > 0.25 else (16, 185, 129)
    d.ellipse((298, 1495, 314, 1511), fill=dot_col)
    d.text((326, 1485), "AFTAB HUSSAIN", font=_archivo(30), fill=WHITE if is_dark else NAVY)
    d.text((298, 1528), f"HOST · {handle.upper()}", font=_mono(20, bold=True), fill=CYAN if is_dark else ROYAL)

    # Integrated live voice-reactive equalizer on the right side of the nameplate
    n_bars = 10
    bar_w, gap = 9, 8
    eq_x0 = 700
    eq_cy = 1528
    for i in range(n_bars):
        cw = 1.0 - abs((i - (n_bars - 1) / 2.0) / ((n_bars - 1) / 2.0)) * 0.45
        shimmer = 0.50 + 0.50 * math.sin(global_t * 15.0 + i * 0.85)
        bh = int(12 + (amp * 54 * cw * shimmer))
        col = YELLOW if (is_dark and i % 3 == 0) else (CYAN if is_dark else (ROYAL if i % 2 == 0 else BLUE))
        bx = eq_x0 + i * (bar_w + gap)
        d.rounded_rectangle((bx, eq_cy - bh // 2, bx + bar_w, eq_cy + bh // 2), radius=5, fill=col)

    # Outer speaking pulse ring behind avatar
    pulse_pad = int(10 + amp * 16)
    ring_col = (*YELLOW, int(110 + 135 * amp)) if is_dark else (*ROYAL, int(95 + 135 * amp))
    ring_box = (cx - base_sz // 2 - pulse_pad, cy + bob_y - base_sz // 2 - pulse_pad,
                cx + base_sz // 2 + pulse_pad, cy + bob_y + base_sz // 2 + pulse_pad)
    patch_sz = ring_box[2] - ring_box[0] + 8
    r_patch = Image.new("RGBA", (patch_sz, patch_sz), (0, 0, 0, 0))
    rd = ImageDraw.Draw(r_patch)
    rd.ellipse((4, 4, patch_sz - 4, patch_sz - 4), outline=ring_col, width=max(3, int(3 + amp * 4)))
    frame.alpha_composite(r_patch, (ring_box[0] - 4, ring_box[1] - 4))

    # Crisp circular avatar disc
    draw_sz = max(64, int(round(base_sz * scale)))
    av = avatar_img.resize((draw_sz, draw_sz), Image.Resampling.BILINEAR) if draw_sz != avatar_img.width else avatar_img
    frame.alpha_composite(av, (cx - draw_sz // 2, cy + bob_y - draw_sz // 2))

    # Crisp inner rim border
    d = ImageDraw.Draw(frame)
    rim_r = draw_sz // 2
    d.ellipse(
        (cx - rim_r, cy + bob_y - rim_r, cx + rim_r, cy + bob_y + rim_r),
        outline=YELLOW if (is_dark and amp > 0.35) else (CYAN if is_dark else ROYAL),
        width=5,
    )

    # Progress indicator dots safely above YouTube bottom title overlay
    dot_gap = 28
    dx0 = WIDTH // 2 - ((n_scenes - 1) * dot_gap) // 2
    dy = 1664
    for di in range(n_scenes):
        if di == scene_idx:
            d.rounded_rectangle((dx0 + di * dot_gap - 16, dy - 6, dx0 + di * dot_gap + 16, dy + 6), radius=6, fill=YELLOW if is_dark else ROYAL)
        else:
            d.ellipse((dx0 + di * dot_gap - 5, dy - 5, dx0 + di * dot_gap + 5, dy + 5), fill=(71, 85, 105) if is_dark else (203, 213, 225))
    d.rectangle((0, HEIGHT - 12, WIDTH, HEIGHT), fill=YELLOW if is_dark else ROYAL)


def _make_soft_orb(diameter: int, rgba: Tuple[int, int, int, int]) -> Image.Image:
    """Precompute a soft blurred glow sprite once (50x faster than per-frame blur!)."""
    small = max(32, diameter // 6)
    s = Image.new("RGBA", (small, small), (0, 0, 0, 0))
    pad = small // 4
    ImageDraw.Draw(s).ellipse((pad, pad, small - pad, small - pad), fill=rgba)
    s = s.filter(ImageFilter.GaussianBlur(radius=small * 0.16))
    return s.resize((diameter, diameter), Image.Resampling.BILINEAR)


def _paste_rounded_box(
    frame: Image.Image,
    box: Tuple[int, int, int, int],
    radius: int,
    fill: Tuple[int, int, int, int],
    outline: Optional[Tuple[int, int, int, int]] = None,
    width: int = 0,
    shadow_alpha: int = 0,
    accent_bar: Optional[Tuple[int, int, int, int]] = None,
) -> None:
    """Composite a rounded card onto only its bounding box (10x faster than full-screen RGBA!)."""
    x1, y1, x2, y2 = int(box[0]), int(box[1]), int(box[2]), int(box[3])
    pad_b = 10 if shadow_alpha > 0 else 2
    lx1, ly1 = max(0, x1), max(0, y1)
    lx2, ly2 = min(WIDTH, x2), min(HEIGHT, y2 + pad_b)
    if lx2 <= lx1 or ly2 <= ly1:
        return
    w, h = lx2 - lx1, ly2 - ly1
    ox, oy = x1 - lx1, y1 - ly1
    cw, ch = x2 - x1, y2 - y1
    patch = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    pd = ImageDraw.Draw(patch)
    if shadow_alpha > 0:
        pd.rounded_rectangle((ox, oy + 8, ox + cw, oy + ch + 8), radius=radius, fill=(0, 0, 0, shadow_alpha))
    pd.rounded_rectangle((ox, oy, ox + cw, oy + ch), radius=radius, fill=fill, outline=outline, width=width)
    if accent_bar is not None:
        pd.rounded_rectangle((ox + 12, oy + 20, ox + 22, oy + ch - 20), radius=5, fill=accent_bar)
    frame.alpha_composite(patch, (lx1, ly1))


def _draw_kinetic_heading(
    frame: Image.Image,
    x: int,
    y: int,
    heading: str,
    highlight_word: str,
    max_w: int,
    local_t: float,
    is_dark: bool,
    centered: bool = False,
) -> int:
    """Draw bold headline with kinetic highlight word tint + animated underline sweep."""
    d = ImageDraw.Draw(frame)
    f_h = _fit(d, heading, "ArchivoBlack-Regular.ttf", 72, 44, max_w)
    lines = _wrap(d, heading, f_h, max_w)[:3]
    hw_norm = highlight_word.strip().lower().strip(".,!?")
    ease = _ease_out_cubic(local_t / 0.34)
    slide_y = int((1.0 - ease) * 32)
    cur_y = y + slide_y

    base_col = WHITE if is_dark else NAVY
    hl_col = YELLOW if is_dark else ROYAL
    for ln in lines:
        lw, _ = _text_size(d, ln, f_h)
        lx = (WIDTH - lw) // 2 if centered else x
        words = ln.split()
        cx = lx
        for wi, w in enumerate(words):
            clean = w.lower().strip(".,!?:-")
            is_hl = bool(hw_norm) and (clean == hw_norm or (hw_norm in clean and len(hw_norm) >= 3))
            if not is_hl and not hw_norm and wi == len(words) - 1 and ln == lines[-1]:
                is_hl = True
            token = w + (" " if wi < len(words) - 1 else "")
            if is_hl:
                tw_raw, th_raw = _text_size(d, w, f_h)
                # Animated highlighter pill sweep on dark/light slides
                pad_x = 10
                sw = int((tw_raw + pad_x * 2) * _ease_out_cubic((local_t - 0.12) / 0.28))
                if sw > 4:
                    hl_bg = (249, 223, 80, 235) if is_dark else (29, 78, 216, 225)
                    _paste_rounded_box(
                        frame,
                        (cx - pad_x, cur_y + 2, cx - pad_x + sw, cur_y + f_h.size + 10),
                        radius=10,
                        fill=hl_bg,
                    )
                    d = ImageDraw.Draw(frame)
                d.text((cx, cur_y), token, font=f_h, fill=NAVY if is_dark else WHITE)
            else:
                d.text((cx, cur_y), token, font=f_h, fill=base_col)
            cx += _text_size(d, token, f_h)[0]
        cur_y += f_h.size + 18

    # Animated accent underline sweep
    line_prog = _ease_out_cubic((local_t - 0.08) / 0.36)
    line_w = int(172 * line_prog)
    if line_w > 2:
        ux0 = (WIDTH - line_w) // 2 if centered else x
        d.rounded_rectangle((ux0, cur_y + 2, ux0 + line_w, cur_y + 10), radius=4, fill=hl_col)
    return cur_y + 34


# ==============================================================================
# AUTO VISUAL SELECTOR (Guarantees visual variety even without AI chart metadata)
# ==============================================================================
def _assign_scene_visuals(scenes: List[dict], topic: str) -> List[str]:
    valid = {"checklist", "bar_chart", "flow_diagram", "comparison", "line_trend"}
    t = topic.upper()
    default_seq = {
        "MODEL GUIDE": ["bar_chart", "comparison", "checklist", "line_trend"],
        "AI PRICING": ["bar_chart", "comparison", "line_trend", "checklist"],
        "AI AGENTS": ["flow_diagram", "comparison", "checklist", "line_trend"],
        "ECOMMERCE AI": ["flow_diagram", "bar_chart", "comparison", "checklist"],
        "VIDEO EDITING": ["comparison", "bar_chart", "flow_diagram", "checklist"],
        "WORKFLOW SKILLS": ["flow_diagram", "comparison", "line_trend", "checklist"],
        "LEARNING AUTOMATION": ["flow_diagram", "line_trend", "comparison", "checklist"],
        "ONLINE BUSINESS": ["line_trend", "flow_diagram", "comparison", "checklist"],
    }.get(t, ["flow_diagram", "bar_chart", "comparison", "line_trend"])

    out: List[str] = []
    body_idx = 0
    for sc in scenes:
        role = sc.get("role", "point")
        if role in ("intro", "outro"):
            out.append(role)
            continue
        vis = str(sc.get("visual", "")).lower().strip()
        if vis in valid:
            out.append(vis)
        else:
            out.append(default_seq[body_idx % len(default_seq)])
        body_idx += 1
    return out


# ==============================================================================
# 6 DYNAMIC MOTION-GRAPHICS SCENE RENDERERS
# ==============================================================================
def _render_intro(
    frame: Image.Image,
    scene: dict,
    local_t: float,
    portrait_img: Image.Image,
    intro_halos: Optional[Tuple[Image.Image, Image.Image]] = None,
    amp: float = 0.0,
    avatar_presenter: bool = False,
) -> None:
    # Instant-read hook frame: already crisp & legible at t=0.0s (stops early swipe-aways!)
    ease = _ease_out_cubic(min(1.0, (local_t + 0.24) / 0.36))
    rise_y = int((1.0 - ease) * 28)

    # Precomputed subtle cyan + warm gold rim glow behind cutout (reacts to voice in avatar mode!)
    if intro_halos is not None:
        h_cyan, h_gold = intro_halos
        sway = int(amp * 14) if avatar_presenter else 0
        frame.alpha_composite(h_cyan, (100 - sway, 128))
        frame.alpha_composite(h_gold, (380 + sway, 148))

    # Subtle scale settle + live speaking micro-zoom when presenter mode is active
    p_scale = 1.0 + (1.0 - ease) * 0.025 + (0.018 * amp if avatar_presenter else 0.0)
    if p_scale > 1.003:
        pw, ph = int(portrait_img.width * p_scale), int(portrait_img.height * p_scale)
        p_draw = portrait_img.resize((pw, ph), Image.Resampling.BILINEAR)
    else:
        p_draw = portrait_img
    px = (WIDTH - p_draw.width) // 2
    py = 148 + rise_y // 2
    frame.alpha_composite(p_draw, (px, py))

    # Compact dark chest pill
    fn = _archivo(26)
    fr = _mono(16, bold=True)
    nt = "AFTAB HUSSAIN"
    dm = ImageDraw.Draw(frame)
    nb = dm.textbbox((0, 0), nt, font=fn)
    rb = dm.textbbox((0, 0), ROLE_PILL_TEXT, font=fr)
    nw = max(nb[2] - nb[0], rb[2] - rb[0]) + 64
    nh = 78
    nx, ny = (WIDTH - nw) // 2, 148 + portrait_img.height - 110 + rise_y // 3
    _paste_rounded_box(
        frame, (nx, ny, nx + nw, ny + nh), radius=39,
        fill=(6, 9, 14, 245), outline=(*RIM_CYAN, 195), width=2, shadow_alpha=150,
    )
    d = ImageDraw.Draw(frame)
    d.text((WIDTH // 2 - (nb[2] - nb[0]) // 2, ny + 10), nt, font=fn, fill=WHITE)
    d.text((WIDTH // 2 - (rb[2] - rb[0]) // 2, ny + 44), ROLE_PILL_TEXT, font=fr, fill=RIM_GOLD)

    heading = str(scene.get("heading", "AI Guide")).strip()
    # Punch the hook headline slightly higher & tighter so it grabs attention instantly at t=0.0s
    hy = _draw_kinetic_heading(
        frame, 64, ny + 96, heading, str(scene.get("highlight_word", "")),
        WIDTH - 128, local_t + 0.30, is_dark=True, centered=True,
    )

    bullets = [str(b).strip() for b in scene.get("bullets", []) if str(b).strip()][:2]
    f_b = _inter(35, weight="Bold")
    for i, btxt in enumerate(bullets):
        be = _ease_out_back((local_t - (0.24 + i * 0.18)) / 0.36, overshoot=1.15)
        if be <= 0.02:
            continue
        bx_off = int((1.0 - min(1.0, be)) * 60)
        d = ImageDraw.Draw(frame)
        bw = min(WIDTH - 120, _text_size(d, btxt, f_b)[0] + 78)
        bx0 = (WIDTH - bw) // 2 + bx_off
        by0 = hy + 12 + i * 108
        _paste_rounded_box(
            frame, (bx0, by0, bx0 + bw, by0 + 88), radius=20,
            fill=(16, 26, 44, 244), outline=(*CYAN, 175), width=2,
        )
        d = ImageDraw.Draw(frame)
        tw, th = _text_size(d, btxt, f_b)
        d.text((bx0 + (bw - tw) // 2, by0 + (88 - th) // 2 - 2), btxt, font=f_b, fill=WHITE)


def _render_flow_diagram(frame: Image.Image, scene: dict, local_t: float, is_dark: bool, bottom_limit: int = 1520) -> None:
    label = str(scene.get("label", "WORKFLOW")).upper()[:22]
    heading = str(scene.get("heading", "Automated Flow")).strip()
    d = ImageDraw.Draw(frame)
    d.text((70, 178), f"// {label}", font=_mono(26, bold=True), fill=CYAN if is_dark else ROYAL)
    content_y = _draw_kinetic_heading(frame, 70, 224, heading, str(scene.get("highlight_word", "")), WIDTH - 140, local_t, is_dark)

    # Extract 3-4 clean flow steps from chart_data or bullets
    raw_cd = scene.get("chart_data")
    nodes: List[Tuple[str, str]] = []
    if isinstance(raw_cd, list) and raw_cd:
        for idx, item in enumerate(raw_cd[:4], start=1):
            if isinstance(item, dict):
                nodes.append((str(item.get("label", f"STEP {idx}")).upper()[:18], str(item.get("detail", item.get("value", "")))[:46]))
            else:
                nodes.append((f"STEP 0{idx}", str(item)[:46]))
    else:
        bullets = [str(b).strip() for b in scene.get("bullets", []) if str(b).strip()][:3]
        for idx, b in enumerate(bullets, start=1):
            if ":" in b:
                l, r = b.split(":", 1)
                nodes.append((l.strip().upper()[:18], r.strip()[:52]))
            else:
                nodes.append((f"STEP 0{idx}", b[:52]))
        if len(nodes) == 2:
            nodes.append(("RESULT", "Repeatable time saved every day"))
        elif len(nodes) < 2:
            nodes = [("TRIGGER", "Input event arrives"), ("AI STEP", heading[:36]), ("CHECK", "Validate output"), ("ACTION", "Execute & log")]

    n = len(nodes)
    start_y = max(content_y + 28, 520)
    avail_h = bottom_limit - start_y
    gap = 64 if (n <= 3 and bottom_limit < 1460) else (78 if n <= 3 else 58)
    node_h = min(186, (avail_h - gap * (n - 1)) // n)
    accent_seq = [CYAN if is_dark else ROYAL, YELLOW if is_dark else BLUE, EMERALD, GOLD]

    cy = start_y
    centers: List[Tuple[int, int, int]] = []
    for i, (title, detail) in enumerate(nodes):
        enter_t = (local_t - (0.14 + i * 0.24)) / 0.36
        e = _ease_out_back(enter_t, overshoot=1.18)
        if e > 0.01:
            col = accent_seq[i % len(accent_seq)]
            active_pulse = (local_t > (0.45 + i * 0.85)) and (local_t < (1.45 + i * 0.85))
            x1 = 76 + int((1.0 - min(1.0, e)) * (-70 if i % 2 == 0 else 70))
            x2 = x1 + (WIDTH - 168)
            _paste_rounded_box(
                frame, (x1, cy, x2, cy + node_h), radius=24,
                fill=(*(SURFACE_CARD_DARK if is_dark else SURFACE_CARD_LIGHT), 248),
                outline=(*col, 255 if (i == 0 or active_pulse) else (150 if is_dark else 200)),
                width=4 if active_pulse else 3,
                shadow_alpha=85 if is_dark else 28,
                accent_bar=(*col, 255),
            )

            d = ImageDraw.Draw(frame)
            chip_sz = 68
            chx = x1 + 40
            chy = cy + (node_h - chip_sz) // 2
            d.rounded_rectangle((chx, chy, chx + chip_sz, chy + chip_sz), radius=16, fill=col)
            f_num = _mono(30, bold=True)
            nw, nh = _text_size(d, f"0{i+1}", f_num)
            d.text((chx + (chip_sz - nw) // 2, chy + (chip_sz - nh) // 2 - 2), f"0{i+1}", font=f_num, fill=NAVY if col in (YELLOW, GOLD, CYAN) else WHITE)

            tx = chx + chip_sz + 26
            d.text((tx, cy + (node_h - 96) // 2), title, font=_archivo(36), fill=col if is_dark else NAVY)
            f_det = _inter(32, weight="SemiBold")
            dlines = _wrap(d, detail, f_det, x2 - tx - 28)[:2]
            dy = cy + (node_h - 96) // 2 + 48
            for ln in dlines:
                d.text((tx, dy), ln, font=f_det, fill=WHITE if is_dark else SLATE)
                dy += 38
        centers.append((WIDTH // 2 - 8, cy + node_h + 6, cy + node_h + gap - 6))
        cy += node_h + gap

    # Self-drawing animated arrows connecting each node!
    d = ImageDraw.Draw(frame)
    for i in range(n - 1):
        cx_a, y0, y1 = centers[i]
        ap = (local_t - (0.34 + i * 0.26)) / 0.26
        _draw_arrow_segment(d, (cx_a, y0), (cx_a, y1), ap, CYAN if is_dark else ROYAL, width=8, head_len=24)


def _render_bar_chart(frame: Image.Image, scene: dict, local_t: float, is_dark: bool) -> None:
    label = str(scene.get("label", "COMPARISON")).upper()[:22]
    heading = str(scene.get("heading", "Performance Breakdown")).strip()
    d = ImageDraw.Draw(frame)
    d.text((70, 178), f"// {label}", font=_mono(26, bold=True), fill=CYAN if is_dark else ROYAL)
    content_y = _draw_kinetic_heading(frame, 70, 224, heading, str(scene.get("highlight_word", "")), WIDTH - 140, local_t, is_dark)

    # Extract bars from chart_data or build clean illustrative bars from bullets
    raw_cd = scene.get("chart_data")
    bars: List[Tuple[str, int, str]] = []
    if isinstance(raw_cd, list) and raw_cd:
        for item in raw_cd[:4]:
            if isinstance(item, dict):
                lbl = str(item.get("label", "ITEM"))[:16]
                val = int(max(12, min(100, float(item.get("value", 75)))))
                note = str(item.get("note", ""))[:44]
                bars.append((lbl, val, note))
    if not bars:
        bullets = [str(b).strip() for b in scene.get("bullets", []) if str(b).strip()][:3]
        preset_vals = [92, 74, 58, 44]
        for i, b in enumerate(bullets):
            if ":" in b:
                l, r = b.split(":", 1)
                bars.append((l.strip()[:16], preset_vals[i % 4], r.strip()[:48]))
            else:
                bars.append((" ".join(b.split()[:2])[:16], preset_vals[i % 4], b[:48]))
        if not bars:
            bars = [("Smart AI", 92, "Focused workflow"), ("Basic Tool", 62, "Manual steps"), ("No System", 28, "Ad-hoc effort")]

    # Chart card container
    cx1, cx2 = 66, WIDTH - 86
    cy1 = max(content_y + 24, 520)
    cy2 = 1360
    _paste_rounded_box(
        frame, (cx1, cy1, cx2, cy2), radius=28,
        fill=(*(SURFACE_CARD_DARK if is_dark else SURFACE_CARD_LIGHT), 248),
        outline=(*(CYAN if is_dark else ROYAL), 140), width=3,
    )
    d = ImageDraw.Draw(frame)

    # True alpha-composited subtle vertical chart gridlines
    bx0 = cx1 + 42
    bx_max = cx2 - 140
    bw_max = bx_max - bx0
    cg_layer = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    cgd = ImageDraw.Draw(cg_layer)
    for pct in (0.25, 0.5, 0.75, 1.0):
        gx = bx0 + int(bw_max * pct)
        cgd.line([(gx, cy1 + 46), (gx, cy2 - 80)], fill=(255, 255, 255, 32) if is_dark else (100, 116, 139, 48), width=2)
    frame.alpha_composite(cg_layer)
    d = ImageDraw.Draw(frame)
    for pct in (0.25, 0.5, 0.75, 1.0):
        gx = bx0 + int(bw_max * pct)
        d.text((gx - 22, cy2 - 64), f"{int(pct * 100)}", font=_mono(20, bold=True), fill=MUTED if is_dark else SLATE)

    bar_colors = [YELLOW if is_dark else ROYAL, CYAN if is_dark else EMERALD, BLUE, GOLD]
    best_idx = max(range(len(bars)), key=lambda i: bars[i][1])
    n = len(bars)
    row_h = (cy2 - cy1 - 140) // max(1, n)
    ry = cy1 + 52

    for i, (lbl, val, note) in enumerate(bars):
        p = _ease_out_cubic((local_t - (0.20 + i * 0.22)) / 0.65)
        is_best = i == best_idx
        col = bar_colors[i % len(bar_colors)]
        f_bar_lbl = _archivo(32)
        lbl_up = lbl.upper()
        d.text((bx0, ry), lbl_up, font=f_bar_lbl, fill=(YELLOW if is_best and is_dark else (WHITE if is_dark else NAVY)))
        if note:
            lbl_w = _text_size(d, lbl_up, f_bar_lbl)[0]
            note_x = max(bx0 + 280, bx0 + lbl_w + 26)
            if note_x < cx2 - 120:
                d.text((note_x, ry + 6), note[:24], font=_inter(26, "SemiBold"), fill=(203, 213, 225) if is_dark else SLATE)

        bar_y = ry + 52
        bar_h = 58
        # Background bar track
        d.rounded_rectangle((bx0, bar_y, bx_max, bar_y + bar_h), radius=14, fill=(30, 41, 59) if is_dark else (226, 232, 240))
        fill_w = max(14, int(bw_max * (val / 100.0) * p))
        if p > 0.01:
            d.rounded_rectangle((bx0, bar_y, bx0 + fill_w, bar_y + bar_h), radius=14, fill=col)
            # Bold count-up number
            shown = int(round(val * p))
            f_val = _archivo(38)
            vt = f"{shown}"
            d.text((bx0 + fill_w + 18, bar_y + 6), vt, font=f_val, fill=col if is_dark else NAVY)
        ry += row_h

    # Callout arrow pointing cleanly to #1 top bar (never crossing the count-up number!)
    arrow_p = (local_t - 0.92) / 0.35
    if arrow_p > 0.02:
        best_y = cy1 + 52 + best_idx * row_h + 80
        badge_x, badge_y = cx2 - 230, cy2 - 144
        target_x = bx0 + int(bw_max * (bars[best_idx][1] / 100.0)) + 100
        target_x = min(target_x, cx2 - 28)
        _draw_curved_arrow(
            d,
            (badge_x + 76, badge_y - 8),
            (cx2 - 24, (badge_y + best_y) // 2),
            (target_x, best_y),
            arrow_p,
            YELLOW if is_dark else ROYAL,
            width=5,
            head_len=16,
        )
        d.rounded_rectangle((badge_x - 30, badge_y, cx2 - 36, badge_y + 50), radius=25, fill=YELLOW if is_dark else ROYAL)
        bt = "TOP PICK"
        fb = _mono(21, bold=True)
        bw, bh = _text_size(d, bt, fb)
        d.text((badge_x - 30 + ((cx2 - 36) - (badge_x - 30) - bw) // 2, badge_y + 13), bt, font=fb, fill=NAVY if is_dark else WHITE)

    # Honest caption footnote (zero fake stats!)
    foot = str(scene.get("chart_note", "ILLUSTRATIVE COMPARISON INDEX")).upper()[:40]
    d.text((cx1 + 24, cy2 + 22), foot, font=_mono(21, bold=False), fill=MUTED if is_dark else SLATE)


def _render_line_trend(frame: Image.Image, scene: dict, local_t: float, is_dark: bool, avatar_presenter: bool = False) -> None:
    label = str(scene.get("label", "GROWTH CURVE")).upper()[:22]
    heading = str(scene.get("heading", "Compounding Impact")).strip()
    d = ImageDraw.Draw(frame)
    d.text((70, 178), f"// {label}", font=_mono(26, bold=True), fill=CYAN if is_dark else ROYAL)
    content_y = _draw_kinetic_heading(frame, 70, 224, heading, str(scene.get("highlight_word", "")), WIDTH - 140, local_t, is_dark)

    raw_cd = scene.get("chart_data")
    if isinstance(raw_cd, dict) and raw_cd.get("values"):
        vals = [float(max(5, min(100, v))) for v in raw_cd["values"][:6]]
        x_labels = [str(x)[:8] for x in raw_cd.get("x_labels", [f"P{i+1}" for i in range(len(vals))])][:len(vals)]
        note = str(raw_cd.get("note", "CONCEPTUAL TREND"))
    else:
        vals = [18.0, 34.0, 56.0, 79.0, 93.0]
        x_labels = ["DAY 1", "WK 1", "WK 2", "MO 1", "MO 2"]
        note = "CONCEPTUAL TREND"

    cx1, cx2 = 66, WIDTH - 86
    cy1 = max(content_y + 24, 520)
    cy2 = 1135 if avatar_presenter else 1230
    _paste_rounded_box(
        frame, (cx1, cy1, cx2, cy2), radius=28,
        fill=(*(SURFACE_CARD_DARK if is_dark else SURFACE_CARD_LIGHT), 248),
        outline=(*(CYAN if is_dark else ROYAL), 140), width=3,
    )
    d = ImageDraw.Draw(frame)

    gx1, gx2 = cx1 + 66, cx2 - 64
    gy1, gy2 = cy1 + 78, cy2 - 96
    lg_layer = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    lgd = ImageDraw.Draw(lg_layer)
    for pct in (0.0, 0.33, 0.66, 1.0):
        yy = int(gy2 - pct * (gy2 - gy1))
        lgd.line([(gx1, yy), (gx2, yy)], fill=(255, 255, 255, 32) if is_dark else (100, 116, 139, 48), width=2)
    frame.alpha_composite(lg_layer)
    d = ImageDraw.Draw(frame)

    pts: List[Tuple[float, float]] = []
    for i, v in enumerate(vals):
        fx = gx1 + (gx2 - gx1) * (i / max(1, len(vals) - 1))
        fy = gy2 - (gy2 - gy1) * (v / 100.0)
        pts.append((fx, fy))

    # Draw animated curve + shaded area
    draw_p = _ease_out_cubic((local_t - 0.16) / 0.95)
    if draw_p > 0.02:
        total_segs = len(pts) - 1
        exact_idx = draw_p * total_segs
        full_n = int(exact_idx)
        frac = exact_idx - full_n
        shown_pts = pts[: full_n + 1]
        if full_n < total_segs and frac > 0.0:
            x0, y0 = pts[full_n]
            x1, y1 = pts[full_n + 1]
            shown_pts.append((x0 + (x1 - x0) * frac, y0 + (y1 - y0) * frac))

        if len(shown_pts) >= 2:
            # Translucent area fill strictly bounded to chart rect
            aw, ah = int(gx2 - gx1 + 10), int(gy2 - gy1 + 20)
            area = Image.new("RGBA", (aw, ah), (0, 0, 0, 0))
            rel_pts = [(px - gx1, py - gy1) for px, py in shown_pts]
            poly = [(rel_pts[0][0], gy2 - gy1)] + rel_pts + [(rel_pts[-1][0], gy2 - gy1)]
            ImageDraw.Draw(area).polygon(poly, fill=(*(CYAN if is_dark else ROYAL), 48))
            frame.alpha_composite(area, (int(gx1), int(gy1)))
            d = ImageDraw.Draw(frame)
            d.line(shown_pts, fill=CYAN if is_dark else ROYAL, width=9, joint="curve")

        # Animated glowing tracking dot at the tip
        tx, ty = shown_pts[-1]
        d.ellipse((tx - 18, ty - 18, tx + 18, ty + 18), fill=(*(YELLOW if is_dark else ROYAL), 110))
        d.ellipse((tx - 10, ty - 10, tx + 10, ty + 10), fill=YELLOW if is_dark else ROYAL)

    for i, lbl in enumerate(x_labels):
        lx = int(pts[i][0])
        d.text((lx - 34, gy2 + 24), lbl, font=_mono(22, bold=True), fill=MUTED if is_dark else SLATE)

    # Callout arrow & pill badge when curve reaches near end (clean backing over gridline!)
    if local_t > 0.85:
        ex, ey = pts[-1]
        _draw_curved_arrow(
            d,
            (ex - 165, ey - 58),
            (ex - 85, ey - 58),
            (ex - 20, ey - 14),
            (local_t - 0.85) / 0.30,
            YELLOW if is_dark else EMERALD,
            width=5,
            head_len=16,
        )
        hl_lbl = "HIGHER LEVERAGE"
        f_hl = _mono(21, bold=True)
        hw, hh = _text_size(d, hl_lbl, f_hl)
        px0 = int(ex - 175 - hw - 36)
        py0 = int(ey - 84)
        d.rounded_rectangle((px0, py0, px0 + hw + 36, py0 + 48), radius=24, fill=YELLOW if is_dark else EMERALD)
        d.text((px0 + 18, py0 + 12), hl_lbl, font=f_hl, fill=NAVY if is_dark else WHITE)

    d.text((cx1 + 24, cy2 + 20), note.upper()[:34], font=_mono(21, bold=False), fill=MUTED if is_dark else SLATE)

    # Concise supporting bullets below graph
    bullets = [str(b).strip() for b in scene.get("bullets", []) if str(b).strip()][:2]
    by = cy2 + (58 if avatar_presenter else 76)
    b_h = 84 if avatar_presenter else 108
    b_step = 98 if avatar_presenter else 126
    for i, btxt in enumerate(bullets):
        e = _ease_out_cubic((local_t - (0.35 + i * 0.2)) / 0.32)
        if e <= 0.02:
            continue
        _paste_rounded_box(
            frame, (66, by, WIDTH - 86, by + b_h), radius=18,
            fill=(*(SURFACE_CARD_DARK if is_dark else SURFACE_CARD_LIGHT), 244),
            outline=(*(CYAN if is_dark else ROYAL), 140), width=2,
        )
        d = ImageDraw.Draw(frame)
        f_bt = _inter(28 if avatar_presenter else 31, "Bold")
        wlines = _wrap(d, btxt, f_bt, WIDTH - 230)[:2]
        line_h = 32 if avatar_presenter else 37
        ty0 = by + (b_h - len(wlines) * line_h) // 2 - 2
        for li, ln in enumerate(wlines):
            d.text((98, ty0 + li * line_h), ln, font=f_bt, fill=WHITE if is_dark else NAVY)
        by += b_step


def _render_comparison(frame: Image.Image, scene: dict, local_t: float, is_dark: bool) -> None:
    label = str(scene.get("label", "BEFORE VS AFTER")).upper()[:22]
    heading = str(scene.get("heading", "Stop Doing This Manually")).strip()
    d = ImageDraw.Draw(frame)
    d.text((70, 178), f"// {label}", font=_mono(26, bold=True), fill=CYAN if is_dark else ROYAL)
    content_y = _draw_kinetic_heading(frame, 70, 224, heading, str(scene.get("highlight_word", "")), WIDTH - 140, local_t, is_dark)

    raw_cd = scene.get("chart_data")
    bullets = [str(b).strip() for b in scene.get("bullets", []) if str(b).strip()]
    if isinstance(raw_cd, dict) and raw_cd.get("left_points"):
        l_title = str(raw_cd.get("left_title", "OLD / MANUAL")).upper()[:22]
        r_title = str(raw_cd.get("right_title", "SMART / AI")).upper()[:22]
        l_pts = [str(x)[:56] for x in raw_cd["left_points"][:2]]
        r_pts = [str(x)[:56] for x in raw_cd.get("right_points", [])[:2]]
    else:
        l_title, r_title = "OLD / MANUAL", "SMART / AI"
        l_pts = [bullets[0]] if len(bullets) >= 1 else ["Slow repetitive tasks & inconsistent replies"]
        r_pts = [bullets[1]] if len(bullets) >= 2 else ["Consistent workflow with clear human review"]
        if len(bullets) >= 3:
            r_pts.append(bullets[2])

    cx1, cx2 = 66, WIDTH - 86
    top_y = max(content_y + 44, 580)
    card_h = 264

    # Card 1: OLD / MANUAL (muted crimson accent)
    e1 = _ease_out_back((local_t - 0.14) / 0.36, overshoot=1.08)
    if e1 > 0.02:
        ox = int((1.0 - min(1.0, e1)) * -80)
        _paste_rounded_box(
            frame, (cx1 + ox, top_y, cx2 + ox, top_y + card_h), radius=26,
            fill=(42, 16, 24, 244) if is_dark else (254, 242, 242, 255),
            outline=(*CRIMSON, 210), width=4,
        )
        d = ImageDraw.Draw(frame)
        # Red X badge
        d.ellipse((cx1 + ox + 36, top_y + 34, cx1 + ox + 92, top_y + 90), fill=CRIMSON)
        d.line([(cx1 + ox + 52, top_y + 50), (cx1 + ox + 76, top_y + 74)], fill=WHITE, width=6)
        d.line([(cx1 + ox + 76, top_y + 50), (cx1 + ox + 52, top_y + 74)], fill=WHITE, width=6)
        d.text((cx1 + ox + 114, top_y + 42), l_title, font=_archivo(36), fill=CRIMSON if not is_dark else (254, 202, 202))
        py = top_y + 118
        for pt in l_pts:
            for ln in _wrap(d, pt, _inter(35, "Bold"), (cx2 - cx1) - 86)[:2]:
                d.text((cx1 + ox + 42, py), ln, font=_inter(35, "Bold"), fill=WHITE if is_dark else NAVY)
                py += 46
            py += 16

    # Animated downward transition arrow + VS pill
    bot_y = top_y + card_h + 150
    _draw_arrow_segment(
        ImageDraw.Draw(frame),
        (WIDTH // 2 - 10, top_y + card_h + 14),
        (WIDTH // 2 - 10, bot_y - 14),
        (local_t - 0.36) / 0.28,
        YELLOW if is_dark else ROYAL,
        width=10,
        head_len=28,
    )
    if local_t > 0.40:
        d = ImageDraw.Draw(frame)
        d.rounded_rectangle((WIDTH // 2 - 64, top_y + card_h + 44, WIDTH // 2 + 44, top_y + card_h + 100), radius=28, fill=YELLOW if is_dark else ROYAL)
        vt = "VS"
        vw, vh = _text_size(d, vt, _archivo(30))
        d.text((WIDTH // 2 - 10 - vw // 2, top_y + card_h + 55), vt, font=_archivo(30), fill=NAVY if is_dark else WHITE)

    # Card 2: SMART / AI (emerald/cyan glow)
    e2 = _ease_out_back((local_t - 0.48) / 0.38, overshoot=1.15)
    if e2 > 0.02:
        ox = int((1.0 - min(1.0, e2)) * 80)
        _paste_rounded_box(
            frame, (cx1 + ox, bot_y, cx2 + ox, bot_y + card_h), radius=26,
            fill=(10, 38, 36, 246) if is_dark else (236, 253, 245, 255),
            outline=(*EMERALD, 235), width=4,
        )
        d = ImageDraw.Draw(frame)
        d.ellipse((cx1 + ox + 36, bot_y + 34, cx1 + ox + 92, bot_y + 90), fill=EMERALD)
        d.line([(cx1 + ox + 50, bot_y + 62), (cx1 + ox + 60, bot_y + 74), (cx1 + ox + 78, bot_y + 50)], fill=WHITE, width=6)
        d.text((cx1 + ox + 114, bot_y + 42), r_title, font=_archivo(36), fill=EMERALD if not is_dark else (167, 243, 208))
        py = bot_y + 118
        for pt in r_pts:
            for ln in _wrap(d, pt, _inter(35, "Bold"), (cx2 - cx1) - 86)[:2]:
                d.text((cx1 + ox + 42, py), ln, font=_inter(35, "Bold"), fill=WHITE if is_dark else NAVY)
                py += 46
            py += 16


def _render_checklist(frame: Image.Image, scene: dict, local_t: float, is_dark: bool) -> None:
    label = str(scene.get("label", "KEY POINTS")).upper()[:22]
    heading = str(scene.get("heading", "Action Steps")).strip()
    d = ImageDraw.Draw(frame)
    d.text((70, 178), f"// {label}", font=_mono(26, bold=True), fill=CYAN if is_dark else ROYAL)
    content_y = _draw_kinetic_heading(frame, 70, 224, heading, str(scene.get("highlight_word", "")), WIDTH - 140, local_t, is_dark)

    bullets = [str(b).strip() for b in scene.get("bullets", []) if str(b).strip()][:3]
    if not bullets:
        bullets = [heading]

    cy = max(content_y + 34, 540)
    card_h = 198
    gap = 38
    rail_x = 112
    if len(bullets) > 1:
        _draw_arrow_segment(
            ImageDraw.Draw(frame),
            (rail_x, cy + 40),
            (rail_x, cy + (len(bullets) - 1) * (card_h + gap) + 70),
            (local_t - 0.16) / 0.65,
            CYAN if is_dark else ROYAL,
            width=6,
            head_len=18,
        )

    for i, btxt in enumerate(bullets):
        e = _ease_out_back((local_t - (0.14 + i * 0.22)) / 0.36, overshoot=1.12)
        if e <= 0.02:
            cy += card_h + gap
            continue
        ox = int((1.0 - min(1.0, e)) * 75)
        x1, x2 = 160 + ox, WIDTH - 86 + ox
        _paste_rounded_box(
            frame, (x1, cy, x2, cy + card_h), radius=24,
            fill=(*(SURFACE_CARD_DARK if is_dark else SURFACE_CARD_LIGHT), 248),
            outline=(*(YELLOW if (i == 0 and is_dark) else (CYAN if is_dark else ROYAL)), 210 if i == 0 else 135),
            width=3,
            shadow_alpha=90 if is_dark else 26,
        )

        d = ImageDraw.Draw(frame)
        # Animated circular checkmark chip on the rail
        chip_col = YELLOW if (i == 0 and is_dark) else (EMERALD if i == len(bullets) - 1 else (CYAN if is_dark else ROYAL))
        d.ellipse((rail_x - 28, cy + card_h // 2 - 28, rail_x + 28, cy + card_h // 2 + 28), fill=chip_col)
        # Draw-on checkmark
        d.line([(rail_x - 12, cy + card_h // 2), (rail_x - 3, cy + card_h // 2 + 10), (rail_x + 14, cy + card_h // 2 - 10)], fill=NAVY if chip_col in (YELLOW, CYAN) else WHITE, width=6)

        f_b = _inter(38, weight="Bold")
        blines = _wrap(d, btxt, f_b, (x2 - x1) - 66)[:3]
        blh = 48
        by = cy + (card_h - len(blines) * blh) // 2 - 2
        for ln in blines:
            d.text((x1 + 34, by), ln, font=f_b, fill=WHITE if is_dark else NAVY)
            by += blh
        cy += card_h + gap


def _render_outro(
    frame: Image.Image,
    scene: dict,
    local_t: float,
    logo_img: Image.Image,
    handle: str,
    outro_halo: Optional[Image.Image] = None,
    cta_verb: str = "FOLLOW",
    avatar_img: Optional[Image.Image] = None,
) -> None:
    ease = _ease_out_back(local_t / 0.44, overshoot=1.20)
    sc = max(0.25, min(1.06, ease))
    lsz = int(logo_img.width * sc)
    lg = logo_img.resize((lsz, lsz), Image.Resampling.BILINEAR)
    # Precomputed glowing ring behind logo
    if outro_halo is not None:
        frame.alpha_composite(outro_halo, (WIDTH // 2 - outro_halo.width // 2, 470 - outro_halo.height // 2))
    if avatar_img is not None:
        # Pair circular presenter avatar cleanly with channel logo badge
        frame.alpha_composite(lg, (WIDTH // 2 - lsz - 18, 470 - lsz // 2))
        av_sz = max(60, int(lsz * 0.94))
        av = avatar_img.resize((av_sz, av_sz), Image.Resampling.BILINEAR)
        ax, ay = WIDTH // 2 + 18, 470 - av_sz // 2
        frame.alpha_composite(av, (ax, ay))
        ImageDraw.Draw(frame).ellipse((ax, ay, ax + av_sz, ay + av_sz), outline=YELLOW, width=5)
    else:
        frame.alpha_composite(lg, ((WIDTH - lsz) // 2, 470 - lsz // 2))

    heading = str(scene.get("heading", f"{cta_verb.title()} for Daily AI Guides")).strip()
    if cta_verb.upper() == "SUBSCRIBE" and heading.lower().startswith("follow "):
        heading = "Subscribe " + heading[7:]
    hy = _draw_kinetic_heading(
        frame, 70, 640, heading, "AI", WIDTH - 140, local_t, is_dark=True, centered=True,
    )
    d = ImageDraw.Draw(frame)
    sub = ROLE_PILL_TEXT
    sw, _ = _text_size(d, sub, _mono(25, bold=True))
    d.text((WIDTH // 2 - sw // 2, hy + 18), sub, font=_mono(25, bold=True), fill=RIM_GOLD)

    # Pulsing follow/subscribe CTA pill
    pulse = 1.0 + 0.028 * math.sin(local_t * 6.0)
    bw, bh = int(760 * pulse), int(120 * pulse)
    bx0, by0 = (WIDTH - bw) // 2, 1020 - (bh - 120) // 2
    d.rounded_rectangle((bx0, by0, bx0 + bw, by0 + bh), radius=bh // 2, fill=ROYAL, outline=YELLOW, width=5)
    bt = f"{cta_verb.upper()} {handle.upper()}"
    fb = _fit(d, bt, "ArchivoBlack-Regular.ttf", 44, 28, bw - 60)
    tw, th = _text_size(d, bt, fb)
    d.text((WIDTH // 2 - tw // 2, by0 + (bh - th) // 2 - 3), bt, font=fb, fill=WHITE)

    # Animated bouncing arrow pointing to comment CTA
    bob = int(10 * math.sin(local_t * 6.2))
    _draw_arrow_segment(d, (WIDTH // 2, 1190), (WIDTH // 2, 1285 + bob), (local_t - 0.35) / 0.32, YELLOW, width=8, head_len=24)
    cm = "COMMENT THE NEXT AI TOPIC"
    fc = _mono(29, bold=True)
    cw, _ = _text_size(d, cm, fc)
    d.text((WIDTH // 2 - cw // 2, 1326), cm, font=fc, fill=YELLOW)


def _render_scene_frame(
    scene_idx: int,
    local_t: float,
    global_t: float,
    total_dur: float,
    amp: float,
    scene: dict,
    visual: str,
    script: dict,
    bg_dark: Image.Image,
    bg_light: Image.Image,
    portrait_img: Image.Image,
    logo_img: Image.Image,
    handle: str,
    sprites: Optional[Dict[str, object]] = None,
    avatar_presenter: bool = False,
    avatar_img: Optional[Image.Image] = None,
    cta_verb: str = "FOLLOW",
) -> Image.Image:
    is_dark = visual in ("intro", "outro") or (scene_idx % 2 == 0)
    frame = (bg_dark if is_dark else bg_light).copy()

    # Precomputed ambient floating glow drift (50x faster than per-frame blur!)
    if sprites is not None:
        orb = sprites["orb_dark"] if is_dark else sprites["orb_light"]
        gx = int(WIDTH * 0.5 + 160 * math.sin(global_t * 0.55)) - orb.width // 2
        gy = int(HEIGHT * 0.45 + 140 * math.cos(global_t * 0.42)) - orb.height // 2
        frame.alpha_composite(orb, (gx, gy))

    topic = str(script.get("topic", "AI GUIDE")).upper()[:20]
    _draw_top_hud(frame, topic, handle, global_t / max(0.1, total_dur), is_dark)

    if visual == "intro":
        _render_intro(
            frame, scene, local_t, portrait_img,
            intro_halos=sprites["intro_halos"] if sprites else None,
            amp=amp, avatar_presenter=avatar_presenter,
        )
    elif visual == "outro":
        _render_outro(
            frame, scene, local_t, logo_img, handle,
            outro_halo=sprites["outro_halo"] if sprites else None,
            cta_verb=cta_verb,
            avatar_img=avatar_img if avatar_presenter else None,
        )
    elif visual == "flow_diagram":
        _render_flow_diagram(frame, scene, local_t, is_dark, bottom_limit=1400 if avatar_presenter else 1520)
    elif visual == "bar_chart":
        _render_bar_chart(frame, scene, local_t, is_dark)
    elif visual == "line_trend":
        _render_line_trend(frame, scene, local_t, is_dark, avatar_presenter=avatar_presenter)
    elif visual == "comparison":
        _render_comparison(frame, scene, local_t, is_dark)
    else:
        _render_checklist(frame, scene, local_t, is_dark)

    if avatar_presenter and avatar_img is not None and visual not in ("intro", "outro"):
        _draw_avatar_presenter_bar(frame, avatar_img, scene_idx, len(script.get("scenes", [])), amp, global_t, is_dark, handle)
    else:
        _draw_bottom_eq_and_dots(frame, scene_idx, len(script.get("scenes", [])), amp, global_t, is_dark)
    return frame


# ==============================================================================
# 4 SMOOTH ROTATING SCENE TRANSITIONS
# ==============================================================================
def _apply_transition(prev_img: Image.Image, next_img: Image.Image, t: float, mode: int) -> Image.Image:
    p = _ease_in_out_cubic(_clamp01(t))
    kind = mode % 4

    if kind == 0:
        # Directional Push Slide Left with subtle dim on outgoing
        dx = int(WIDTH * p)
        out = Image.new("RGBA", (WIDTH, HEIGHT), (*BG_DARK, 255))
        out.paste(prev_img, (-dx, 0))
        out.paste(next_img, (WIDTH - dx, 0))
        # Crisp glowing leading seam bar
        if 0.04 < p < 0.96:
            ImageDraw.Draw(out).rectangle((WIDTH - dx - 5, 0, WIDTH - dx + 5, HEIGHT), fill=(*CYAN, 235))
        return out

    if kind == 1:
        # Diagonal Cyan/Gold Accent Wipe
        out = prev_img.copy()
        slant = 280
        edge_x = int(-slant + (WIDTH + slant * 2) * p)
        mask = Image.new("L", (WIDTH, HEIGHT), 0)
        ImageDraw.Draw(mask).polygon(
            [(0, 0), (edge_x + slant, 0), (edge_x, HEIGHT), (0, HEIGHT)],
            fill=255,
        )
        out.paste(next_img, (0, 0), mask)
        if 0.03 < p < 0.97:
            ImageDraw.Draw(out).line([(edge_x + slant, 0), (edge_x, HEIGHT)], fill=(*YELLOW, 240), width=18)
        return out

    if kind == 2:
        # Zoom-Fade Dissolve
        s_out = 1.0 + 0.055 * p
        s_in = 0.955 + 0.045 * p
        w1, h1 = int(WIDTH * s_out), int(HEIGHT * s_out)
        z_out = prev_img.resize((w1, h1), Image.Resampling.BILINEAR).crop(
            ((w1 - WIDTH) // 2, (h1 - HEIGHT) // 2, (w1 + WIDTH) // 2, (h1 + HEIGHT) // 2)
        )
        w2, h2 = int(WIDTH * s_in), int(HEIGHT * s_in)
        z_in = Image.new("RGBA", (WIDTH, HEIGHT), (*BG_DARK, 255))
        z_in.paste(next_img.resize((w2, h2), Image.Resampling.BILINEAR), ((WIDTH - w2) // 2, (HEIGHT - h2) // 2))
        return Image.blend(z_out, z_in, p)

    # Smooth Cross-Dissolve
    return Image.blend(prev_img, next_img, p)


# ==============================================================================
# PUBLIC ENTRYPOINT
# ==============================================================================
def _verify_voice_wav(wav_path: pathlib.Path, min_rms: float = 0.015) -> float:
    """Confirm synthesized voiceover WAV contains real audible speech (never blank/silent)."""
    if not wav_path.exists() or wav_path.stat().st_size < 4096:
        raise RuntimeError(f"Voiceover WAV missing or empty: {wav_path}")
    samples = _read_wav_float(wav_path)
    rms = float(np.sqrt(np.mean(samples * samples) + 1e-12)) if len(samples) else 0.0
    if rms < min_rms:
        raise RuntimeError(f"Voiceover WAV too quiet/silent (RMS={rms:.5f} < {min_rms:.5f})")
    return rms


def _verify_mp4_has_voiceover(mp4_path: pathlib.Path, min_mean_db: float = -38.0) -> None:
    """Hard safety gate: block any Reel MP4 missing an active, audible audio stream."""
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=codec_name,channels", "-of", "default=noprint_wrappers=1", str(mp4_path)],
        capture_output=True, text=True,
    )
    if probe.returncode != 0 or "codec_name=" not in probe.stdout:
        raise RuntimeError(f"Reel safety gate failed: no audio stream found in {mp4_path.name}")
    vd = subprocess.run(
        ["ffmpeg", "-i", str(mp4_path), "-af", "volumedetect", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    match = re.search(r"mean_volume:\s*([-\d.]+)\s*dB", vd.stderr)
    if not match:
        raise RuntimeError(f"Reel safety gate failed: could not measure volume for {mp4_path.name}")
    mean_db = float(match.group(1))
    if mean_db < min_mean_db:
        raise RuntimeError(f"Reel safety gate failed: audio too quiet ({mean_db:.1f} dB < {min_mean_db:.1f} dB)")
    print(f"[reel_gate] Verified audible voiceover track ({mean_db:.1f} dB mean)")


def _prepare_external_voice_wav(src_path: pathlib.Path, tmp_dir: pathlib.Path) -> pathlib.Path:
    """Convert any phone recording or Colab OmniVoice WAV/MP3/M4A to clean mono 44.1kHz PCM WAV."""
    if not src_path.exists():
        raise FileNotFoundError(f"Voiceover file not found: {src_path}")
    out_wav = tmp_dir / "voice_external.wav"
    subprocess.run(
        ["ffmpeg", "-y", "-i", str(src_path), "-ar", str(SAMPLE_RATE), "-ac", "1", str(out_wav)],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    return out_wav


def render_urdu_reel_mp4(
    script: dict,
    output_mp4: pathlib.Path,
    handle: str = "@aiwithaftab",
    voice: str = DEFAULT_URDU_VOICE,
    voice_audio_path: Optional[pathlib.Path] = None,
    avatar_presenter: bool = False,
    avatar_video_path: Optional[pathlib.Path] = None,
    cta_verb: str = "FOLLOW",
) -> Tuple[pathlib.Path, float]:
    """Build a professionally edited 30-50s Urdu motion-graphics Reel/Short MP4 (1080x1920 @ 25fps)."""
    scenes = script.get("scenes", [])
    if len(scenes) < 3:
        raise ValueError("Reel script must contain at least 3 scenes.")

    scene_visuals = _assign_scene_visuals(scenes, str(script.get("topic", "")))
    tmp_dir = pathlib.Path(tempfile.mkdtemp(prefix="aiwithaftab_reel_"))
    avatar_streamer: Optional[_AvatarVideoStreamer] = None
    try:
        raw_voice: Optional[pathlib.Path] = None
        raw_timings: List[Tuple[float, float]] = []

        if voice_audio_path is not None:
            ext_wav = _prepare_external_voice_wav(pathlib.Path(voice_audio_path), tmp_dir)
            v_rms = _verify_voice_wav(ext_wav)
            dur = _probe_duration(ext_wav)
            raw_voice = ext_wav
            raw_timings = _compute_scene_timings(scenes, ext_wav, dur)
            print(f"[reel_gate] External voiceover OK ({pathlib.Path(voice_audio_path).name}, {dur:.2f}s, RMS={v_rms:.4f})")
        else:
            gem = _synthesize_gemini_single_take(scenes, tmp_dir)
            if gem is not None:
                cand_voice, cand_timings = gem
                try:
                    v_rms = _verify_voice_wav(cand_voice)
                    print(f"[reel_gate] Gemini voiceover OK (RMS={v_rms:.4f})")
                    raw_voice, raw_timings = cand_voice, cand_timings
                except RuntimeError as exc:
                    print(f"[reel_gate] Gemini voiceover rejected ({exc}); falling back to edge-tts.")

        if raw_voice is None:
            print("[reel_tts] Falling back to edge-tts (mandatory voiceover).")
            raw_voice, raw_timings = _synthesize_edge_fallback(scenes, tmp_dir, voice=voice)
            v_rms = _verify_voice_wav(raw_voice)
            print(f"[reel_gate] edge-tts voiceover OK (RMS={v_rms:.4f})")

        master_wav, timings, rms_env = _master_audio_with_music_and_sfx(raw_voice, raw_timings, scene_visuals, tmp_dir)
        total_dur = timings[-1][1]
        total_frames = len(rms_env)

        bg_dark, bg_light = _build_base_backgrounds()
        portrait_img = _faded_cutout(target_h=650, side_fade_ratio=0.22, bottom_start_ratio=0.60)
        logo_img = _clean_logo_badge(230)
        avatar_static: Optional[Image.Image] = None
        if avatar_presenter:
            avatar_static = _build_circular_avatar(AVATAR_DISC_SIZE)
            if avatar_video_path is not None and pathlib.Path(avatar_video_path).exists():
                avatar_streamer = _AvatarVideoStreamer(pathlib.Path(avatar_video_path), size=AVATAR_DISC_SIZE)
                print(f"[reel_avatar] Using lip-synced avatar video: {pathlib.Path(avatar_video_path).name}")
            else:
                print("[reel_avatar] Using animated studio cutout presenter (Aftab Hussain)")
        sprites: Dict[str, object] = {
            "orb_dark": _make_soft_orb(680, (*CYAN, 26)),
            "orb_light": _make_soft_orb(680, (*BLUE, 18)),
            "intro_halos": (
                _make_soft_orb(620, (*RIM_CYAN, 86)),
                _make_soft_orb(620, (*RIM_GOLD, 68)),
            ),
            "outro_halo": _make_soft_orb(560, (*CYAN, 74)),
        }

        output_mp4.parent.mkdir(parents=True, exist_ok=True)
        ffmpeg_log = tmp_dir / "ffmpeg.log"
        ffmpeg_cmd = [
            "ffmpeg", "-y",
            "-f", "rawvideo", "-vcodec", "rawvideo",
            "-s", f"{WIDTH}x{HEIGHT}", "-pix_fmt", "rgb24", "-r", str(FPS),
            "-i", "-",
            "-i", str(master_wav),
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "24",
            "-pix_fmt", "yuv420p", "-r", str(FPS), "-fps_mode", "cfr",
            "-c:a", "aac", "-b:a", "128k",
            "-shortest", "-movflags", "+faststart",
            str(output_mp4),
        ]
        log_fh = ffmpeg_log.open("wb")
        proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=log_fh)
        assert proc.stdin is not None

        half_trans = TRANS_DUR * 0.5
        pipe_error = None
        try:
            for fidx in range(total_frames):
                gt = fidx / FPS
                amp = float(rms_env[fidx])
                cur_avatar = avatar_static
                if avatar_streamer is not None:
                    live_av = avatar_streamer.get_frame(fidx)
                    if live_av is not None:
                        cur_avatar = live_av
                s_idx = len(timings) - 1
                for i, (st, en) in enumerate(timings):
                    if st <= gt < en:
                        s_idx = i
                        break
                st, en = timings[s_idx]

                cur_img = _render_scene_frame(
                    s_idx, max(0.0, gt - st), gt, total_dur, amp,
                    scenes[s_idx], scene_visuals[s_idx], script,
                    bg_dark, bg_light, portrait_img, logo_img, handle,
                    sprites=sprites,
                    avatar_presenter=avatar_presenter,
                    avatar_img=cur_avatar,
                    cta_verb=cta_verb,
                )

                # Smooth overlapping transitions at scene boundaries!
                if s_idx > 0 and (gt - st) < half_trans:
                    prev_st, _ = timings[s_idx - 1]
                    prev_img = _render_scene_frame(
                        s_idx - 1, max(0.0, gt - prev_st), gt, total_dur, amp,
                        scenes[s_idx - 1], scene_visuals[s_idx - 1], script,
                        bg_dark, bg_light, portrait_img, logo_img, handle,
                        sprites=sprites,
                        avatar_presenter=avatar_presenter,
                        avatar_img=cur_avatar,
                        cta_verb=cta_verb,
                    )
                    tp = 0.5 + (gt - st) / TRANS_DUR
                    cur_img = _apply_transition(prev_img, cur_img, tp, s_idx - 1)
                elif s_idx < len(timings) - 1 and (en - gt) < half_trans:
                    next_st, _ = timings[s_idx + 1]
                    next_img = _render_scene_frame(
                        s_idx + 1, max(0.0, gt - next_st), gt, total_dur, amp,
                        scenes[s_idx + 1], scene_visuals[s_idx + 1], script,
                        bg_dark, bg_light, portrait_img, logo_img, handle,
                        sprites=sprites,
                        avatar_presenter=avatar_presenter,
                        avatar_img=cur_avatar,
                        cta_verb=cta_verb,
                    )
                    tp = (half_trans - (en - gt)) / TRANS_DUR
                    cur_img = _apply_transition(cur_img, next_img, tp, s_idx)

                try:
                    proc.stdin.write(cur_img.convert("RGB").tobytes())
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

        _verify_mp4_has_voiceover(output_mp4)
        final_dur = _probe_duration(output_mp4)
        print(f"[reel_builder] Rendered pro Reel: {output_mp4.name} ({final_dur:.2f}s, visuals={scene_visuals})")
        return output_mp4, final_dur
    finally:
        if avatar_streamer is not None:
            avatar_streamer.close()
        shutil.rmtree(tmp_dir, ignore_errors=True)
