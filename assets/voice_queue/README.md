# Cloned / Recorded Voiceover Queue (`assets/voice_queue/`)

Drop **OmniVoice Colab-generated** WAV/MP3 files (or clean phone voice recordings) here to have GitHub Actions automatically wrap **your real/cloned voice** in the locked `@aiwithaftab` motion-graphics Reel style (charts, arrows, ducked music, SFX, transitions, live equalizer).

## Naming Convention
- **Targeted slot:** `YYYY-MM-DD_slot_06.wav` (or `_slot_11.wav`, any `.wav`/`.mp3`/`.m4a`/`.ogg`/`.flac`)
- **FIFO queue:** Any other filename (e.g. `reel_01_agents.wav`) is consumed in alphabetical order on the next Reel slot (`2:00 PM` or `7:00 PM PKT`).
- **Optional matching script:** Place a matching `.json` file with the exact same stem (e.g. `reel_01_agents.json`) containing `topic`, `title`, `highlight`, `caption`, and `scenes` so on-screen charts and headings match your voice word-for-word.
- Each file is tracked in `state/history.json` (`used_voice_files`) and used **exactly once**.
- When this folder has no unused files, the pipeline **automatically falls back to Gemini TTS (`Charon`) → `edge-tts`** so every daily Reel always has clear Urdu voiceover.

## Local Test Command
```bash
python scripts/run_autopost.py --test-reel --voice-file assets/voice_queue/reel_01_agents.wav --script-file assets/voice_queue/reel_01_agents.json
```
