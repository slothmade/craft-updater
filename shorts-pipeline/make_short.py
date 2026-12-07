#!/usr/bin/env python3
"""Command line for the shorts pipeline.

  python3 make_short.py build scripts/din-a4.json   # render one short
  python3 make_short.py build-all                    # render every new script
  python3 make_short.py approve din-a4               # human approval
  python3 make_short.py upload                       # upload approved shorts (YouTube)
  python3 make_short.py stats                        # fetch views, score series
  python3 make_short.py next                         # which topic comes next
  python3 make_short.py list                         # status overview
"""
from __future__ import annotations

import json
import random
import sys
from datetime import date
from pathlib import Path

from pipeline.build import ROOT, build, load_config

OUT = ROOT / "output"
TOPICS = ROOT / "topics.json"


def status_of(d: Path) -> dict:
    f = d / "status.json"
    return json.loads(f.read_text()) if f.exists() else {"status": "unbekannt"}


def set_status(d: Path, **kw) -> None:
    s = status_of(d)
    s.update(kw)
    (d / "status.json").write_text(json.dumps(s, indent=2, ensure_ascii=False))


def cmd_build(path: str) -> None:
    out = build(Path(path))
    print(f"Fertig: {out}/video.mp4  → zur Freigabe: {out}/REVIEW.md")


def cmd_build_all() -> None:
    for p in sorted((ROOT / "scripts").glob("*.json")):
        sid = json.loads(p.read_text(encoding="utf-8"))["id"]
        if (OUT / sid / "video.mp4").exists():
            continue
        cmd_build(str(p))


def cmd_approve(sid: str) -> None:
    d = OUT / sid
    if not (d / "video.mp4").exists():
        raise SystemExit(f"Kein Video für {sid}")
    set_status(d, status="freigegeben", approved_on=str(date.today()))
    print(f"{sid} freigegeben.")


def cmd_upload() -> None:
    cfg = load_config()
    if not cfg["upload"]["youtube"]["enabled"]:
        raise SystemExit("Upload ist in config.json deaktiviert (upload.youtube.enabled).")
    from pipeline.youtube import upload
    today = str(date.today())
    done_today = sum(1 for d in OUT.iterdir()
                     if status_of(d).get("uploaded_on") == today)
    budget = cfg["upload"]["max_uploads_per_day"] - done_today
    for d in sorted(OUT.iterdir()):
        if budget <= 0:
            break
        if status_of(d).get("status") == "freigegeben":
            vid = upload(d, cfg)
            set_status(d, uploaded_on=today)
            print(f"Hochgeladen: {d.name} → https://youtube.com/shorts/{vid}")
            budget -= 1


def series_of(topic_id: str, topics: dict) -> str | None:
    for s in topics["series"]:
        if any(t["id"] == topic_id for t in s["topics"]):
            return s["name"]
    return None


def cmd_stats() -> None:
    from pipeline.youtube import stats
    topics = json.loads(TOPICS.read_text(encoding="utf-8"))
    ids = {status_of(d)["youtube_id"]: d for d in OUT.iterdir()
           if status_of(d).get("youtube_id")}
    if not ids:
        print("Noch keine hochgeladenen Videos.")
        return
    numbers = stats(list(ids))
    per_series: dict[str, list[int]] = {}
    for vid, d in ids.items():
        st = numbers.get(vid, {})
        set_status(d, stats=st)
        s = series_of(d.name, topics)
        if s:
            per_series.setdefault(s, []).append(st.get("viewCount", 0))
    for s in topics["series"]:
        views = per_series.get(s["name"])
        if views:
            s["avg_views"] = round(sum(views) / len(views))
            s["videos"] = len(views)
    # pause series that clearly underperform after a fair number of tries
    scored = [s for s in topics["series"] if s.get("videos", 0) >= 3]
    if len(scored) >= 2:
        best = max(s["avg_views"] for s in scored)
        for s in scored:
            if s["avg_views"] < best * 0.2:
                s["status"] = "pausiert"
    TOPICS.write_text(json.dumps(topics, indent=2, ensure_ascii=False), encoding="utf-8")
    for s in topics["series"]:
        print(f"{s['name']:<22} {s['status']:<9} Ø Aufrufe: {s.get('avg_views', '-')}")


def cmd_next() -> None:
    """Pick the next topic: mostly from the best series, sometimes something new."""
    topics = json.loads(TOPICS.read_text(encoding="utf-8"))
    open_series = [s for s in topics["series"] if s["status"] == "aktiv"
                   and any(not t["done"] for t in s["topics"])]
    if not open_series:
        print("Keine offenen Themen – neue Serie oder Themen in topics.json ergänzen.")
        return
    if random.random() < 0.3 or not any("avg_views" in s for s in open_series):
        s = random.choice(open_series)          # explore
    else:
        s = max(open_series, key=lambda x: x.get("avg_views", 0))  # exploit
    t = next(t for t in s["topics"] if not t["done"])
    print(json.dumps({"series": s["name"], **t}, ensure_ascii=False))


def cmd_list() -> None:
    if not OUT.exists():
        return
    for d in sorted(OUT.iterdir()):
        s = status_of(d)
        views = s.get("stats", {}).get("viewCount", "")
        print(f"{d.name:<20} {s.get('status', ''):<22} {views}")


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        sys.exit(0)
    cmd, rest = args[0], args[1:]
    {
        "build": lambda: cmd_build(rest[0]),
        "build-all": cmd_build_all,
        "approve": lambda: cmd_approve(rest[0]),
        "upload": cmd_upload,
        "stats": cmd_stats,
        "next": cmd_next,
        "list": cmd_list,
    }.get(cmd, lambda: print(__doc__))()
