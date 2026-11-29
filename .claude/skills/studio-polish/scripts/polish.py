#!/usr/bin/env python3
"""Studio clean-up for a phone talking video: clearer voice, cleaner picture.

usage: python3 polish.py <video> [--voice studio|light|off] [--denoise 1.0] [--out <file>]

  --voice studio   rumble cut, light noise reduction, less boxiness, more presence and air, gentle de-ess,
                   compression and a peak limiter (default)
  --voice light    rumble cut, noise reduction and the limiter only
  --denoise 1.0    picture noise and compression-block clean-up strength (0 = off, 2 = strong)

Writes <video>_clean.mp4. Run it after cut-silences and before effects; the effects skill's `studio`
look adds the sharpening and grade. Loudness is set at the very end by reel-export.
"""
import argparse, os, subprocess

VOICE = {
    'studio': ['highpass=f=75', 'afftdn=nr=8:nf=-55:tn=1', 'equalizer=f=250:t=q:w=1.2:g=-2.5', 'equalizer=f=3200:t=q:w=1.0:g=2.5',
               'highshelf=f=9000:g=1.5', 'deesser=i=0.25', 'acompressor=threshold=-20dB:ratio=2.5:attack=8:release=140:makeup=1',
               'alimiter=limit=0.89:level=false'],
    'light': ['highpass=f=75', 'afftdn=nr=8:nf=-55:tn=1', 'alimiter=limit=0.89:level=false'],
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
