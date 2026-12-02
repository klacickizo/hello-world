#!/usr/bin/env python3
"""Make an AI voiceover from a script, offline (Kokoro 82M, Apache-2.0).

usage: .venv/bin/python scripts/vo.py <script.txt> <out.wav> [--voice am_michael] [--speed 1.0] [--lang en-us] [--gap 0.18]

The script is plain text, one line per beat. Each line is spoken in turn with --gap seconds of silence
between lines (a blank line adds a longer 0.45 s breath). Write words the way they should be said:
"G-B-P", "Nee-bo", "five hundred thousand naira".
Male voices: am_michael, am_fenrir, am_puck, am_echo, am_eric, am_liam, am_onyx, bm_george, bm_lewis, bm_daniel, bm_fable.
Female voices: af_heart, af_bella, af_nicole, af_sarah, bf_emma, bf_isabella.
Output: 48 kHz mono WAV. Run the transcribe skill on it for word timings.
"""
import argparse, os, subprocess, tempfile

import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro

MODELS = os.environ.get('VIDEO_SKILLS_MODELS', os.path.expanduser('~/.cache/video-skills/models'))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('script'); ap.add_argument('out')
    ap.add_argument('--voice', default='am_michael'); ap.add_argument('--speed', type=float, default=1.0)
    ap.add_argument('--lang', default='en-us'); ap.add_argument('--gap', type=float, default=0.18)
    a = ap.parse_args()
    k = Kokoro(os.path.join(MODELS, 'kokoro', 'kokoro-v1.0.onnx'), os.path.join(MODELS, 'kokoro', 'voices-v1.0.bin'))
    parts, sr = [], 24000
    for line in open(a.script).read().splitlines():
        if not line.strip():
            parts.append(np.zeros(int(0.45 * sr), np.float32)); continue
        samples, sr = k.create(line.strip(), voice=a.voice, speed=a.speed, lang=a.lang)
        parts += [samples.astype(np.float32), np.zeros(int(a.gap * sr), np.float32)]
    audio = np.concatenate(parts)
    with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as t: tmp = t.name
    sf.write(tmp, audio, sr)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', tmp, '-ar', '48000', '-ac', '1', a.out], check=True)
    os.unlink(tmp)
    print(f'Done: {a.out} ({len(audio) / sr:.1f}s, voice {a.voice})')


if __name__ == '__main__':
    main()
