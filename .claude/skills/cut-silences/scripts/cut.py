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
        for w in words:
            if w['s'] >= x - 1e-3 and w['e'] <= y + 1e-3:
                out.append({**w, 's': round(t + w['s'] - x, 2), 'e': round(t + w['e'] - x, 2)})
        t += y - x
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('video')
    ap.add_argument('--min-gap', type=float, default=0.35); ap.add_argument('--lead', type=float, default=0.08)
    ap.add_argument('--tail', type=float, default=0.14); ap.add_argument('--drop', default='')
    ap.add_argument('--keep-fillers', action='store_true'); ap.add_argument('--punch', type=float, default=1.0)
    ap.add_argument('--punch-y', type=float, default=0.38); ap.add_argument('--out'); ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()
    src = os.path.abspath(a.video); base = os.path.splitext(src)[0]
    if not (os.path.exists(base + '.words.json') and os.path.exists(base + '.speech.json')):
        subprocess.run([os.path.join(TX, '.venv', 'bin', 'python'), os.path.join(TX, 'scripts', 'transcribe.py'), src], check=True,
                       stdout=subprocess.DEVNULL)
    words = json.load(open(base + '.words.json')); speech = json.load(open(base + '.speech.json'))
    dur, W, H, fps, has_audio = probe(src)
    keep = plan(words, speech, dur, a)
    if not keep: sys.exit('Nothing left to keep: no speech found.')
    total = sum(y - x for x, y in keep)
    print(f'{len(keep)} pieces kept, {dur:.1f}s -> {total:.1f}s ({dur - total:.1f}s of silence and cuts removed)')
    for x, y in keep: print(f'  keep {x:7.2f} - {y:7.2f}')
    if a.dry_run: return

    out = os.path.abspath(a.out or base + '_cut.mp4')
    W2, H2 = W - W % 2, H - H % 2
    f = []
    for i, (x, y) in enumerate(keep):
        v = f'[0:v]trim=start={x:.3f}:end={y:.3f},setpts=PTS-STARTPTS'
        if a.punch > 1.001 and i % 2 == 1:
            cw, ch = f'trunc(iw/{a.punch}/2)*2', f'trunc(ih/{a.punch}/2)*2'
            v += f',crop={cw}:{ch}:(iw-ow)/2:(ih-oh)*{a.punch_y:.3f},scale={W2}:{H2}:flags=lanczos'
        else:
            v += f',scale={W2}:{H2}'
        f.append(v + f',setsar=1,fps={fps:.3f}[v{i}]')
        if has_audio:
            d = y - x; fd = min(0.012, d / 4)
            f.append(f'[0:a]atrim=start={x:.3f}:end={y:.3f},asetpts=PTS-STARTPTS,afade=t=in:d={fd:.3f},'
                     f'afade=t=out:st={d - fd:.3f}:d={fd:.3f}[a{i}]')
    pairs = ''.join(f'[v{i}]' + (f'[a{i}]' if has_audio else '') for i in range(len(keep)))
    f.append(f'{pairs}concat=n={len(keep)}:v=1:a={1 if has_audio else 0}[v]' + ('[a]' if has_audio else ''))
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
