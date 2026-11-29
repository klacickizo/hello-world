---
name: transcribe
description: Get the spoken words out of a raw video or audio file with exact timings, offline. Writes a words.json (for captions and effects), an .srt subtitle file and a plain transcript. Use when someone uploads a video without captions and wants captions, subtitles, a transcript, word timings, or "what did I say at 0:12".
---

# Transcribe a video

Offline speech-to-text: NVIDIA Parakeet TDT 0.6B (English, with punctuation and capitals) plus Silero voice detection, run with sherpa-onnx. No Hugging Face or API key needed; the models come from GitHub releases.

## Setup (once per machine)
`bash scripts/setup.sh` (prints `READY`). It installs everything the video skills need, not just this one.

## Run
`.venv/bin/python scripts/transcribe.py <video>` writes next to the video:
- `<video>.words.json`: `[{"w": "Hello", "s": 0.21, "e": 0.48}, ...]`, which the captions and effects skills read
- `<video>.srt`: short subtitle lines, for CapCut, YouTube or TikTok's own caption upload
- `<video>.txt`: the whole transcript
- `<video>.speech.json`: the stretches where someone talks, which cut-silences reads

A 60-second clip takes about 10 seconds.

## After it runs
- Read the transcript and fix misheard names, brands and slang in `words.json`, keeping the timings. Ask the person if you're unsure of a spelling.
- The model is English-only. For another language, say so plainly instead of returning a bad transcript.
- Filler words ("um", "uh") are often left out by the model, so a missing "um" is normal.
