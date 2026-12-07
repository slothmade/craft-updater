"""Builds one short: script JSON -> voice -> frames -> MP4 + metadata + review sheet."""
from __future__ import annotations

import json
import re
import subprocess
import wave
from pathlib import Path

from .compliance import check_script, check_video
from .tts import synthesize
from .visuals import Renderer

ROOT = Path(__file__).resolve().parent.parent


def load_config() -> dict:
    return json.loads((ROOT / "config.json").read_text(encoding="utf-8"))


def caption_chunks(text: str, start: float, dur: float, max_words: int = 4):
    """Split a sentence into short caption chunks, timed by character count."""
    words = text.split()
    chunks = [" ".join(words[i:i + max_words]) for i in range(0, len(words), max_words)]
    total = sum(len(c) for c in chunks) or 1
    t, out = start, []
    for c in chunks:
        d = dur * len(c) / total
        out.append((t, t + d, c))
        t += d
    return out


def concat_wavs(parts: list[Path], pause: float, out: Path) -> None:
    with wave.open(str(parts[0]), "rb") as w:
        params = w.getparams()
    silence = b"\x00" * int(params.framerate * pause) * params.sampwidth * params.nchannels
    with wave.open(str(out), "wb") as o:
        o.setparams(params)
        for i, p in enumerate(parts):
            with wave.open(str(p), "rb") as w:
                o.writeframes(w.readframes(w.getnframes()))
            if i < len(parts) - 1:
                o.writeframes(silence)


def mouth_envelope(wav_path: Path, fps: int, n_frames: int) -> list[float]:
    """Loudness per video frame (0..1) – drives the mascot's mouth."""
    import numpy as np
    with wave.open(str(wav_path), "rb") as w:
        rate = w.getframerate()
        data = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32)
    hop = rate / fps
    env = []
    for i in range(n_frames):
        chunk = data[int(i * hop):int((i + 1) * hop)]
        env.append(float(np.sqrt(np.mean(chunk ** 2))) if len(chunk) else 0.0)
    peak = max(np.percentile(env, 95), 1.0) if env else 1.0
    return [min(1.0, e / peak) for e in env]


def build(script_path: Path) -> Path:
    cfg = load_config()
    script = json.loads(script_path.read_text(encoding="utf-8"))

    problems = check_script(script, cfg)
    if problems:
        raise SystemExit("Skript abgelehnt:\n  - " + "\n  - ".join(problems))

    out_dir = ROOT / "output" / script["id"]
    tmp = out_dir / "_tmp"
    tmp.mkdir(parents=True, exist_ok=True)

    # 1) voice, segment by segment
    pause = cfg["voice"]["pause_between_segments"]
    timeline, wavs, t = [], [], 0.0
    for i, seg in enumerate(script["segments"]):
        wav = tmp / f"seg{i:02d}.wav"
        dur = synthesize(seg["text"], wav, cfg["voice"])
        timeline.append((t, dur, seg))
        wavs.append(wav)
        t += dur + pause
    total = t - pause + 0.6  # small tail
    voice = tmp / "voice.wav"
    concat_wavs(wavs, pause, voice)

    problems = check_video(total, cfg)
    if problems:
        raise SystemExit("Video abgelehnt:\n  - " + "\n  - ".join(problems))

    captions = []
    for start, dur, seg in timeline:
        captions += caption_chunks(seg["text"], start, dur)

    # 2) frames piped straight into ffmpeg
    v = cfg["video"]
    r = Renderer(v)
    video = out_dir / "video.mp4"
    ff = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error",
         "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{v['width']}x{v['height']}",
         "-r", str(v["fps"]), "-i", "-",
         "-i", str(voice),
         "-af", (cfg["voice"].get("audio_filter", "") + "," if cfg["voice"].get("audio_filter") else "")
         + "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000,apad",
         "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart",
         str(video)],
        stdin=subprocess.PIPE,
    )
    n_frames = int(total * v["fps"])
    mouth = mouth_envelope(voice, v["fps"], n_frames)
    for f in range(n_frames):
        ft = f / v["fps"]
        idx = 0
        for j, (start, _, _) in enumerate(timeline):
            if ft >= start:
                idx = j
        start, dur, seg = timeline[idx]
        cap = next((c for a, b, c in captions if a <= ft < b), "")
        img = r.frame(ft, total, seg, ft - start, dur + pause, cap,
                      is_last=idx == len(timeline) - 1, mouth=mouth[f])
        ff.stdin.write(img.tobytes())
    ff.stdin.close()
    if ff.wait() != 0:
        raise SystemExit("ffmpeg ist fehlgeschlagen.")

    # 3) thumbnail-ish preview frame and metadata
    r.frame(timeline[0][1] * 0.8, total, timeline[0][2], timeline[0][1] * 0.8,
            timeline[0][1], "", False).save(out_dir / "preview.png")

    meta = make_metadata(script, cfg)
    meta["duration_seconds"] = round(total, 1)
    (out_dir / "metadata.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2),
                                           encoding="utf-8")
    (out_dir / "status.json").write_text(json.dumps({"status": "wartet_auf_freigabe"}),
                                         encoding="utf-8")
    (out_dir / "REVIEW.md").write_text(review_sheet(script, meta), encoding="utf-8")
    for p in tmp.iterdir():
        p.unlink()
    tmp.rmdir()
    return out_dir


def make_metadata(script: dict, cfg: dict) -> dict:
    src = "\n".join(f"• {s['title']}: {s['url']}" for s in script["sources"])
    tags = " ".join(f"#{h.lstrip('#')}" for h in script.get("hashtags", []))
    description = (
        f"{script['description']}\n\n"
        f"Quellen:\n{src}\n\n"
        "Hinweis: Sprecherstimme und Grafiken sind KI-generiert. "
        "Recherche und Fakten wurden anhand der Quellen geprüft.\n\n"
        f"{tags} #Shorts"
    )
    return {
        "title": script["title"][:100],
        "description": description[:4900],
        "tags": [h.lstrip("#") for h in script.get("hashtags", [])],
        "contains_synthetic_media": True,
        "sources": script["sources"],
    }


def review_sheet(script: dict, meta: dict) -> str:
    facts = "\n".join(f"- [ ] {f['claim']}  → {f['source']}" for f in script["fact_check"])
    return f"""# Freigabe: {meta['title']}

Dauer: {meta['duration_seconds']} s · Datei: `video.mp4`

## Bitte prüfen (ca. 2 Minuten)
- [ ] Video angesehen, Stimme verständlich, nichts Seltsames
- [ ] Jede Aussage stimmt (Liste unten, Quellen anklicken)
- [ ] Keine echten Personen, Marken oder Logos zu sehen
- [ ] KI-Hinweis ist oben im Bild sichtbar

## Aussagen und Quellen
{facts}

## Freigeben
`python3 make_short.py approve {script['id']}`
"""


def slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
