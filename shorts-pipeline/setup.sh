#!/usr/bin/env bash
# Installs the local TTS engine and downloads the "kerstin" voice (CC0).
set -euo pipefail
cd "$(dirname "$0")"

python3 -m pip install --quiet piper-tts pillow requests

if [ ! -f voices/kerstin/de-kerstin-low.onnx ]; then
  mkdir -p voices/kerstin
  curl -sL https://github.com/rhasspy/piper/releases/download/v0.0.2/voice-de-kerstin-low.tar.gz \
    | tar xz -C voices/kerstin
fi

command -v ffmpeg >/dev/null || { echo "ffmpeg fehlt (apt-get install -y ffmpeg)"; exit 1; }
echo "Setup fertig."
