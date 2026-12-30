#!/usr/bin/env python3
"""Archive YouTube megacampaign stream playlists into a searchable local transcript library.

Fetches playlist metadata and YouTube auto-generated/manual captions (.vtt) using yt-dlp,
deduplicates rolling VTT lines, and writes:
  - <archive-dir>/transcripts/<YYYY-MM-DD_sNN_game_yt-ID>.json
  - <archive-dir>/transcripts/<YYYY-MM-DD_sNN_game_yt-ID>.txt
  - <archive-dir>/manifest.json
  - <archive-dir>/INDEX.md

Examples:
  python archive_youtube.py --playlist "https://www.youtube.com/playlist?list=PLE0XwIrpfpFg"
  python archive_youtube.py --playlist "..." --cookies-from-browser chrome --js-runtimes node
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Optional

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from common import (  # noqa: E402
    TranscriptSegment,
    build_session_metadata,
    build_session_slug,
    format_timestamp,
    load_transcript,
    normalize_date,
)

DEFAULT_ARCHIVE_DIR = SCRIPT_DIR / "archive"
DEFAULT_SUB_LANGS = "uk-orig,ru-orig,en-orig,uk,ru,en"


def _yt_dlp_base_cmd(
    cookies_from_browser: Optional[str] = None,
    cookies_file: Optional[Path] = None,
    js_runtimes: Optional[str] = "node",
    remote_components: Optional[str] = "ejs:github",
) -> list[str]:
    cmd = [sys.executable, "-m", "yt_dlp", "--no-warnings"]
    if js_runtimes:
        cmd.extend(["--js-runtimes", js_runtimes])
    if remote_components:
        cmd.extend(["--remote-components", remote_components])
    if cookies_from_browser:
        cmd.extend(["--cookies-from-browser", cookies_from_browser])
    if cookies_file:
        cmd.extend(["--cookies", str(cookies_file)])
    return cmd


def fetch_playlist_entries(
    playlist_url: str,
    cookies_from_browser: Optional[str] = None,
    cookies_file: Optional[Path] = None,
    js_runtimes: Optional[str] = "node",
    remote_components: Optional[str] = "ejs:github",
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Fetch flat playlist metadata and entry stubs via yt-dlp."""
    cmd = _yt_dlp_base_cmd(
        cookies_from_browser=cookies_from_browser,
        cookies_file=cookies_file,
        js_runtimes=js_runtimes,
        remote_components=remote_components,
    ) + ["--flat-playlist", "--dump-single-json", playlist_url]

    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode != 0 and not proc.stdout.strip():
        raise RuntimeError(f"yt-dlp playlist fetch failed (exit {proc.returncode}): {proc.stderr.strip()[-500:]}")

    payload = json.loads(proc.stdout)
    entries = list(payload.get("entries") or [])
    playlist_info = {
        "id": payload.get("id") or "",
        "title": payload.get("title") or "",
        "webpage_url": payload.get("webpage_url") or playlist_url,
        "channel": payload.get("channel") or payload.get("uploader") or "",
        "channel_url": payload.get("channel_url") or payload.get("uploader_url") or "",
        "entry_count": len(entries),
    }
    return playlist_info, entries


def _is_unavailable_stub(entry: dict[str, Any]) -> bool:
    title = str(entry.get("title") or "").strip().lower()
    if title in ("", "na", "[private video]", "[deleted video]", "private video", "deleted video"):
        return True
    avail = str(entry.get("availability") or "").strip().lower()
    if avail in ("private", "needs_auth", "subscriber_only"):
        return True
    return False


def _pick_best_vtt(vtt_files: list[Path], preferred_langs: list[str]) -> tuple[Optional[Path], str]:
    """Pick the highest-priority VTT subtitle file downloaded by yt-dlp."""
    if not vtt_files:
        return None, ""
    by_lang: list[tuple[str, Path]] = []
    for p in vtt_files:
        # yt-dlp names subtitles <id>.<lang>.vtt
        parts = p.name.split(".")
        lang = parts[-2] if len(parts) >= 3 else "unknown"
        by_lang.append((lang, p))

    for pref in preferred_langs:
        for lang, p in by_lang:
            if lang.lower() == pref.lower():
                return p, lang
    return by_lang[0][1], by_lang[0][0]


