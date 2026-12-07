"""Checks a script against our own rules before anything is rendered.

A script that fails here is never rendered or uploaded.
"""
from __future__ import annotations

import re


def check_script(script: dict, cfg: dict) -> list[str]:
    """Return a list of problems. Empty list = OK."""
    problems: list[str] = []
    comp = cfg["compliance"]

    for key in ("id", "title", "segments", "sources", "description"):
        if not script.get(key):
            problems.append(f"Feld fehlt: {key}")

    sources = script.get("sources", [])
    if len(sources) < comp["min_sources"]:
        problems.append(
            f"Zu wenige Quellen ({len(sources)}), mindestens {comp['min_sources']} nötig."
        )
    for s in sources:
        if not re.match(r"^https?://", s.get("url", "")):
            problems.append(f"Quelle ohne gültige URL: {s}")

    every_text = " ".join(
        [script.get("title", ""), script.get("description", "")]
        + [seg.get("text", "") for seg in script.get("segments", [])]
    ).lower()
    for word in comp["blocked_topics"]:
        # whole word, plus simple German plural/genitive endings
        if re.search(rf"\b{re.escape(word.lower())}(e|en|n|s|es)?\b", every_text):
            problems.append(f"Gesperrtes Thema/Wort gefunden: '{word}'")

    words = len(every_text.split())
    if words > 190:
        problems.append(f"Skript zu lang ({words} Wörter) – passt nicht in 59 s.")

    if not script.get("fact_check"):
        problems.append("Kein fact_check-Feld: jede Aussage muss einer Quelle zugeordnet sein.")

    return problems


def check_video(duration: float, cfg: dict) -> list[str]:
    problems = []
    if duration > cfg["video"]["max_seconds"]:
        problems.append(
            f"Video ist {duration:.1f} s lang, erlaubt sind {cfg['video']['max_seconds']} s."
        )
    return problems
