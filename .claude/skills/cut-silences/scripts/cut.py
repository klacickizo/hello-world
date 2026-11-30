#!/usr/bin/env python3
"""Cut the dead air out of a talking video: silences, long pauses, filler words and any ranges you name.

usage: python3 cut.py <video> [options]

  --min-gap 0.35     pauses shorter than this stay in (seconds). Lower = tighter, more jump cuts
  --lead 0.08        keep this much before each spoken stretch
  --tail 0.14        keep this much after each spoken stretch (lets the last word breathe)
  --drop 3.2-5.9,... cut these ranges too (retakes, false starts, mistakes), in ORIGINAL video seconds
  --keep-fillers     keep um / uh / erm (removed by default when the transcript has them)
  --punch 1.1        zoom in on every other cut (classic jump-cut punch-in). 1 = off
  --punch-y 0.38     where the face sits, 0 top .. 1 bottom, for the punch-in centre
  --beats 4          with --punch: also switch the zoom at sentence and comma breaks at least this many seconds apart,
                     without cutting anything (for fluent speakers with few pauses). 0 = off
  --hook a-b,c-d     play these ranges (ORIGINAL seconds, used exactly as given) first as a teaser, then the
                     video from the start. They also stay in their normal place unless you --drop them there
  --out <file>       default <video>_cut.mp4
  --dry-run          only print the plan

Needs <video>.words.json and <video>.speech.json from the transcribe skill (made automatically if missing).
Writes <out> plus <out>.words.json with timings moved to the cut video, ready for captions and effects.
"""
import argparse, json, os, re, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TX = os.path.normpath(os.path.join(HERE, '..', '..', 'transcribe'))
FILLERS = {'um', 'umm', 'uh', 'uhh', 'erm', 'er', 'ah', 'hmm', 'mm', 'mhm'}


def probe(path):
    j = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration:stream=codec_type,width,height,avg_frame_rate',
                                   '-of', 'json', path], capture_output=True, check=True).stdout)
    v = next(s for s in j['streams'] if s['codec_type'] == 'video')
    n, d = (v.get('avg_frame_rate') or '30/1').split('/')
    fps = float(n) / float(d or 1) if float(n) else 30.0
    return float(j['format']['duration']), v['width'], v['height'], fps, any(s['codec_type'] == 'audio' for s in j['streams'])


def ranges(s):
    out = []
    for part in filter(None, (s or '').split(',')):
        a, b = part.split('-'); out.append((float(a), float(b)))
    return out


def subtract(keep, cut):
    for a, b in cut:
        nxt = []
        for x, y in keep:
            if b <= x or a >= y: nxt.append((x, y)); continue
            if a > x: nxt.append((x, a))
            if b < y: nxt.append((b, y))
        keep = nxt
    return keep


def plan(words, speech, dur, a):
    spans = [(w['s'], w['e']) for w in words] + [tuple(s) for s in speech]
    spans = sorted((max(0, x - a.lead), min(dur, y + a.tail)) for x, y in spans if y > x)
    keep = []
    for x, y in spans:
        if keep and x - keep[-1][1] < a.min_gap: keep[-1] = (keep[-1][0], max(keep[-1][1], y))
        else: keep.append((x, y))
    cut = ranges(a.drop)
    if not a.keep_fillers:
        cut += [(w['s'], w['e']) for w in words if re.sub(r'[^a-z]', '', w['w'].lower()) in FILLERS]
    keep = [(x, y) for x, y in subtract(keep, cut) if y - x >= 0.12]
    return keep


def remap(words, keep):
    out, t = [], 0.0
    for x, y in keep:
        for w in words:  # a word belongs to the piece that holds its middle; its edges are clamped to the piece
            if x <= (w['s'] + w['e']) / 2 < y:
                out.append({**w, 's': round(t + max(w['s'], x) - x, 2), 'e': round(t + min(w['e'], y) - x, 2)})
        t += y - x
    return out


def beat_splits(words, keep, every, fps):
    """Sentence and clause ends inside the kept pieces, at least `every` seconds apart, snapped to a frame."""
    out = []
    for x, y in keep:
        last = x
        for w in words:
            t = round(w['e'] * fps) / fps
            if w['w'][-1:] in '.?!,' and x < t < y - 1.5 and t - last >= every:
                out.append(t); last = t
    return out


