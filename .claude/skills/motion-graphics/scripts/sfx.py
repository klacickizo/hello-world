#!/usr/bin/env python3
"""Add sound design under the voice: whooshes, pops, dings, clicks and impacts on the motion graphics' cues.

usage: python3 sfx.py <video> <cues.json> [--out <file>] [--level -14]

cues.json: [{"t": 1.08, "s": "whoosh"}, {"t": 4.45, "s": "pop", "v": 0.8}, ...]
  t  video second the sound lands on (put it on the graphic's entrance frame)
  s  whoosh | pop | ding | click | impact | error | swipe
  v  optional loudness multiplier (1 = normal)
--level   peak level of a sound at v=1, in dB below full scale (default -14: about 8 to 12 dB under a cleaned voice)

The sounds are synthesised with ffmpeg (no downloads, no licences). The video stream is copied untouched.
"""
import argparse, json, os, subprocess, tempfile

SOUNDS = {  # ffmpeg lavfi sources, each roughly peak-normalised
    # noise-based sounds stay below 2.5-3.5 kHz: higher, they read as hiss on top of the voice's "s" sounds
    'whoosh': 'anoisesrc=d=0.42:c=brown:a=0.9:r=48000,highpass=f=150,lowpass=f=2500,afade=t=in:d=0.22:curve=exp,afade=t=out:st=0.22:d=0.2,volume=3.5',
    'swipe':  'anoisesrc=d=0.22:c=pink:a=0.7:r=48000,highpass=f=500,lowpass=f=3500,afade=t=in:d=0.08,afade=t=out:st=0.08:d=0.14,volume=2.0',
    'pop':    "aevalsrc='0.9*sin(2*PI*(480+520*exp(-45*t))*t)*exp(-28*t)':d=0.16:s=48000",
    'ding':   "aevalsrc='0.6*(sin(2*PI*1318*t)+0.45*sin(2*PI*1975*t)+0.2*sin(2*PI*2637*t))*exp(-5.5*t)':d=0.7:s=48000",
    'click':  "aevalsrc='0.9*sin(2*PI*2300*t)*exp(-140*t)+0.4*sin(2*PI*900*t)*exp(-90*t)':d=0.06:s=48000",
    'impact': "aevalsrc='0.95*sin(2*PI*(55+110*exp(-22*t))*t)*exp(-8*t)':d=0.45:s=48000",
    'error':  "aevalsrc='0.5*(sin(2*PI*196*t)+sin(2*PI*147*t))*exp(-7*t)':d=0.38:s=48000",
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('video'); ap.add_argument('cues'); ap.add_argument('--out'); ap.add_argument('--level', type=float, default=-14)
    a = ap.parse_args()
    src = os.path.abspath(a.video); out = os.path.abspath(a.out or os.path.splitext(src)[0] + '_sfx.mp4')
    cues = json.load(open(a.cues))
    gain = 10 ** (a.level / 20)
    parts, labels = [], []
    for i, c in enumerate(cues):
        if c['s'] not in SOUNDS: raise SystemExit(f"unknown sound {c['s']} (use {', '.join(SOUNDS)})")
        ms = max(0, int(round(c['t'] * 1000)))
        parts.append(f"{SOUNDS[c['s']]},aformat=channel_layouts=stereo,volume={gain * float(c.get('v', 1)):.4f},adelay={ms}|{ms}[s{i}]")
        labels.append(f'[s{i}]')
    fc = ';\n'.join(parts + [f"[0:a]aformat=channel_layouts=stereo[voice]",
                             f"[voice]{''.join(labels)}amix=inputs={len(cues) + 1}:duration=first:normalize=0:dropout_transition=0[a]"])
    with tempfile.NamedTemporaryFile('w', suffix='.txt', delete=False) as f: f.write(fc); script = f.name
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-filter_complex_script', script, '-map', '0:v', '-map', '[a]',
                    '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-movflags', '+faststart', out], check=True)
    os.unlink(script)
    print(f'Done: {out} ({len(cues)} sounds)')


if __name__ == '__main__':
    main()
