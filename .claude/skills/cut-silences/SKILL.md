---
name: cut-silences
description: Remove dead air from a talking video - silences, long pauses, ums and uhs, false starts and retakes - with optional punch-in zooms on the jump cuts. Use when someone says cut the silence, remove pauses, tighten this, jump cut, make it faster, remove the dead space, or uploads a raw talking clip to edit.
---

# Cut silences and dead air

`python3 scripts/cut.py <video> [options]` makes `<video>_cut.mp4` and `<video>_cut.words.json`, with word timings already moved to the cut video, so captions and effects need no new transcript. It runs the transcribe skill first if the words are missing (run `bash ../edit-reel/scripts/setup.sh` once on a new machine).

## Steps
1. Transcribe if needed, then read `<video>.txt` and the words.
2. Look for **retakes and false starts**: the same sentence said twice, a line abandoned halfway, "wait, let me say that again". Keep the best take, usually the last one, and pass the others with `--drop start-end` using times from the ORIGINAL video's words.json. Tell the person in one line what you dropped.
3. `--dry-run` first: it prints the pieces kept and how many seconds go.
4. Run it for real, then transcribe the cut file and compare it with the original transcript: every kept word should still be there. A missing or garbled word at a cut means it got clipped, so raise `--tail` (or `--lead`) and cut again.

## Options
| Flag | Default | Use |
|---|---|---|
| `--min-gap` | 0.35 | pauses shorter than this stay. 0.25 = very tight TikTok pace, 0.5 = relaxed |
| `--lead` / `--tail` | 0.08 / 0.14 | breathing room before and after each spoken stretch |
| `--drop a-b,c-d` | none | extra ranges to remove (retakes, mistakes, off-topic bits) |
| `--keep-fillers` | off | keep um / uh / erm |
| `--punch 1.1` | 1 (off) | zoom in 10% on every other cut so jump cuts feel deliberate. Use 1.08 to 1.15 |
| `--punch-y` | 0.38 | where the face sits vertically (0 top, 1 bottom) for the zoom centre |
| `--beats 4` | 0 (off) | with `--punch`: also switch the zoom at sentence and comma breaks, at least this many seconds apart, without cutting anything. Use it for fluent speakers who leave no pauses |
| `--hook a-b,c-d` | none | play these ranges (original seconds, used exactly) first as a teaser, then the video from the start. Use it to open on the best line. The line still plays in its normal place unless you `--drop` it there. Split a range to tighten a pause inside the teaser |

## Notes
- Cuts get a tiny audio fade, so there are no clicks.
- With `--punch`, run the effects skill AFTER cutting, never before (effects follow the face; a punch crop after them would cut them off).
