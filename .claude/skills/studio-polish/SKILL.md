---
name: studio-polish
description: Make a phone talking video look and sound studio-made - clearer, de-boxed voice with noise reduction, de-essing, compression and no clipping; a cleaner picture; and (with the effects skill's `studio` look) the person popping off a softly blurred, dimmed background with a crisp, contrasty grade. Use when someone asks for studio quality, a cleaner or sharper look, better audio, to stand out, colour grade, or to blur the background.
---

# Studio polish

Two parts. Run them after cut-silences and before the other effects.

## 1. Clean-up: `python3 scripts/polish.py <video> [--voice studio|light|off] [--denoise 1.0]`
Writes `<video>_clean.mp4` with the same timing, so the words.json from cut-silences still fits.
- **Voice `studio`** (default): 75 Hz rumble cut, light noise reduction, -2.5 dB at 250 Hz (boxy room), +2.5 dB at 3.2 kHz (clarity), a little air, a gentle de-esser, 2.5:1 compression and a peak limiter. Phone audio that clips (peaks above 0 dB from auto-gain) comes out clean.
- **Voice `light`**: rumble cut, noise reduction and the limiter only, for an already good mic.
- **`--denoise`**: hqdn3d clean-up of noise and compression blocks. 1 is the default, 0 turns it off, and anything above 1.5 starts to smear skin.
- Loudness is not set here: reel-export sets -14 LUFS at the end.

## 2. The look: the effects skill's `studio` effect
Put it **first** in the effects plan and run it over the whole clip:
`{"fx": "studio", "start": 0, "end": <duration>}`. It uses the person cut-out to:
- blur the room softly with no halo around the head (`blur`, default 0.010 of the frame width)
- dim the room (`dim`, 0.72) and calm its colour (`desat`, 0.65)
- sharpen the person (`sharp`, 0.70), with local contrast, a soft S-curve, slightly richer colour and warmth (`warm`, 0.03)
- add a vignette (`vig`, 0.35)

Check two stills against the original, including a close crop of the hairline and beard edge. Lower `blur` if the edge looks cut out. Then export with `--look none`, because the grade and sharpening are already done.

It processes every frame at full size, so a 60s clip takes 10 to 15 minutes in the effects pass. Run that pass in the background.
