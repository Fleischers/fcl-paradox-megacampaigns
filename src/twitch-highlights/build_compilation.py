#!/usr/bin/env python3
"""Build a multi-session compilation video (e.g. Best of Imperator) from a curated JSON manifest.

Downloads only the selected time ranges via yt-dlp --download-sections (cached locally),
normalizes resolution/fps/audio loudness across different streams, concatenates them
with subtle fade transitions, and generates YouTube chapter timestamps.

Manifest format:
{
  "title": "Best of Imperator: Rome — FCL Megacampaign #1",
  "clips": [
    {
      "rank": 1,
      "video_url": "https://www.youtube.com/watch?v=RvvHnFmSms0",
      "video_id": "RvvHnFmSms0",
      "session_label": "Вечір #11 (2026-09-12)",
      "start_sec": 1200.0,
      "end_sec": 1245.0,
      "title": "Назва моменту",
      "reason": "Чому смішно"
    }
  ]
}
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Optional

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from common import format_timestamp, format_timestamp_slug, slugify  # noqa: E402


def load_compilation_manifest(path: Path) -> tuple[str, list[dict[str, Any]]]:
    data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    title = str(data.get("title") or path.stem)
    raw_clips = list(data.get("clips") or data.get("highlights") or [])
    clips: list[dict[str, Any]] = []
    for idx, item in enumerate(raw_clips, start=1):
        if not isinstance(item, dict):
            continue
        start_s = float(item.get("start_sec", 0.0))
        end_s = float(item.get("end_sec", start_s + 30.0))
        if end_s <= start_s:
            continue
        vid = str(item.get("video_id") or "")
        url = str(item.get("video_url") or item.get("vod_url") or (f"https://www.youtube.com/watch?v={vid}" if vid else ""))
        clips.append(
            {
                "rank": int(item.get("rank", idx)),
                "video_id": vid,
                "video_url": url,
                "local_path": item.get("local_path"),
                "session_label": str(item.get("session_label") or ""),
                "start_sec": start_s,
                "end_sec": end_s,
                "duration_sec": round(end_s - start_s, 2),
                "title": str(item.get("title") or item.get("suggested_title") or f"Clip {idx}"),
                "reason": str(item.get("reason") or ""),
            }
        )
    return title, clips


def build_chapters_text(clips: list[dict[str, Any]]) -> str:
    """Build YouTube-ready chapter timestamp list from clip durations."""
    lines: list[str] = []
    cursor = 0.0
    for c in clips:
        ts = format_timestamp(cursor)
        if ts.startswith("00:"):
            ts = ts[3:]
        prefix = f"[{c['session_label']}] " if c.get("session_label") else ""
        lines.append(f"{ts} {prefix}{c['title']}")
        cursor += float(c["duration_sec"])
    return "\n".join(lines) + "\n"


def _download_clip_segment(
    clip: dict[str, Any],
    dest_path: Path,
    ffmpeg_bin: str,
    height: int = 1080,
    cookies_from_browser: Optional[str] = None,
    cookies_file: Optional[Path] = None,
    js_runtimes: Optional[str] = "node",
    remote_components: Optional[str] = "ejs:github",
    dry_run: bool = False,
) -> list[str]:
    start_ts = format_timestamp(clip["start_sec"])
    end_ts = format_timestamp(clip["end_sec"])
    fmt = f"bestvideo[height<={height}][ext=mp4]+bestaudio[ext=m4a]/best[height<={height}]/best"
    cmd = [
        sys.executable,
        "-m",
        "yt_dlp",
        "-f",
        fmt,
        "--merge-output-format",
        "mp4",
        "--ffmpeg-location",
        ffmpeg_bin,
        "--download-sections",
        f"*{start_ts}-{end_ts}",
        "--force-keyframes-at-cuts",
        "-o",
        str(dest_path),
    ]
    if js_runtimes:
        cmd.extend(["--js-runtimes", js_runtimes])
    if remote_components:
        cmd.extend(["--remote-components", remote_components])
    if cookies_from_browser:
        cmd.extend(["--cookies-from-browser", cookies_from_browser])
    if cookies_file:
        cmd.extend(["--cookies", str(cookies_file)])
    cmd.append(clip["video_url"])

    if not dry_run and not dest_path.exists():
        dest_path.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(cmd, check=True)
    return cmd


def _normalize_clip_cmd(
    src_path: Path,
    dest_path: Path,
    duration_sec: float,
    ffmpeg_bin: str,
    width: int = 1920,
    height: int = 1080,
    fps: int = 30,
    fade_sec: float = 0.25,
    crf: int = 20,
) -> list[str]:
    fade_out_st = max(0.0, round(duration_sec - fade_sec, 2))
    vf = (
        f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
        f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,setsar=1,"
        f"fade=t=in:st=0:d={fade_sec},fade=t=out:st={fade_out_st}:d={fade_sec}"
    )
    af = f"loudnorm=I=-16:TP=-1.5:LRA=11,afade=t=in:st=0:d={fade_sec},afade=t=out:st={fade_out_st}:d={fade_sec}"
    return [
        ffmpeg_bin,
        "-y",
        "-v",
        "error",
        "-i",
        str(src_path),
        "-t",
        f"{duration_sec:.2f}",
        "-vf",
        vf,
        "-r",
        str(fps),
        "-c:v",
        "libx264",
        "-crf",
        str(crf),
        "-preset",
        "medium",
        "-pix_fmt",
        "yuv420p",
        "-af",
        af,
        "-c:a",
        "aac",
        "-b:a",
        "160k",
        "-ar",
        "48000",
        "-ac",
        "2",
        "-movflags",
        "+faststart",
        str(dest_path),
    ]


def build_compilation(
    manifest_path: Path,
    output_mp4: Path,
    work_dir: Path,
    ffmpeg_bin: str = "ffmpeg",
    width: int = 1920,
    height: int = 1080,
    fps: int = 30,
    crf: int = 20,
    fade_sec: float = 0.25,
    cookies_from_browser: Optional[str] = None,
    cookies_file: Optional[Path] = None,
    js_runtimes: Optional[str] = "node",
    remote_components: Optional[str] = "ejs:github",
    dry_run: bool = False,
) -> dict[str, Any]:
    """Download, normalize, and concatenate clips into a single compilation MP4 + chapters.txt."""
    title, clips = load_compilation_manifest(manifest_path)
    if not clips:
        raise ValueError("No valid clips found in compilation manifest.")

    if not dry_run and shutil.which(ffmpeg_bin) is None and not Path(ffmpeg_bin).exists():
        raise RuntimeError(f"ffmpeg not found: {ffmpeg_bin}")

    raw_dir = work_dir / "raw"
    norm_dir = work_dir / "normalized"
    chapters_path = output_mp4.with_name(f"{output_mp4.stem}_chapters.txt")
    chapters_text = build_chapters_text(clips)

    if not dry_run:
        raw_dir.mkdir(parents=True, exist_ok=True)
        norm_dir.mkdir(parents=True, exist_ok=True)
        output_mp4.parent.mkdir(parents=True, exist_ok=True)
        chapters_path.write_text(chapters_text, encoding="utf-8")

    norm_files: list[Path] = []
    plan_summary: list[dict[str, Any]] = []

    for c in clips:
        ts_slug = format_timestamp_slug(c["start_sec"])
        name_slug = slugify(c["title"], max_len=36)
        tag = f"{c['rank']:02d}_{c['video_id'] or 'local'}_{ts_slug}_{name_slug}"
        raw_path = Path(c["local_path"]) if c.get("local_path") else (raw_dir / f"{tag}_raw.mp4")
        norm_path = norm_dir / f"{tag}_norm.mp4"

        dl_cmd: list[str] = []
        if not c.get("local_path"):
            dl_cmd = _download_clip_segment(
                clip=c,
                dest_path=raw_path,
                ffmpeg_bin=ffmpeg_bin,
                height=height,
                cookies_from_browser=cookies_from_browser,
                cookies_file=cookies_file,
                js_runtimes=js_runtimes,
                remote_components=remote_components,
                dry_run=dry_run,
            )

        norm_cmd = _normalize_clip_cmd(
            src_path=raw_path,
            dest_path=norm_path,
            duration_sec=c["duration_sec"],
            ffmpeg_bin=ffmpeg_bin,
            width=width,
            height=height,
            fps=fps,
            fade_sec=fade_sec,
            crf=crf,
        )
        print(f"[#{c['rank']:02d}] {c['session_label']} | {format_timestamp(c['start_sec'])}-{format_timestamp(c['end_sec'])} ({c['duration_sec']:.0f}s) — {c['title']}")
        if not dry_run:
            subprocess.run(norm_cmd, check=True)
        norm_files.append(norm_path)
        plan_summary.append({"rank": c["rank"], "raw": str(raw_path), "norm": str(norm_path), "download_cmd": dl_cmd, "norm_cmd": norm_cmd})

    concat_list_path = work_dir / "concat_list.txt"
    concat_cmd = [
        ffmpeg_bin,
        "-y",
        "-v",
        "error",
        "-f",
        "concat",
        "-safe",
        "0",
        "-i",
        str(concat_list_path),
        "-c",
        "copy",
        "-movflags",
        "+faststart",
        str(output_mp4),
    ]

    if not dry_run:
        list_lines = [f"file '{p.resolve().as_posix()}'" for p in norm_files]
        concat_list_path.write_text("\n".join(list_lines) + "\n", encoding="utf-8")
        subprocess.run(concat_cmd, check=True)
        size_mb = round(output_mp4.stat().st_size / (1024 * 1024), 2)
        print(f"\nDONE: {output_mp4} ({size_mb} MB)")
        print(f"Chapters -> {chapters_path}")
    else:
        size_mb = None
        print(f"\n[DRY RUN] Would stitch {len(norm_files)} clips -> {output_mp4}")
        print("\nPlanned YouTube Chapters:\n" + chapters_text)

    return {
        "title": title,
        "output_mp4": str(output_mp4),
        "chapters_path": str(chapters_path),
        "chapters_text": chapters_text,
        "clip_count": len(clips),
        "total_duration_sec": round(sum(c["duration_sec"] for c in clips), 2),
        "size_mb": size_mb,
        "plans": plan_summary,
        "concat_cmd": concat_cmd,
    }


def build_arg_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Build a multi-session compilation MP4 + YouTube chapters from a curated manifest.")
    p.add_argument("--manifest", "-m", type=Path, required=True, help="Compilation JSON manifest")
    p.add_argument("--output", "-o", type=Path, required=True, help="Output compilation .mp4 path")
    p.add_argument("--work-dir", type=Path, default=Path("compilation_work"), help="Cache/working directory for downloaded and normalized clips")
    p.add_argument("--ffmpeg", default="ffmpeg", help="Path to ffmpeg executable")
    p.add_argument("--width", type=int, default=1920)
    p.add_argument("--height", type=int, default=1080)
    p.add_argument("--fps", type=int, default=30)
    p.add_argument("--crf", type=int, default=20)
    p.add_argument("--fade", type=float, default=0.25, help="Fade in/out duration in seconds (default: 0.25)")
    p.add_argument("--cookies-from-browser", help="Optional browser name for yt-dlp cookies")
    p.add_argument("--cookies", type=Path, help="Optional Netscape cookies.txt file")
    p.add_argument("--js-runtimes", default="node")
    p.add_argument("--remote-components", default="ejs:github")
    p.add_argument("--dry-run", action="store_true", help="Print plan & chapters without downloading/encoding")
    return p


def main(argv: Optional[list[str]] = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    args = build_arg_parser().parse_args(argv)
    build_compilation(
        manifest_path=args.manifest,
        output_mp4=args.output,
        work_dir=args.work_dir,
        ffmpeg_bin=args.ffmpeg,
        width=args.width,
        height=args.height,
        fps=args.fps,
        crf=args.crf,
        fade_sec=args.fade,
        cookies_from_browser=args.cookies_from_browser,
        cookies_file=args.cookies,
        js_runtimes=args.js_runtimes,
        remote_components=args.remote_components,
        dry_run=args.dry_run,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
