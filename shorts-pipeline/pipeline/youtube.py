"""YouTube upload and statistics via the official YouTube Data API v3.

Needs three environment variables (from a Google Cloud OAuth client that the
channel owner authorised once, see SETUP.md):
  YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN

Only videos whose status.json says "freigegeben" are ever uploaded.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import requests

TOKEN_URL = "https://oauth2.googleapis.com/token"
UPLOAD_URL = "https://www.googleapis.com/upload/youtube/v3/videos"
API = "https://www.googleapis.com/youtube/v3"


def access_token() -> str:
    missing = [k for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN")
               if not os.environ.get(k)]
    if missing:
        raise SystemExit(f"YouTube-Zugang fehlt: {', '.join(missing)} (siehe SETUP.md)")
    r = requests.post(TOKEN_URL, data={
        "client_id": os.environ["YT_CLIENT_ID"],
        "client_secret": os.environ["YT_CLIENT_SECRET"],
        "refresh_token": os.environ["YT_REFRESH_TOKEN"],
        "grant_type": "refresh_token",
    }, timeout=30)
    r.raise_for_status()
    return r.json()["access_token"]


def upload(out_dir: Path, cfg: dict) -> str:
    status_file = out_dir / "status.json"
    status = json.loads(status_file.read_text())
    if status.get("status") != "freigegeben":
        raise SystemExit(f"{out_dir.name}: nicht freigegeben – Upload abgebrochen.")

    meta = json.loads((out_dir / "metadata.json").read_text(encoding="utf-8"))
    yt = cfg["upload"]["youtube"]
    body = {
        "snippet": {
            "title": meta["title"],
            "description": meta["description"],
            "tags": meta["tags"],
            "categoryId": yt["category_id"],
            "defaultLanguage": cfg["language"],
            "defaultAudioLanguage": cfg["language"],
        },
        "status": {
            "privacyStatus": yt["privacy_status"],
            "selfDeclaredMadeForKids": yt["made_for_kids"],
            "containsSyntheticMedia": yt["contains_synthetic_media"],
        },
    }
    token = access_token()
    video = out_dir / "video.mp4"
    init = requests.post(
        UPLOAD_URL,
        params={"uploadType": "resumable", "part": "snippet,status"},
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json; charset=UTF-8",
            "X-Upload-Content-Type": "video/mp4",
            "X-Upload-Content-Length": str(video.stat().st_size),
        },
        data=json.dumps(body),
        timeout=60,
    )
    init.raise_for_status()
    with video.open("rb") as fh:
        put = requests.put(init.headers["Location"], data=fh,
                           headers={"Authorization": f"Bearer {token}",
                                    "Content-Type": "video/mp4"},
                           timeout=600)
    put.raise_for_status()
    vid = put.json()["id"]
    status.update({"status": "hochgeladen", "youtube_id": vid})
    status_file.write_text(json.dumps(status, indent=2))
    return vid


def stats(video_ids: list[str]) -> dict[str, dict]:
    token = access_token()
    out: dict[str, dict] = {}
    for i in range(0, len(video_ids), 50):
        r = requests.get(f"{API}/videos", params={
            "part": "statistics", "id": ",".join(video_ids[i:i + 50])},
            headers={"Authorization": f"Bearer {token}"}, timeout=30)
        r.raise_for_status()
        for item in r.json().get("items", []):
            out[item["id"]] = {k: int(v) for k, v in item["statistics"].items()}
    return out
