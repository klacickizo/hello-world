---
name: edit-reel
description: Edit a raw talking-head clip into a sharp, scroll-stopping short for TikTok, Instagram Reels and WhatsApp Status - transcribe it, cut silences and retakes, add punch-in jump cuts, burn in animated captions, add a few story-matched effects, level the sound and export per app. Use when someone uploads a raw video and asks to edit it, make it viral, make it catchy, caption it and cut it, or types /edit-reel.
---

# /edit-reel: raw clip to finished short

The person is usually not technical. Do the work, keep replies short, and never ask them to run commands.

Skills used (all in `.claude/skills/`): **transcribe**, **cut-silences**, **effects**, **captions**, **reel-export**.
First time on a machine: `bash scripts/setup.sh` (prints `READY`, about a minute plus a 600 MB model download).

Work in a scratch folder. Copy the upload there first, and put finished files where the person can open them.

## 1. Understand the clip
1. `ffprobe` it (length, size, fps; vertical or not).
2. Transcribe: `../transcribe/.venv/bin/python ../transcribe/scripts/transcribe.py <video>`. Read the `.txt`.
3. Look at a contact sheet (one frame per second with ffmpeg `fps=1,scale=270:-1,tile=6x2`): where the face sits, background, framing, and whether captions are already burned in.
4. Map the story in one line per beat: **hook**, **problem**, **turn**, **payoff**, **call to action**. Effects go on these beats, not at random.

## 2. Tighten
`python3 ../cut-silences/scripts/cut.py <video> --punch 1.1 [--drop retake ranges]` (dry-run first).
- Cut every pause over about 0.35s, plus ums, false starts and repeated takes. Dead air is the main reason people scroll away.
- `--punch 1.1` zooms in on alternate cuts so jump cuts look intentional.
- **Hook check:** the first 1 to 2 seconds must be a strong line. If the clip opens with "Hi guys" or "So today", suggest dropping it (or do it if they asked for a full edit) and say so in one line.
- **Best line first:** when the strongest line comes later (a bold rule, a number, a punchline), open on it with `--hook a-b` as a teaser, then the story from the start.
- **Fluent speaker, no pauses?** Add `--beats 4` so the punch-in still changes every few seconds.
- After cutting, re-transcribe the cut file and compare: a missing or garbled word at a cut means loosen that `--drop` edge.

## 2b. Studio quality (when they ask for studio, sharp, a colour grade or to stand out)
Use the **studio-polish** skill: `python3 ../studio-polish/scripts/polish.py <cut video>` for voice and picture clean-up, then `studio` as the first effect over the whole clip, and export with `--look none`.

## 3. Effects (2 to 5 for a 60s clip; fewer is better, unless they ask for lots)
Use the **effects** skill on the `_cut.mp4` with its `_cut.words.json` timings.
- One effect per story beat, 1.5 to 4s each, with clean video between them. Good defaults:
  - hook: `spotlight` (with a 1-word glowing `text`) or `backdrop-word`
  - an emphasis word: `lean-in` (zoom 1.25 to 1.3)
  - the problem or a sad beat: `moody` with `grade=bw`
  - a serious line: `slow-push` (zoom 1.25)
  - a punchline or insult: `reject-stamp` (pick a `color` that contrasts with their clothes)
  - the payoff: `backdrop-word` with the key word, or `messages` showing results
  - the call to action: `lean-in` on "follow" or "DM", or `tap` for a Follow button
- Write the words in effects from what they actually say. Never leave the skill's demo text ("Vibha", "197K", "Edited by Claude", "Rendering 4K") in a client video. Use options to replace it, or pick another effect.
- **Check stills for every effect before rendering.** Things that went wrong before and how they were fixed:
  - Big head high in frame hides text placed "behind the head": use a shorter word, or put it at a different moment.
  - `messages` defaults can cover the face: set `y` so the stack sits between chin and captions.
  - A red stamp vanishes on a red shirt: change `color`. The face guard also hides stamps near a beard: lower `y` (0.85).
  - `spotlight` text can clip at the top: use `push=1.0`.
  - Toggle and widget cards above the head get hidden when the head fills the frame: skip them.

## 4. Captions
Use the **captions** skill on the effects output, with the `_cut.words.json` (words don't move after cutting).
- Tidy the words first (spelling, one `"k": true` key word per line, `"br": true` line breaks of 2 to 4 words).
- Default style `pop-sticker` (high energy) or `editorial-highlight` (calm, premium). Put them under the chin, `--y 64` to 70, and check stills so they never cover the mouth.
- Skip this step if the video already has burned-in captions.

## 5. Export
`python3 ../reel-export/scripts/export.py <final>.mp4 --words <final words.json>` makes `_tiktok.mp4` (TikTok, Reels, Shorts) and the WhatsApp Status part(s). Send the files with SendUserFile, and commit them if working in a repo.

## Rules that make shorts perform
- Hook in the first 2 seconds: say the most surprising line first, with an effect on it.
- No dead air. Something should change every 2 to 4 seconds: a cut, a punch-in or a caption beat.
- Always caption. Most people watch with the sound off.
- Keep the face uncovered and the captions readable. Clean beats busy.
- One clear call to action at the end.
- Be honest that it's a draft: they should watch it before posting. Background music and sound effects are not included; suggest adding a trending sound in TikTok or CapCut.
