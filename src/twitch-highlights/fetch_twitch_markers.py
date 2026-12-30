#!/usr/bin/env python3
"""Fetch Twitch Stream Markers (and recent VOD IDs) via the Twitch Helix API.

Stdlib-only helper. Requires two environment variables (or CLI flags):
  - TWITCH_CLIENT_ID
  - TWITCH_ACCESS_TOKEN  (User Access Token with `user:read:broadcast` scope)

Examples:
  python fetch_twitch_markers.py --channel my_twitch_login --list-vods
  python fetch_twitch_markers.py --video-id 2345678901 --output markers.json
  python fetch_twitch_markers.py --channel my_twitch_login --output markers.json
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Optional

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from common import format_timestamp  # noqa: E402

HELIX_BASE = "https://api.twitch.tv/helix"


def _helix_get(endpoint: str, params: dict[str, Any], client_id: str, access_token: str) -> dict[str, Any]:
    clean_params = {k: str(v) for k, v in params.items() if v is not None and v != ""}
    query = urllib.parse.urlencode(clean_params)
    url = f"{HELIX_BASE}/{endpoint.lstrip('/')}?{query}" if query else f"{HELIX_BASE}/{endpoint.lstrip('/')}"
    req = urllib.request.Request(
        url,
        headers={
            "Client-Id": client_id,
            "Authorization": f"Bearer {access_token}",
            "Accept": "application/json",
        },
        method="GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Twitch Helix API error {exc.code} on {endpoint}: {body}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Network error calling Twitch Helix API: {exc}") from exc


def fetch_user_id(channel_login: str, client_id: str, access_token: str) -> tuple[str, str]:
    payload = _helix_get("users", {"login": channel_login.strip().lower()}, client_id, access_token)
    users = payload.get("data") or []
    if not users:
        raise RuntimeError(f"Twitch user not found: {channel_login!r}")
    return str(users[0]["id"]), str(users[0].get("display_name") or channel_login)


def fetch_recent_vods(user_id: str, client_id: str, access_token: str, first: int = 10) -> list[dict[str, Any]]:
    payload = _helix_get(
        "videos",
        {"user_id": user_id, "type": "archive", "first": max(1, min(100, first))},
        client_id,
        access_token,
    )
    return list(payload.get("data") or [])


def normalize_helix_markers(payload: dict[str, Any]) -> list[dict[str, Any]]:
    """Flatten Twitch Helix /streams/markers response into a sorted marker list."""
    normalized: list[dict[str, Any]] = []
    for user_block in payload.get("data") or []:
        if not isinstance(user_block, dict):
            continue
        user_name = str(user_block.get("user_name") or user_block.get("user_login") or "")
        for video in user_block.get("videos") or []:
            if not isinstance(video, dict):
                continue
            vid_id = str(video.get("video_id") or "")
            for m in video.get("markers") or []:
                if not isinstance(m, dict):
                    continue
                pos = float(m.get("position_seconds") or 0.0)
                normalized.append(
                    {
                        "id": str(m.get("id") or ""),
                        "position_seconds": pos,
                        "timestamp": format_timestamp(pos),
                        "description": str(m.get("description") or "").strip() or "Stream Marker",
                        "created_at": str(m.get("created_at") or ""),
                        "url": str(m.get("URL") or m.get("url") or ""),
                        "video_id": vid_id,
                        "user_name": user_name,
                        "source": "twitch_helix",
                    }
                )
    normalized.sort(key=lambda item: item["position_seconds"])
    return normalized


def fetch_stream_markers(
    client_id: str,
    access_token: str,
    user_id: Optional[str] = None,
    video_id: Optional[str] = None,
    max_pages: int = 10,
) -> list[dict[str, Any]]:
    """Fetch and paginate Stream Markers for a user_id (latest stream) or specific video_id."""
    if not user_id and not video_id:
        raise ValueError("Either user_id or video_id is required.")

    all_markers: list[dict[str, Any]] = []
    cursor: Optional[str] = None
    for _ in range(max_pages):
        params: dict[str, Any] = {"first": 100}
        if video_id:
            params["video_id"] = video_id
        else:
            params["user_id"] = user_id
        if cursor:
            params["after"] = cursor

        payload = _helix_get("streams/markers", params, client_id, access_token)
        all_markers.extend(normalize_helix_markers(payload))
        cursor = (payload.get("pagination") or {}).get("cursor")
        if not cursor:
            break

    # Deduplicate by (id, position_seconds) if pagination overlaps
    seen: set[tuple[str, float]] = set()
    unique: list[dict[str, Any]] = []
    for m in sorted(all_markers, key=lambda x: x["position_seconds"]):
        key = (m["id"], m["position_seconds"])
        if key not in seen:
            seen.add(key)
            unique.append(m)
    return unique


def write_markers_output(markers: list[dict[str, Any]], output_path: Path, meta: Optional[dict[str, Any]] = None) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    if output_path.suffix.lower() in (".txt", ".md"):
        lines = [f"{m['timestamp']} {m['description']}" for m in markers]
        output_path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
    else:
        bundle = {
            "meta": meta or {},
            "count": len(markers),
            "markers": markers,
        }
        output_path.write_text(json.dumps(bundle, ensure_ascii=False, indent=2), encoding="utf-8")


def build_arg_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Fetch Twitch Stream Markers via Helix API (uses TWITCH_CLIENT_ID & TWITCH_ACCESS_TOKEN)."
    )
    p.add_argument("--channel", help="Twitch channel login name (resolves user_id automatically)")
    p.add_argument("--user-id", help="Twitch broadcaster user_id (fetches latest stream markers)")
    p.add_argument("--video-id", help="Specific Twitch VOD video_id (e.g. 2345678901)")
    p.add_argument("--list-vods", action="store_true", help="List recent archive VODs for --channel / --user-id and exit")
    p.add_argument("--client-id", default=os.environ.get("TWITCH_CLIENT_ID", ""), help="Twitch Client ID (or TWITCH_CLIENT_ID env)")
    p.add_argument("--access-token", default=os.environ.get("TWITCH_ACCESS_TOKEN", ""), help="Twitch User Access Token with user:read:broadcast scope (or TWITCH_ACCESS_TOKEN env)")
    p.add_argument("--output", "-o", default="markers.json", help="Output file (.json or .txt)")
    return p


def main(argv: Optional[list[str]] = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    args = build_arg_parser().parse_args(argv)

    if not args.client_id or not args.access_token:
        print(
            "Error: Missing Twitch credentials.\n"
            "Set environment variables TWITCH_CLIENT_ID and TWITCH_ACCESS_TOKEN "
            "(User Access Token with scope 'user:read:broadcast'), or pass --client-id and --access-token.\n"
            "Tip: You can also write manual timestamp notes to a .txt file (e.g. '01:23:45 Funny betrayal') "
            "and pass it directly to detect_highlights.py --markers.",
            file=sys.stderr,
        )
        return 2

    user_id = args.user_id
    display_name = args.channel or ""
    if args.channel and not user_id:
        user_id, display_name = fetch_user_id(args.channel, args.client_id, args.access_token)

    if args.list_vods:
        if not user_id:
            print("Error: --list-vods requires --channel or --user-id.", file=sys.stderr)
            return 2
        vods = fetch_recent_vods(user_id, args.client_id, args.access_token)
        if not vods:
            print("No recent archive VODs found.")
            return 0
        print(f"Recent VODs for {display_name or user_id}:")
        for v in vods:
            print(f"  ID: {v.get('id')} | {v.get('created_at', '')[:10]} | {v.get('duration', '')} | {v.get('title', '')}")
        return 0

    if not user_id and not args.video_id:
        print("Error: Provide --video-id, --channel, or --user-id.", file=sys.stderr)
        return 2

    markers = fetch_stream_markers(
        client_id=args.client_id,
        access_token=args.access_token,
        user_id=None if args.video_id else user_id,
        video_id=args.video_id,
    )
    out = Path(args.output)
    write_markers_output(
        markers,
        out,
        meta={"channel": display_name, "user_id": user_id, "video_id": args.video_id},
    )
    print(f"Saved {len(markers)} Twitch markers to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
