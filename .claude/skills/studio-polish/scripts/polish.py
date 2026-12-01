#!/usr/bin/env python3
"""Studio clean-up for a phone talking video: clearer voice, cleaner picture.

usage: python3 polish.py <video> [--voice studio|light|off] [--denoise 1.0] [--out <file>]

  --voice studio   rumble cut, smooth noise reduction, two-stage de-essing, tamed hiss and harsh highs,
                   a touch of warmth and clarity, gentle compression and a peak limiter (default)
  --voice light    rumble cut, noise reduction, de-essing and the limiter only
  --denoise 1.0    picture noise and compression-block clean-up strength (0 = off, 2 = strong)

Writes <video>_clean.mp4. Run it after cut-silences and before effects; the effects skill's `studio`
look adds the sharpening and grade. Loudness is set at the very end by reel-export.

Phone voices are usually bright already: never boost above 3 kHz, and de-ess both before and after the
compressor (compression brings the "s" sounds back up). Checked on a phone recording: sibilant spikes went
from +10 dB over the voice body to 0 dB, and the hiss between words dropped by about 9 dB.
"""
import argparse, os, subprocess

DEESS = ('adynamicequalizer=dfrequency={df}:dqfactor={dq}:tfrequency=6500:tqfactor=0.7:tftype=highshelf:'
         'attack=1:release={rel}:ratio={r}:range={rg}:auto=on')
VOICE = {
    'studio': ['highpass=f=80', 'anlmdn=s=2.5:p=0.002:r=0.006:m=15',
               DEESS.format(df=6500, dq=1.2, rel=50, r=6, rg=18),
               'highshelf=f=8000:g=-4', 'equalizer=f=4500:t=q:w=1.4:g=-2', 'equalizer=f=2700:t=q:w=1.2:g=1.5',
               'lowpass=f=14000', 'equalizer=f=170:t=q:w=1:g=1.5',
               'acompressor=threshold=-24dB:ratio=2:attack=15:release=200:makeup=2',
               DEESS.format(df=7000, dq=1.5, rel=40, r=5, rg=12),
               'alimiter=limit=0.89:level=false'],
    'light': ['highpass=f=80', 'anlmdn=s=2.5:p=0.002:r=0.006:m=15', DEESS.format(df=6500, dq=1.2, rel=50, r=6, rg=18),
              'alimiter=limit=0.89:level=false'],
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('video'); ap.add_argument('--voice', default='studio', choices=['studio', 'light', 'off'])
    ap.add_argument('--denoise', type=float, default=1.0); ap.add_argument('--out')
    a = ap.parse_args()
    src = os.path.abspath(a.video); out = os.path.abspath(a.out or os.path.splitext(src)[0] + '_clean.mp4')
    d = a.denoise
    cmd = ['ffmpeg', '-v', 'error', '-stats', '-y', '-i', src]
    vf = f'hqdn3d={1.6 * d:.2f}:{1.2 * d:.2f}:{3.5 * d:.2f}:{2.6 * d:.2f},format=yuv420p' if d > 0 else 'format=yuv420p'
    cmd += ['-vf', vf, '-c:v', 'libx264', '-preset', 'medium', '-crf', '16']
    if a.voice != 'off': cmd += ['-af', ','.join(VOICE[a.voice])]
    cmd += ['-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-movflags', '+faststart', out]
    subprocess.run(cmd, check=True)
    print('Done:', out)


if __name__ == '__main__':
    main()
