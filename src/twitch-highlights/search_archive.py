#!/usr/bin/env python3
"""Search the local YouTube megacampaign transcript archive.

Examples:
  python search_archive.py "карфаген"
  python search_archive.py "зрада|розсинхрон|кліпніть" --regex --game ir
  python search_archive.py "ізраїль" --session 11 --context 2
  python search_archive.py "слони" --export-json hits_elephants.json
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Optional

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from common import format_timestamp  # noqa: E402

DEFAULT_ARCHIVE_DIR = SCRIPT_DIR / "archive"


def load_archive_records(archive_dir: Path) -> list[dict[str, Any]]:
    manifest_path = archive_dir / "manifest.json"
    if manifest_path.exists():
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
        return list(data.get("videos") or [])

    # Fallback: scan transcripts/*.json directly
    records: list[dict[str, Any]] = []
    tr_dir = archive_dir / "transcripts"
    if tr_dir.exists():
        for p in sorted(tr_dir.glob("*.json")):
            obj = json.loads(p.read_text(encoding="utf-8"))
            obj["transcript_json"] = f"transcripts/{p.name}"
            records.append(obj)
    return records


def search_transcripts(
    archive_dir: Path,
    query: str,
    use_regex: bool = False,
    case_sensitive: bool = False,
    game: Optional[str] = None,
    session_num: Optional[int] = None,
    date_filter: Optional[str] = None,
    video_id: Optional[str] = None,
    context_lines: int = 1,
    limit: int = 30,
) -> list[dict[str, Any]]:
    """Search archived transcript JSON files and return structured matches with YouTube links."""
    records = load_archive_records(archive_dir)
    flags = 0 if case_sensitive else re.IGNORECASE
    pattern = re.compile(query if use_regex else re.escape(query), flags)

    hits: list[dict[str, Any]] = []
    for rec in records:
        if game and str(rec.get("game") or "").lower() != game.lower():
            continue
        if session_num is not None and rec.get("session_num") != session_num:
            continue
        if date_filter and not str(rec.get("date") or "").startswith(date_filter):
            continue
        if video_id and rec.get("video_id") != video_id:
            continue

        tr_rel = rec.get("transcript_json")
        if not tr_rel:
            continue
        tr_path = archive_dir / tr_rel
        if not tr_path.exists():
            continue

        tr_data = json.loads(tr_path.read_text(encoding="utf-8"))
        segs = list(tr_data.get("segments") or [])
        vid = rec.get("video_id") or tr_data.get("video_id") or ""
        base_url = rec.get("url") or f"https://www.youtube.com/watch?v={vid}"

        for idx, seg in enumerate(segs):
            text = str(seg.get("text") or "")
            if not pattern.search(text):
                continue

            lo = max(0, idx - context_lines)
            hi = min(len(segs), idx + context_lines + 1)
            ctx_parts = [str(segs[j].get("text") or "") for j in range(lo, hi)]
            start_s = float(seg.get("start", 0.0))
            end_s = float(seg.get("end", start_s + 5.0))
            t_param = max(0, int(start_s) - 3)
            sep = "&" if "?" in base_url else "?"
            deep_link = f"{base_url}{sep}t={t_param}s"

            hits.append(
                {
                    "video_id": vid,
                    "session_slug": rec.get("session_slug") or tr_data.get("session_slug") or vid,
                    "date": rec.get("date") or "",
                    "session_num": rec.get("session_num"),
                    "game": rec.get("game") or "",
                    "title": rec.get("title") or "",
                    "start_sec": start_s,
                    "end_sec": end_s,
                    "timestamp": seg.get("ts") or format_timestamp(start_s),
                    "text": text,
                    "context": " ".join(ctx_parts),
                    "youtube_link": deep_link,
                }
            )
            if len(hits) >= limit:
                return hits

    return hits


def build_arg_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Search the local YouTube megacampaign transcript archive.")
    p.add_argument("query", help="Search substring or regex pattern")
    p.add_argument("--archive-dir", type=Path, default=DEFAULT_ARCHIVE_DIR, help=f"Archive root directory (default: {DEFAULT_ARCHIVE_DIR})")
    p.add_argument("--regex", action="store_true", help="Treat query as a regular expression")
    p.add_argument("--case-sensitive", action="store_true", help="Enable case-sensitive matching")
    p.add_argument("--game", help="Filter by game code (e.g. ir, ck3)")
    p.add_argument("--session", type=int, help="Filter by session number (e.g. 11)")
    p.add_argument("--date", help="Filter by date prefix (e.g. 2026-09 or 2026-09-12)")
    p.add_argument("--video", help="Filter by specific YouTube video ID")
    p.add_argument("--context", type=int, default=1, help="Number of neighboring caption lines to show (default: 1)")
    p.add_argument("--limit", type=int, default=30, help="Maximum matches to return (default: 30)")
    p.add_argument("--export-json", type=Path, help="Optional JSON output path for matched results")
    return p


def main(argv: Optional[list[str]] = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    args = build_arg_parser().parse_args(argv)

    hits = search_transcripts(
        archive_dir=args.archive_dir,
        query=args.query,
        use_regex=args.regex,
        case_sensitive=args.case_sensitive,
        game=args.game,
        session_num=args.session,
        date_filter=args.date,
        video_id=args.video,
        context_lines=args.context,
        limit=args.limit,
    )

    if not hits:
        print(f"No matches for {args.query!r} in {args.archive_dir}.")
        return 0

    print(f"Found {len(hits)} match(es) for {args.query!r}:\n")
    for idx, h in enumerate(hits, start=1):
        sess = f"s{int(h['session_num']):02d}" if h.get("session_num") is not None else "s??"
        game = (h.get("game") or "?").upper()
        print(f"{idx:2d}. [{h['date'] or '????-??-??'} {sess} {game}] @{h['timestamp']} | {h['youtube_link']}")
        print(f"    {h['context']}")

    if args.export_json:
        args.export_json.parent.mkdir(parents=True, exist_ok=True)
        args.export_json.write_text(json.dumps(hits, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"\nExported {len(hits)} hits -> {args.export_json}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
