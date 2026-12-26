# Lip-Synced Talking-Head Avatar Queue (`assets/avatar_queue/`)

By default, every daily YouTube Short automatically features **Aftab Hussain's animated studio avatar presenter** (`assets/aftab_portrait_cutout.png`) with voice-reactive glow, speaking ring, subtle motion bounce, and live equalizer — **\$0/month**, 24/7 on GitHub Actions.

Whenever you want **true neural lip-sync** (moving lips/head synced to every word), drop an MP4 clip into this folder:

## Naming Convention
- **Targeted slot:** `YYYY-MM-DD_yt_slot_01.mp4` (or `_02.mp4`) — accepts `.mp4`, `.mov`, `.webm`, `.mkv`
- **FIFO queue:** Any other filename (e.g., `avatar_01_agents.mp4`) is consumed in alphabetical order on the next YouTube Short run.
- **Optional matching script:** Place a `.json` file with the same stem (e.g. `avatar_01_agents.json`) containing `topic`, `title`, `highlight`, `caption`, and `scenes`.
- Each queued clip is tracked inside `state/youtube_history.json` (`used_avatar_files`) so it is used **exactly once**.
- When this folder is empty, the pipeline automatically falls back to Aftab's **animated studio cutout presenter** so daily Shorts never stop.

## How to Generate Free Lip-Synced Avatar Clips
1. **Free Google Colab / Kaggle T4 GPU:** Use open-source **MuseTalk**, **LivePortrait**, or **SadTalker** with `assets/aftab_portrait.jpg` + your audio file (`assets/voice_queue/*.wav`).
2. **Local NVIDIA GPU (GTX 1650 4 GB):** Lightweight **Wav2Lip** or **SadTalker** works locally for 35–45s square/portrait clips (`512×512`).
3. Drop the exported `.mp4` right here (keep it small, e.g., `512×512` H.264, `~1–3 MB`), push to GitHub, and the next scheduled Short automatically embeds it inside the animated circular presenter frame!
