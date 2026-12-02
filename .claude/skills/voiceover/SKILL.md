---
name: voiceover
description: Make an AI voiceover from a script, offline (Kokoro, Apache-2.0 - free for commercial use), and get word timings for it, for ads, explainers and promos made without a talking head. Use when someone wants a video made from a script or topic, asks for a voiceover, narration, text to speech or an AI voice.
---

# AI voiceover

Setup (once per machine): `bash ../edit-reel/scripts/setup.sh` installs everything, this included (about 350 MB of model files from GitHub releases).

1. Write the script as plain text, **one line per beat**, about 2.5 words a second (20 s ≈ 50 words). Hook first, call to action last. Spell what must be pronounced a certain way: `G-B-P`, `Nee-bo`, "five hundred thousand naira".
2. `.venv/bin/python scripts/vo.py script.txt vo.wav --voice am_michael --speed 1.05`
   - Male: `am_michael` (default, warm and clear), `am_fenrir` (faster, punchier), `am_onyx` (deep, slower), `bm_george` (British). Female: `af_heart`, `af_bella`, `bf_emma`.
   - Voices are American or British. Say so when the audience expects another accent, and offer that the person records the script themselves.
3. Check it: `../transcribe/.venv/bin/python ../transcribe/scripts/transcribe.py vo.wav`. The transcript should match the script word for word. If a word comes back wrong, respell it phonetically and regenerate. The `vo.words.json` it writes holds the timings that the animation and captions are built on.
4. Light processing only (high-pass, gentle compression, limiter). Kokoro output is clean and needs no de-essing or noise reduction.

For a whole ad from a script, build the scenes with the **motion-graphics** skill. Put the voice in as `<audio id="vo" class="clip" ... data-volume="1">` on the root, time every tween to `vo.words.json`, then run `sfx.py`, captions and reel-export as usual.
