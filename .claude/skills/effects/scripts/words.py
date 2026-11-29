#!/usr/bin/env python3
"""Find every word said in a video and when, so captions and effects land on time.

usage: python3 scripts/words.py <video>   ->  saves <video>.words.json next to the video

Local change for this repo: hands off to the offline transcriber in ../../transcribe
(Parakeet + Silero VAD via sherpa-onnx), because the Whisper models this script used to
download are not reachable from this environment. Same output format: [{"w","s","e"}].
"""
import os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
TX = os.path.normpath(os.path.join(HERE, "..", "..", "transcribe"))
PY = os.path.join(TX, ".venv", "bin", "python")
if len(sys.argv) < 2: print(__doc__); sys.exit(1)
if not os.path.exists(PY): subprocess.run(["bash", os.path.join(TX, "scripts", "setup.sh")], check=True)
sys.exit(subprocess.run([PY, os.path.join(TX, "scripts", "transcribe.py")] + sys.argv[1:]).returncode)