def split(keep, at):
    pieces = []
    for x, y in keep:
        for t in sorted(t for t in at if x < t < y): pieces.append((x, t)); x = t
        pieces.append((x, y))
    return pieces


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('video')
    ap.add_argument('--min-gap', type=float, default=0.35); ap.add_argument('--lead', type=float, default=0.08)
    ap.add_argument('--tail', type=float, default=0.14); ap.add_argument('--drop', default='')
    ap.add_argument('--keep-fillers', action='store_true'); ap.add_argument('--punch', type=float, default=1.0)
    ap.add_argument('--punch-y', type=float, default=0.38); ap.add_argument('--out'); ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--beats', type=float, default=0); ap.add_argument('--hook', default='')
    a = ap.parse_args()
    src = os.path.abspath(a.video); base = os.path.splitext(src)[0]
    if not (os.path.exists(base + '.words.json') and os.path.exists(base + '.speech.json')):
        subprocess.run([os.path.join(TX, '.venv', 'bin', 'python'), os.path.join(TX, 'scripts', 'transcribe.py'), src], check=True,
                       stdout=subprocess.DEVNULL)
    words = json.load(open(base + '.words.json')); speech = json.load(open(base + '.speech.json'))
    dur, W, H, fps, has_audio = probe(src)
    keep = plan(words, speech, dur, a)
    if not keep: sys.exit('Nothing left to keep: no speech found.')
    if a.hook:
        hook = ranges(a.hook)
        keep = [(max(0.0, x), min(dur, y)) for x, y in hook] + keep
        print('hook first: ' + ', '.join(f'{x:.2f} - {y:.2f}' for x, y in hook))
    total = sum(y - x for x, y in keep)
    print(f'{len(keep)} pieces kept, {dur:.1f}s -> {total:.1f}s')
    for x, y in keep: print(f'  keep {x:7.2f} - {y:7.2f}')
    vpieces = split(keep, beat_splits(words, keep, a.beats, fps)) if a.beats > 0 and a.punch > 1.001 else keep
    if len(vpieces) > len(keep): print(f'  {len(vpieces) - len(keep)} extra punch-in changes at sentence ends')
    if a.dry_run: return

    out = os.path.abspath(a.out or base + '_cut.mp4')
    W2, H2 = W - W % 2, H - H % 2
    f = []
    for i, (x, y) in enumerate(vpieces):
        v = f'[0:v]trim=start={x:.3f}:end={y:.3f},setpts=PTS-STARTPTS'
        if a.punch > 1.001 and i % 2 == 1:
            cw, ch = f'trunc(iw/{a.punch}/2)*2', f'trunc(ih/{a.punch}/2)*2'
            v += f',crop={cw}:{ch}:(iw-ow)/2:(ih-oh)*{a.punch_y:.3f},scale={W2}:{H2}:flags=lanczos'
        else:
            v += f',scale={W2}:{H2}'
        f.append(v + f',setsar=1,fps={fps:.3f}[v{i}]')
    for i, (x, y) in enumerate(keep):
        if has_audio:
            d = y - x; fd = min(0.012, d / 4)
            f.append(f'[0:a]atrim=start={x:.3f}:end={y:.3f},asetpts=PTS-STARTPTS,afade=t=in:d={fd:.3f},'
                     f'afade=t=out:st={d - fd:.3f}:d={fd:.3f}[a{i}]')
    # video and audio are joined separately: beat splits change the zoom but never touch the sound
    f.append(''.join(f'[v{i}]' for i in range(len(vpieces))) + f'concat=n={len(vpieces)}:v=1:a=0[v]')
    if has_audio: f.append(''.join(f'[a{i}]' for i in range(len(keep))) + f'concat=n={len(keep)}:v=0:a=1[a]')
    with tempfile.NamedTemporaryFile('w', suffix='.txt', delete=False) as fs: fs.write(';\n'.join(f)); script = fs.name
    cmd = ['ffmpeg', '-v', 'error', '-stats', '-y', '-i', src, '-filter_complex_script', script, '-map', '[v]']
    if has_audio: cmd += ['-map', '[a]', '-c:a', 'aac', '-b:a', '192k']
    cmd += ['-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out]
    subprocess.run(cmd, check=True); os.unlink(script)
    wout = os.path.splitext(out)[0] + '.words.json'
    with open(wout, 'w') as fw: fw.write('[' + ',\n '.join(json.dumps(w, ensure_ascii=False) for w in remap(words, keep)) + ']\n')
    print(f'Done: {out}\nWords for the cut video: {wout}')


if __name__ == '__main__':
    main()
