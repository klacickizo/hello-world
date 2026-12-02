#!/usr/bin/env bash
# One-time setup for the video skills in this repo (transcribe, cut-silences, captions, effects, reel-export).
# Safe to run again: it skips what is already in place and prints READY at the end.
set -e
SK="$(cd "$(dirname "$0")/../.." && pwd)"
MODELS="${VIDEO_SKILLS_MODELS:-$HOME/.cache/video-skills/models}"
REL=https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models
PARAKEET=sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8

command -v ffmpeg >/dev/null && command -v ffprobe >/dev/null || { echo "NEED_FFMPEG"; exit 1; }

# MediaPipe (effects) needs EGL on Linux
if [ "$(uname)" = Linux ] && ! ldconfig -p 2>/dev/null | grep -q libEGL.so.1; then
  if [ "$(id -u)" = 0 ]; then (apt-get install -y -q libegl1 libgles2 >/dev/null 2>&1 || (apt-get update -q >/dev/null 2>&1 && apt-get install -y -q libegl1 libgles2 >/dev/null)); fi
fi

# Speech models (from GitHub releases: no Hugging Face access needed)
mkdir -p "$MODELS"
[ -f "$MODELS/silero_vad.onnx" ] || curl -fsSL -o "$MODELS/silero_vad.onnx" "$REL/silero_vad.onnx"
[ -f "$MODELS/$PARAKEET/encoder.int8.onnx" ] || curl -fsSL "$REL/$PARAKEET.tar.bz2" | tar xj -C "$MODELS"

# Transcriber
T="$SK/transcribe"
if ! "$T/.venv/bin/python" -c "import sherpa_onnx, numpy" 2>/dev/null; then
  python3 -m venv "$T/.venv"
  "$T/.venv/bin/pip" install -q --upgrade pip
  "$T/.venv/bin/pip" install -q sherpa-onnx numpy
fi

# AI voiceover (Kokoro, from GitHub releases)
KREL=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
mkdir -p "$MODELS/kokoro"
for f in kokoro-v1.0.onnx voices-v1.0.bin; do [ -f "$MODELS/kokoro/$f" ] || curl -fsSL -o "$MODELS/kokoro/$f" "$KREL/$f"; done
V="$SK/voiceover"
if ! "$V/.venv/bin/python" -c "import kokoro_onnx, soundfile" 2>/dev/null; then
  python3 -m venv "$V/.venv"
  "$V/.venv/bin/pip" install -q --upgrade pip
  "$V/.venv/bin/pip" install -q kokoro-onnx soundfile
fi

# Effects (51 talking-head effects)
bash "$SK/effects/scripts/setup.sh" >/dev/null

# Captions (7 animated styles): puppeteer-core drives the Chromium already on the machine
if [ ! -d "$SK/captions/node_modules/puppeteer-core" ]; then (cd "$SK/captions" && npm install --silent >/dev/null); fi

echo READY