def _select_best_lang_from_info(info: dict[str, Any], preferred_langs: list[str]) -> tuple[str, bool]:
    """Choose the single best available caption language from yt-dlp info JSON.

    Returns (lang_code, is_manual_subtitle). Prefers manual subtitles over auto-captions,
    and avoids requesting multiple translated tracks (which triggers YouTube HTTP 429).
    """
    manual = info.get("subtitles") or {}
    auto = info.get("automatic_captions") or {}

    for pref in preferred_langs:
        for k in manual.keys():
            if k.lower() == pref.lower():
                return k, True
    for pref in preferred_langs:
        for k in auto.keys():
            if k.lower() == pref.lower():
                return k, False

    # Fallback: pick any *-orig auto-caption track (original spoken language)
    for k in auto.keys():
        if k.lower().endswith("-orig"):
            return k, False
    if manual:
        return next(iter(manual.keys())), True
    if auto:
        return next(iter(auto.keys())), False
    return "", False


def fetch_video_metadata_and_captions(
    video_id: str,
    sub_langs: str = DEFAULT_SUB_LANGS,
    cookies_from_browser: Optional[str] = None,
    cookies_file: Optional[Path] = None,
    js_runtimes: Optional[str] = "node",
    remote_components: Optional[str] = "ejs:github",
    sleep_subtitles: int = 2,
) -> tuple[Optional[dict[str, Any]], list[TranscriptSegment], str, str]:
    """Fetch video metadata + deduplicated single-language captions for a YouTube video.

    Returns (video_info_or_none, segments, caption_lang, error_reason).
    """
    url = f"https://www.youtube.com/watch?v={video_id}"
    preferred_langs = [x.strip() for x in sub_langs.split(",") if x.strip()]

    base_cmd = _yt_dlp_base_cmd(
        cookies_from_browser=cookies_from_browser,
        cookies_file=cookies_file,
        js_runtimes=js_runtimes,
        remote_components=remote_components,
    )

    # Step 1: Fetch metadata JSON only (1 request, no subtitle rate-limit risk)
    meta_proc = subprocess.run(
        base_cmd + ["--skip-download", "--dump-single-json", url],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if meta_proc.returncode != 0 or not meta_proc.stdout.strip():
        err = (meta_proc.stderr or meta_proc.stdout or "").strip()
        err_lines = [ln.strip() for ln in err.splitlines() if "ERROR:" in ln]
        reason = err_lines[-1] if err_lines else err[-240:] or f"yt-dlp exited {meta_proc.returncode}"
        return None, [], "", reason

    info = json.loads(meta_proc.stdout)
    chosen_lang, is_manual = _select_best_lang_from_info(info, preferred_langs)
    if not chosen_lang:
        return info, [], "", ""

    # Step 2: Download ONLY the single chosen subtitle track
    with tempfile.TemporaryDirectory(prefix=f"yt_arch_{video_id}_") as tmp:
        tmp_dir = Path(tmp)
        out_tmpl = str(tmp_dir / "%(id)s.%(ext)s")
        sub_flag = "--write-subs" if is_manual else "--write-auto-subs"
        sub_cmd = base_cmd + [
            "--skip-download",
            sub_flag,
            "--sub-langs",
            chosen_lang,
            "--sub-format",
            "vtt",
            "--sleep-subtitles",
            str(max(0, sleep_subtitles)),
            "-o",
            out_tmpl,
            url,
        ]
        for attempt in range(2):
            sub_proc = subprocess.run(sub_cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
            vtt_files = sorted(tmp_dir.glob(f"{video_id}.*.vtt"))
            best_vtt, lang = _pick_best_vtt(vtt_files, [chosen_lang])
            if best_vtt is not None:
                segments = load_transcript(best_vtt, deduplicate=True)
                return info, segments, lang or chosen_lang, ""
            err = (sub_proc.stderr or "").strip()
            if "429" in err and attempt == 0:
                print(f"  [RETRY] HTTP 429 on {video_id} ({chosen_lang}); backing off 12s...")
                time.sleep(12)
                continue
            if "429" in err:
                print(f"  [WARN] Subtitle HTTP 429 for {video_id} ({chosen_lang}); metadata archived without captions.")
            return info, [], "", ""
        return info, [], "", ""


def write_transcript_files(
    archive_dir: Path,
    session_slug: str,
    record: dict[str, Any],
    segments: list[TranscriptSegment],
) -> tuple[str, str]:
    """Write structured JSON and human-readable TXT transcript files, returning relative paths."""
    tr_dir = archive_dir / "transcripts"
    tr_dir.mkdir(parents=True, exist_ok=True)

    json_path = tr_dir / f"{session_slug}.json"
    txt_path = tr_dir / f"{session_slug}.txt"

    seg_dicts = [
        {
            "start": round(s.start_sec, 2),
            "end": round(s.end_sec, 2),
            "ts": format_timestamp(s.start_sec),
            "text": s.text,
        }
        for s in segments
    ]
    payload = {
        "schema_version": "1.0",
        "session_slug": session_slug,
        "video_id": record["video_id"],
        "url": record["url"],
        "title": record["title"],
        "date": record["date"],
        "session_num": record.get("session_num"),
        "game": record.get("game", ""),
        "duration_sec": record.get("duration_sec"),
        "caption_lang": record.get("caption_lang", ""),
        "segment_count": len(seg_dicts),
        "heatmap": record.get("heatmap") or [],
        "segments": seg_dicts,
    }
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    txt_lines = [
        f"# {record['title']}",
        f"# Date: {record['date'] or 'unknown'} | Session: {record.get('session_num') or '?'} | Game: {record.get('game') or '?'} | URL: {record['url']}",
        f"# Captions: {record.get('caption_lang') or 'none'} ({len(seg_dicts)} segments)",
        "",
    ]
    for s in seg_dicts:
        txt_lines.append(f"[{s['ts']}] {s['text']}")
    txt_path.write_text("\n".join(txt_lines) + "\n", encoding="utf-8")

    return f"transcripts/{json_path.name}", f"transcripts/{txt_path.name}"


def render_archive_index_md(manifest: dict[str, Any]) -> str:
    """Render human-readable INDEX.md for the transcript archive."""
    pl = manifest.get("playlist") or {}
    videos = list(manifest.get("videos") or [])
    unavail = list(manifest.get("unavailable") or [])

    lines: list[str] = [
        "# YouTube Megacampaign Transcript Archive",
        "",
        f"- **Updated:** `{manifest.get('updated_at', '')}`",
        f"- **Playlist:** {pl.get('title') or pl.get('id') or 'Custom'} ({pl.get('webpage_url') or ''})",
        f"- **Archived streams:** `{len(videos)}` | **Unavailable / Private:** `{len(unavail)}`",
        "",
        "## Archived Streams",
        "",
        "| Date | Session | Game | Duration | Captions | Segments | Title | Files |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :--- | :--- |",
    ]

    for v in videos:
        date_s = v.get("date") or "—"
        sess_s = f"s{int(v['session_num']):02d}" if v.get("session_num") is not None else "—"
        game_s = (v.get("game") or "—").upper()
        dur_s = format_timestamp(v["duration_sec"]) if v.get("duration_sec") else "—"
        lang_s = v.get("caption_lang") or "none"
        segs_s = str(v.get("segment_count", 0))
        title_s = str(v.get("title") or v["video_id"]).replace("|", "/")
        url = v.get("url") or f"https://www.youtube.com/watch?v={v['video_id']}"
        txt_rel = v.get("transcript_txt") or ""
        json_rel = v.get("transcript_json") or ""
        file_links = []
        if txt_rel:
            file_links.append(f"[txt]({txt_rel})")
        if json_rel:
            file_links.append(f"[json]({json_rel})")
        lines.append(
            f"| `{date_s}` | `{sess_s}` | `{game_s}` | `{dur_s}` | `{lang_s}` | {segs_s} | [{title_s}]({url}) | {' · '.join(file_links) or '—'} |"
        )

    if unavail:
        lines.extend(
            [
                "",
                "## Unavailable / Private Videos (Not Yet Archived)",
                "",
                "Change these videos from **Private → Unlisted** in YouTube Studio (or pass `--cookies-from-browser`) and re-run `archive_youtube.py` to backfill them automatically:",
                "",
                "| # | Video ID | URL | Reason |",
                "| :---: | :--- | :--- | :--- |",
            ]
        )
        for u in unavail:
            idx = u.get("playlist_index") or "—"
            vid = u["video_id"]
            url = f"https://www.youtube.com/watch?v={vid}"
            reason = str(u.get("reason") or "Private / unavailable").replace("|", "/")
            lines.append(f"| {idx} | `{vid}` | {url} | {reason} |")

    return "\n".join(lines) + "\n"


def _extract_top_heatmap_peaks(heatmap: Any, top_k: int = 10) -> list[dict[str, Any]]:
    """Extract top 'Most Replayed' peaks from yt-dlp YouTube heatmap data if present."""
    if not isinstance(heatmap, list) or not heatmap:
        return []
    scored = []
    for item in heatmap:
        if not isinstance(item, dict):
            continue
        val = item.get("value")
        st = item.get("start_time")
        en = item.get("end_time")
        if val is None or st is None:
            continue
        scored.append({"start": round(float(st), 1), "end": round(float(en or st), 1), "value": round(float(val), 4)})
    scored.sort(key=lambda x: -x["value"])
    return scored[:top_k]


def archive_playlist(
    playlist_url: Optional[str],
    video_ids: list[str],
    archive_dir: Path,
    sub_langs: str = DEFAULT_SUB_LANGS,
    cookies_from_browser: Optional[str] = None,
    cookies_file: Optional[Path] = None,
    js_runtimes: Optional[str] = "node",
    remote_components: Optional[str] = "ejs:github",
    refresh: bool = False,
    try_unavailable: bool = False,
) -> dict[str, Any]:
    """Run incremental archive sync for a playlist and/or explicit video IDs."""
    archive_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = archive_dir / "manifest.json"
    existing_by_id: dict[str, dict[str, Any]] = {}
    if manifest_path.exists():
        try:
            old = json.loads(manifest_path.read_text(encoding="utf-8"))
            for v in old.get("videos") or []:
                if isinstance(v, dict) and v.get("video_id"):
                    existing_by_id[v["video_id"]] = v
        except (ValueError, OSError):
            pass

    playlist_info: dict[str, Any] = {}
    targets: list[tuple[Optional[int], str, bool]] = []  # (playlist_index, video_id, looks_unavailable)

    if playlist_url:
        playlist_info, entries = fetch_playlist_entries(
            playlist_url=playlist_url,
            cookies_from_browser=cookies_from_browser,
            cookies_file=cookies_file,
            js_runtimes=js_runtimes,
            remote_components=remote_components,
        )
        for idx, entry in enumerate(entries, start=1):
            vid = str(entry.get("id") or "").strip()
            if not vid:
                continue
            targets.append((idx, vid, _is_unavailable_stub(entry)))

    seen_ids = {t[1] for t in targets}
    for raw_vid in video_ids:
        m = re.search(r"(?:v=|youtu\.be/)([A-Za-z0-9_-]{11})", raw_vid)
        vid = m.group(1) if m else raw_vid.strip()
        if vid and vid not in seen_ids:
            targets.append((None, vid, False))
            seen_ids.add(vid)

    archived_videos: dict[str, dict[str, Any]] = dict(existing_by_id)
    unavailable: list[dict[str, Any]] = []

    for pl_idx, vid, looks_unavail in targets:
        if vid in archived_videos and not refresh:
            old_rec = archived_videos[vid]
            txt_p = archive_dir / str(old_rec.get("transcript_txt") or "")
            if txt_p.exists() and old_rec.get("segment_count", 0) > 0:
                print(f"[SKIP] {vid} already archived ({old_rec.get('session_slug')})")
                continue

        if looks_unavail and not try_unavailable and not cookies_from_browser and not cookies_file:
            unavailable.append(
                {
                    "playlist_index": pl_idx,
                    "video_id": vid,
                    "reason": "Private or unavailable in public playlist listing",
                }
            )
            continue

        print(f"[FETCH] #{pl_idx or '-'} {vid} ...")
        info, segments, lang, err = fetch_video_metadata_and_captions(
            video_id=vid,
            sub_langs=sub_langs,
            cookies_from_browser=cookies_from_browser,
            cookies_file=cookies_file,
            js_runtimes=js_runtimes,
            remote_components=remote_components,
        )
        if info is None:
            print(f"  -> unavailable: {err}")
            unavailable.append(
                {
                    "playlist_index": pl_idx,
                    "video_id": vid,
                    "reason": err,
                }
            )
            continue

        title = str(info.get("title") or vid)
        date_s = normalize_date(info.get("upload_date") or info.get("release_date"))
        url = str(info.get("webpage_url") or f"https://www.youtube.com/watch?v={vid}")
        sess = build_session_metadata(
            session_date=date_s,
            youtube_url=url,
            title=title,
        )
        slug = build_session_slug(
            session_date=sess.get("date"),
            session_num=sess.get("session_num"),
            game=sess.get("game"),
            source_id=sess.get("source_id") or f"yt-{vid}",
        ) or f"yt-{vid}"

        record: dict[str, Any] = {
            "video_id": vid,
            "playlist_index": pl_idx,
            "session_slug": slug,
            "date": sess.get("date", ""),
            "session_num": sess.get("session_num"),
            "game": sess.get("game", ""),
            "title": title,
            "url": url,
            "availability": str(info.get("availability") or ""),
            "duration_sec": float(info["duration"]) if info.get("duration") is not None else None,
            "caption_lang": lang,
            "segment_count": len(segments),
            "heatmap": _extract_top_heatmap_peaks(info.get("heatmap")),
            "archived_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        }
        json_rel, txt_rel = write_transcript_files(archive_dir, slug, record, segments)
        record["transcript_json"] = json_rel
        record["transcript_txt"] = txt_rel
        archived_videos[vid] = record
        print(f"  -> archived {slug} ({len(segments)} caption segments, lang={lang or 'none'})")

    sorted_videos = sorted(
        archived_videos.values(),
        key=lambda v: (
            v.get("date") or "9999-99-99",
            v.get("session_num") if v.get("session_num") is not None else 9999,
            v.get("video_id") or "",
        ),
    )

    manifest = {
        "schema_version": "1.0",
        "updated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "playlist": playlist_info,
        "archived_count": len(sorted_videos),
        "unavailable_count": len(unavailable),
        "videos": sorted_videos,
        "unavailable": unavailable,
    }
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    index_path = archive_dir / "INDEX.md"
    index_path.write_text(render_archive_index_md(manifest), encoding="utf-8")
    return manifest


def build_arg_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Archive YouTube megacampaign playlists into a local searchable transcript archive."
    )
    p.add_argument("--playlist", help="YouTube playlist URL")
    p.add_argument("--video", action="append", default=[], help="Explicit YouTube video URL or ID (repeatable)")
    p.add_argument("--archive-dir", type=Path, default=DEFAULT_ARCHIVE_DIR, help=f"Archive root directory (default: {DEFAULT_ARCHIVE_DIR})")
    p.add_argument("--sub-langs", default=DEFAULT_SUB_LANGS, help=f"Subtitle language preference order (default: {DEFAULT_SUB_LANGS})")
    p.add_argument("--cookies-from-browser", help="Optional browser name for yt-dlp cookies (e.g. chrome, edge, firefox)")
    p.add_argument("--cookies", type=Path, help="Optional Netscape cookies.txt file for private videos")
    p.add_argument("--js-runtimes", default="node", help="JS runtime for yt-dlp YouTube extraction (default: node)")
    p.add_argument("--remote-components", default="ejs:github", help="yt-dlp remote components flag (default: ejs:github)")
    p.add_argument("--refresh", action="store_true", help="Re-fetch videos even if already archived")
    p.add_argument("--try-unavailable", action="store_true", help="Attempt to fetch playlist stubs marked unavailable")
    return p


def main(argv: Optional[list[str]] = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    args = build_arg_parser().parse_args(argv)
    if not args.playlist and not args.video:
        print("Error: Provide --playlist and/or at least one --video.", file=sys.stderr)
        return 2

    manifest = archive_playlist(
        playlist_url=args.playlist,
        video_ids=args.video,
        archive_dir=args.archive_dir,
        sub_langs=args.sub_langs,
        cookies_from_browser=args.cookies_from_browser,
        cookies_file=args.cookies,
        js_runtimes=args.js_runtimes,
        remote_components=args.remote_components,
        refresh=args.refresh,
        try_unavailable=args.try_unavailable,
    )
    print(
        f"Archive updated -> {args.archive_dir} "
        f"(archived: {manifest['archived_count']}, unavailable/private: {manifest['unavailable_count']})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
