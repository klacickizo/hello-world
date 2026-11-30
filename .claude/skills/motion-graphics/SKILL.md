---
name: motion-graphics
description: Animated motion graphics over a talking-head video, built with HyperFrames (HTML + GSAP rendered to video) and timed to the spoken words - kinetic headline type, count-up numbers, price tags, comparison bars, phone notifications, checklists with items struck off, rule cards with ticks and crosses, a Follow button tap - placed in the top band above the head, with synthesised whooshes, pops and dings under the voice. Use when someone asks for motion graphics, animated graphics, kinetic text, infographics, After Effects-style edits, or graphics at the top of the video.
---

# Motion graphics over a talking head

Built with the **hyperframes** skills (HeyGen's open-source HTML-to-video engine) in this folder's siblings. Run their CLI as
`DO_NOT_TRACK=1 HYPERFRAMES_NO_TELEMETRY=1 node ../hyperframes/scripts/plugin-cli.mjs <command>` from the project directory. The two variables keep its telemetry off; send no usage beacon or feedback.

## Where it sits in an edit
cut-silences → studio-polish (and the effects skill's `studio` look only) → **motion graphics** → **sfx** → captions (`--size 0.8` so they don't compete) → reel-export `--look none`.
Don't combine with the effects skill's overlays, which fight the graphics for the same space. Camera moves (punch-ins from cut-silences) are fine.

## Square or landscape footage
Don't letterbox a small square in the middle; it looks cramped. Put the footage's top edge just under the graphics band (y = 600) and scale it up until it reaches the bottom of the frame, cropping the sides evenly. Fill the band behind it with a blurred, darkened copy, and feather only the top edge:
`[0:v]split[a][b];[a]scale=1920:1920,crop=1080:1920,gblur=sigma=50,eq=brightness=-0.17:saturation=0.75[bg];[b]scale=1320:1320,crop=1080:1320:120:0,format=rgba[fg0];[1:v]format=gray[m];[fg0][m]alphamerge[fg];[bg][fg]overlay=0:600`
(input 1 is a 1080x1320 mask that fades from black to white over the top 80 px). Captions then sit on the chest at about `--y 76`.

## Steps
1. Base video: the graded cut, re-encoded with a keyframe every second, or seeking freezes:
   `ffmpeg -i in.mp4 -c:v libx264 -crf 16 -g 30 -keyint_min 30 -c:a copy <project>/assets/base.mp4`
2. Project: `plugin-cli.mjs init <dir> --skip-skills --skill=hyperframes`, then replace `index.html` with a copy of `templates/top-band-example.html` and rewrite its scenes:
   - Root is 1080x1920, `data-duration` = the base video's ffprobe length. The `<video id="base">` keeps the sound (`data-has-audio="true"`).
   - **One scene per story beat** (about one every 4 to 6 s), each a `.scene.clip` with `data-start`/`data-duration` on track 1. Every tween's time is the word time from the cut's `words.json`, so each graphic lands on the word it shows.
   - **Placement: the top band only**, `top: 175px` to about `705px` (below the TikTok and Reels top bar, above the head). Check the head top in a contact sheet first. With a punch-in at `--punch-y 0.5`, it moves up about 1%.
   - Light backgrounds: put small text on a dark pill (`rgba(8,10,14,.72)`), and big type gets a text shadow.
   - Use the real numbers and words the person says. Example lines (customer messages, checklist items) are your wording, so say so when you deliver.
3. `plugin-cli.mjs check --json`. Fix errors. Safe-zone warnings on the top edge are expected for YouTube Shorts; keep text at 28 px or more.
4. `plugin-cli.mjs snapshot --at <mid-scene times> --no-end -o snaps` and read `snaps/contact-sheet.jpg`. Nothing may touch the face; nothing small may be unreadable.
5. Render: `plugin-cli.mjs render --quality delivery -o mg.mp4` (run it in the background; a 60s clip takes several minutes).
6. Sound: write `cues.json` with one sound per entrance (whoosh = card in, pop = word or badge, swipe = strike or arrow, ding = notification or tick, impact = slam, error = cross, click = button), then `python3 scripts/sfx.py mg.mp4 cues.json`. Sounds sit about 10 dB under the voice.
7. Captions on top at `--size 0.8 --y 86`, then export.
