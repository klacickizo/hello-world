#!/usr/bin/env python3
"""Finish a vertical video and export it for TikTok, Instagram Reels and WhatsApp Status.

usage: python3 export.py <video> [options]

  --targets tiktok,whatsapp   which files to make (tiktok = also right for Reels and Shorts)
  --look pop                  pop = a touch more contrast, colour and sharpness; none = leave the picture as it is
  --lufs -14                  loudness target. -14 is what TikTok, Reels and Shorts play at
  --wa-max 60                 longest WhatsApp Status part, in seconds (WhatsApp allows up to 60)
  --words <words.json>        split WhatsApp parts in pauses between words instead of mid-word
  --outdir <dir>              default: next to the video

Outputs <name>_tiktok.mp4 (1080x1920, high quality) and <name>_wa1.mp4, _wa2.mp4 ... (720x1280, small files).
A video that isn't 9:16 is fitted onto a blurred copy of itself instead of being cropped.
"""
import argparse, json, math, os, subprocess, sys


def run(cmd, **kw): return subprocess.run(cmd, check=True, **kw)


def probe(path):
    j = json.loads(run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration:stream=codec_type,width,height,avg_frame_rate:stream_side_data=rotation',
                        '-of', 'json', path], capture_output=True).stdout)
    v = next(s for s in j['streams'] if s['codec_type'] == 'video')
    w, h = v['width'], v['height']
    rot = abs(int(next((d.get('rotation', 0) for d in v.get('side_data_list', []) if 'rotation' in d), 0)))
    if rot in (90, 270): w, h = h, w
    n, d = (v.get('avg_frame_rate') or '30/1').split('/')
    fps = float(n) / float(d or 1) if float(n) else 30.0
    return float(j['format']['duration']), w, h, fps, any(s['codec_type'] == 'audio' for s in j['streams'])


def loudness(path, lufs):
    """First loudnorm pass: measure, so the second pass lands exactly on target without pumping."""
    r = subprocess.run(['ffmpeg', '-hide_banner', '-i', path, '-vn', '-af', f'loudnorm=I={lufs}:TP=-1.0:LRA=11:print_format=json', '-f', 'null', '-'],
                       capture_output=True, text=True)
    txt = r.stderr[r.stderr.rfind('{'):r.stderr.rfind('}') + 1]
    m = json.loads(txt)
    return (f"loudnorm=I={lufs}:TP=-1.0:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
            f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")


def video_chain(W, H, w, h, look):
    fit = (f'scale={W}:{H}:flags=lanczos' if abs(w / h - W / H) < 0.01 else
           f'split[bg][fg];[bg]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},gblur=sigma=40,eq=brightness=-0.06[b];'
           f'[fg]scale={W}:{H}:force_original_aspect_ratio=decrease:flags=lanczos[f];[b][f]overlay=(W-w)/2:(H-h)/2')
    pop = ',eq=contrast=1.05:saturation=1.12:gamma=1.01,unsharp=5:5:0.55:5:5:0' if look == 'pop' else ''
    return fit + pop + ',setsar=1,format=yuv420p'


def wa_parts(dur, max_len, words):
    n = math.ceil(dur / max_len - 1e-6)
    if n <= 1: return [(0.0, dur)]
    cuts, start = [], 0.0
    gaps = [(words[i]['e'] + words[i + 1]['s']) / 2 for i in range(len(words) - 1)] if words else []
    for k in range(1, n):
        ideal = dur * k / n
        ok = [g for g in gaps if start + 5 < g <= start + max_len - 0.2]
        cut = min(ok, key=lambda g: abs(g - ideal) - (0.5 if words[gaps.index(g)]['w'][-1:] in '.?!' else 0)) if ok else min(start + max_len, ideal)
        cuts.append(cut); start = cut
    edges = [0.0] + cuts + [dur]
    return list(zip(edges[:-1], edges[1:]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('video'); ap.add_argument('--targets', default='tiktok,whatsapp'); ap.add_argument('--look', default='pop')
    ap.add_argument('--lufs', type=float, default=-14); ap.add_argument('--wa-max', type=float, default=60)
    ap.add_argument('--words'); ap.add_argument('--outdir')
    a = ap.parse_args()
    src = os.path.abspath(a.video); name = os.path.splitext(os.path.basename(src))[0]
    outdir = os.path.abspath(a.outdir or os.path.dirname(src)); os.makedirs(outdir, exist_ok=True)
    dur, w, h, fps, has_audio = probe(src)
    fr = min(60.0, round(fps, 3))
    af = loudness(src, a.lufs) if has_audio else None
    words = json.load(open(a.words)) if a.words else []
    made = []
    for t in a.targets.split(','):
        if t == 'tiktok':
            out = os.path.join(outdir, f'{name}_tiktok.mp4')
            cmd = ['ffmpeg', '-v', 'error', '-stats', '-y', '-i', src, '-filter_complex', f'[0:v]{video_chain(1080, 1920, w, h, a.look)},fps={fr}[v]', '-map', '[v]',
                   '-c:v', 'libx264', '-profile:v', 'high', '-preset', 'slow', '-crf', '20', '-maxrate', '12M', '-bufsize', '24M', '-g', str(int(fr * 2))]
            if af: cmd += ['-map', '0:a:0', '-af', af, '-ar', '48000', '-c:a', 'aac', '-b:a', '192k']
            run(cmd + ['-movflags', '+faststart', out]); made.append(out)
        elif t == 'whatsapp':
            parts = wa_parts(dur, a.wa_max, words)
            for i, (x, y) in enumerate(parts, 1):
                out = os.path.join(outdir, f'{name}_wa{i}.mp4' if len(parts) > 1 else f'{name}_whatsapp.mp4')
                cmd = ['ffmpeg', '-v', 'error', '-stats', '-y', '-ss', f'{x:.3f}', '-to', f'{y:.3f}', '-i', src,
                       '-filter_complex', f'[0:v]{video_chain(720, 1280, w, h, a.look)},fps={min(fr, 30)}[v]', '-map', '[v]',
                       '-c:v', 'libx264', '-profile:v', 'main', '-preset', 'slow', '-crf', '23', '-maxrate', '3M', '-bufsize', '6M']
                if af: cmd += ['-map', '0:a:0', '-af', af, '-ar', '44100', '-c:a', 'aac', '-b:a', '128k']
                run(cmd + ['-movflags', '+faststart', out]); made.append(out)
        else:
            sys.exit(f'Unknown target {t} (use tiktok, whatsapp)')
    for m in made:
        d = float(run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', m], capture_output=True, text=True).stdout)
        print(f'{os.path.getsize(m) / 1e6:6.1f} MB  {d:5.1f}s  {m}')


if __name__ == '__main__':
    main()
