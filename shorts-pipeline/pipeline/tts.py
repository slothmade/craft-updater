"""Text-to-speech: turns each segment of a script into a WAV file.

Providers:
  piper       – local, free, runs offline (voice "kerstin", CC0 licence).
  google      – Google Cloud TTS, very natural "Chirp 3 HD" voices,
                1 million characters/month free. Needs an API key.
  elevenlabs  – paid, much better quality; use a voice made with Voice Design
                so it is unique to this channel. Needs ELEVENLABS_API_KEY.
"""
from __future__ import annotations

import os
import subprocess
import sys
import wave
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent


def wav_duration(path: Path) -> float:
    with wave.open(str(path), "rb") as w:
        return w.getnframes() / float(w.getframerate())


def _piper(text: str, out: Path, cfg: dict) -> None:
    model = ROOT / cfg["piper_model"]
    if not model.exists():
        raise FileNotFoundError(
            f"Stimme fehlt: {model}. Erst ./setup.sh ausführen."
        )
    cmd = [
        sys.executable, "-m", "piper",
        "-m", str(model),
        "-f", str(out),
        "--length-scale", str(cfg.get("piper_length_scale", 1.0)),
        "--noise-scale", str(cfg.get("piper_noise_scale", 0.667)),
        "--noise-w-scale", str(cfg.get("piper_noise_w", 0.8)),
    ]
    subprocess.run(cmd, input=text.encode("utf-8"), check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def _elevenlabs(text: str, out: Path, cfg: dict) -> None:
    key = os.environ.get("ELEVENLABS_API_KEY")
    voice = cfg.get("elevenlabs_voice_id")
    if not key or not voice:
        raise RuntimeError("ELEVENLABS_API_KEY oder elevenlabs_voice_id fehlt.")
    r = requests.post(
        f"https://api.elevenlabs.io/v1/text-to-speech/{voice}",
        params={"output_format": "pcm_24000"},
        headers={"xi-api-key": key, "Content-Type": "application/json"},
        json={"text": text, "model_id": cfg.get("elevenlabs_model",
                                                "eleven_multilingual_v2")},
        timeout=120,
    )
    r.raise_for_status()
    with wave.open(str(out), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(24000)
        w.writeframes(r.content)


def _google(text: str, out: Path, cfg: dict) -> None:
    """Google Cloud Text-to-Speech (Chirp 3 HD voices). Needs GOOGLE_TTS_API_KEY
    (or a network secret for texttospeech.googleapis.com)."""
    import base64
    key = os.environ.get("GOOGLE_TTS_API_KEY", "set-by-proxy")
    voice = cfg.get("google_voice", "de-DE-Chirp3-HD-Charon")
    r = requests.post(
        "https://texttospeech.googleapis.com/v1/text:synthesize",
        headers={"x-goog-api-key": key},
        json={
            "input": {"text": text},
            "voice": {"languageCode": "-".join(voice.split("-")[:2]), "name": voice},
            "audioConfig": {"audioEncoding": "LINEAR16", "sampleRateHertz": 24000,
                            "speakingRate": cfg.get("google_speaking_rate", 1.0)},
        },
        timeout=120,
    )
    r.raise_for_status()
    out.write_bytes(base64.b64decode(r.json()["audioContent"]))  # WAV incl. header


def synthesize(text: str, out: Path, cfg: dict) -> float:
    """Write speech for `text` to `out` and return its length in seconds."""
    provider = cfg.get("provider", "piper")
    if provider == "elevenlabs":
        _elevenlabs(text, out, cfg)
    elif provider == "google":
        _google(text, out, cfg)
    else:
        _piper(text, out, cfg)
    return wav_duration(out)
