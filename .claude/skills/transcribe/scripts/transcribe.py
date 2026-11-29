#!/usr/bin/env python3
"""Turn speech in a video into timed words, offline.

usage: python transcribe.py <video> [--out <words.json>] [--lang en]

Writes, next to the video:
  <video>.words.json   [{"w": "Hello", "s": 0.21, "e": 0.48}, ...]  (the format the captions and effects skills read)
  <video>.srt          plain subtitles, one short line at a time
  <video>.txt          the transcript as text
  <video>.speech.json  [[start, end], ...] stretches where someone is talking (used by cut-silences)

Speech model: NVIDIA Parakeet TDT 0.6B (English, punctuation and capitals included), run with sherpa-onnx.
Voice detection: Silero VAD. Both are downloaded once by setup.sh into ~/.cache/video-skills/models.
"""
import argparse, json, os, subprocess, sys

import numpy as np
import sherpa_onnx

MODELS = os.environ.get('VIDEO_SKILLS_MODELS', os.path.expanduser('~/.cache/video-skills/models'))
PARAKEET = os.path.join(MODELS, 'sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8')
VAD = os.path.join(MODELS, 'silero_vad.onnx')
SR = 16000


def load_audio(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-vn', '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def speech_segments(audio):
    cfg = sherpa_onnx.VadModelConfig()
    cfg.silero_vad.model = VAD
    cfg.silero_vad.threshold = 0.45
    cfg.silero_vad.min_silence_duration = 0.25
    cfg.silero_vad.min_speech_duration = 0.12
    cfg.silero_vad.max_speech_duration = 25
    cfg.sample_rate = SR
    vad = sherpa_onnx.VoiceActivityDetector(cfg, buffer_size_in_seconds=max(60, len(audio) / SR + 5))
    win = cfg.silero_vad.window_size
    segs = []
    def drain():
        while not vad.empty():
            s = vad.front; segs.append((s.start / SR, (s.start + len(s.samples)) / SR)); vad.pop()
    for i in range(0, len(audio), win):
        vad.accept_waveform(audio[i:i + win]); drain()
    vad.flush(); drain()
    return segs


def recognizer():
    p = lambda f: os.path.join(PARAKEET, f)
    return sherpa_onnx.OfflineRecognizer.from_transducer(
        encoder=p('encoder.int8.onnx'), decoder=p('decoder.int8.onnx'), joiner=p('joiner.int8.onnx'),
        tokens=p('tokens.txt'), num_threads=os.cpu_count() or 4, sample_rate=SR, feature_dim=80,
        decoding_method='greedy_search', model_type='nemo_transducer')


def words_from(result, t0, t1):
    """Join sentencepiece tokens into words. A token that starts with a space or '▁' begins a new word."""
    toks, ts = list(result.tokens), list(result.timestamps)
    durs = list(getattr(result, 'durations', []) or [])
    words = []
    for i, (tok, t) in enumerate(zip(toks, ts)):
        start = t0 + t
        end = start + (durs[i] if i < len(durs) and durs[i] > 0 else 0.08)
        new = tok.startswith((' ', '▁')) or not words
        piece = tok.replace('▁', ' ').strip()
        if not piece: continue
        if new: words.append({'w': piece, 's': start, 'e': end})
        else: words[-1]['w'] += piece; words[-1]['e'] = end
    for j, w in enumerate(words):  # a word lasts until the next one starts (capped), never past the speech segment
        nxt = words[j + 1]['s'] if j + 1 < len(words) else t1
        w['e'] = round(min(max(w['e'], w['s'] + 0.12), nxt, w['s'] + 1.2, t1), 2)
        w['s'] = round(w['s'], 2)
    return words


def srt_time(t):
    ms = int(round(t * 1000)); h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000)
    return f'{h:02}:{m:02}:{s:02},{ms:03}'


def srt_lines(words, max_chars=22, max_gap=0.5):
    lines, cur = [], []
    for w in words:
        text = ' '.join(x['w'] for x in cur + [w])
        if cur and (len(text) > max_chars or w['s'] - cur[-1]['e'] > max_gap): lines.append(cur); cur = []
        cur.append(w)
        if w['w'][-1:] in '.?!,': lines.append(cur); cur = []
    if cur: lines.append(cur)
    return lines


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('video'); ap.add_argument('--out')
    a = ap.parse_args()
    for f in (VAD, os.path.join(PARAKEET, 'encoder.int8.onnx')):
        if not os.path.exists(f): sys.exit(f'Missing model {f}. Run: bash {os.path.dirname(os.path.abspath(__file__))}/setup.sh')
    src = os.path.abspath(a.video); base = os.path.splitext(src)[0]
    audio = load_audio(src)
    segs = speech_segments(audio)
    rec = recognizer(); words = []
    for t0, t1 in segs:
        pad0, pad1 = max(0.0, t0 - 0.15), min(len(audio) / SR, t1 + 0.15)
        s = rec.create_stream(); s.accept_waveform(SR, audio[int(pad0 * SR):int(pad1 * SR)])
        rec.decode_stream(s); words += words_from(s.result, pad0, pad1)
    out = a.out or base + '.words.json'
    with open(out, 'w') as f: f.write('[' + ',\n '.join(json.dumps(w, ensure_ascii=False) for w in words) + ']\n')
    with open(base + '.speech.json', 'w') as f: json.dump([[round(x, 2), round(y, 2)] for x, y in segs], f)
    with open(base + '.txt', 'w') as f: f.write(' '.join(w['w'] for w in words) + '\n')
    with open(base + '.srt', 'w') as f:
        for i, ln in enumerate(srt_lines(words), 1):
            f.write(f"{i}\n{srt_time(ln[0]['s'])} --> {srt_time(ln[-1]['e'])}\n{' '.join(w['w'] for w in ln)}\n\n")
    for w in words: print(f"{w['s']:7.2f}  {w['w']}")
    print(f'\nSaved {len(words)} words to {out} (plus .srt, .txt and .speech.json)')


if __name__ == '__main__':
    main()
