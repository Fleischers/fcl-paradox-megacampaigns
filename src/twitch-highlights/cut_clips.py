#!/usr/bin/env python3
"""Cut top ranked clips from a VOD using ffmpeg with Discord (<9.5 MB) and HQ presets.

Examples:
  python cut_clips.py --video vod.mp4 --highlights highlights.json --preset discord --top 5
  python cut_clips.py --video vod.mp4 --highlights highlights.json --preset hq --hq-mode copy --top 3
  python cut_clips.py --highlights highlights.json --preset discord --dry-run
"""

from __future__ import annotations

import argparse
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from common import (  # noqa: E402
    build_clips_dir_name,
    build_session_metadata,
    format_timestamp,
    format_timestamp_slug,
    slugify,
)


@dataclass
class ClipPlan:
    rank: int
    start_sec: float
    end_sec: float
    duration_sec: float
    title: str
    score: float
    output_path: Path
    preset: str
    video_kbps: Optional[int]
    audio_kbps: Optional[int]
    estimated_mb: Optional[float]
    commands: list[list[str]]


def load_highlights_manifest(path: Path) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    if isinstance(data, list):
        items = data
        meta: dict[str, Any] = {}
    elif isinstance(data, dict):
        items = list(data.get("highlights") or [])
        meta = data
    else:
        raise ValueError("Invalid highlights JSON format.")

    normalized: list[dict[str, Any]] = []
    for idx, item in enumerate(items, start=1):
        if not isinstance(item, dict):
            continue
        start_s = float(item.get("start_sec", 0.0))
        end_s = float(item.get("end_sec", start_s + 30.0))
        if end_s <= start_s:
            continue
        normalized.append(
            {
                "rank": int(item.get("rank", idx)),
                "start_sec": start_s,
                "end_sec": end_s,
                "vod_start_sec": float(item["vod_start_sec"]) if item.get("vod_start_sec") is not None else None,
                "duration_sec": round(end_s - start_s, 2),
                "score": float(item.get("score", 0.0)),
                "suggested_title": str(item.get("suggested_title") or item.get("title") or f"clip-{idx}"),
                "reason": str(item.get("reason") or ""),
            }
        )
    return normalized, meta


def compute_discord_bitrates(
    duration_sec: float,
    max_mb: float = 9.5,
    safety_factor: float = 0.90,
) -> tuple[int, int, float]:
    """Calculate (video_kbps, audio_kbps, estimated_mb) to stay reliably under max_mb."""
    dur = max(1.0, float(duration_sec))
    total_budget_kbps = (max_mb * 8192.0 * safety_factor) / dur

    if total_budget_kbps >= 700:
        audio_kbps = 96
    elif total_budget_kbps >= 350:
        audio_kbps = 64
    else:
        audio_kbps = 48

    video_kbps = int(max(180, min(3500, total_budget_kbps - audio_kbps)))
    # Include ~4% MP4 muxing overhead in size estimate
    estimated_mb = round(((video_kbps + audio_kbps) * dur * 1.04) / 8192.0, 2)
    return video_kbps, audio_kbps, estimated_mb


def resolve_output_dir(
    output_dir: Optional[Path],
    output_root: Optional[Path],
    meta: dict[str, Any],
    session_date: Optional[str] = None,
    session_num: Optional[int] = None,
    game: Optional[str] = None,
    source_id: Optional[str] = None,
) -> Path:
    """Resolve clips output directory using explicit --output-dir or canonical session folder naming."""
    if output_dir is not None:
        return output_dir

    sess = meta.get("session") if isinstance(meta, dict) and isinstance(meta.get("session"), dict) else {}
    resolved = build_session_metadata(
        session_date=session_date or sess.get("date"),
        session_num=session_num if session_num is not None else sess.get("session_num"),
        game=game or sess.get("game"),
        source_id=source_id or sess.get("source_id"),
        vod_url=sess.get("vod_url") or (meta.get("vod_url") if isinstance(meta, dict) else None),
        youtube_url=sess.get("youtube_url") or (meta.get("youtube_url") if isinstance(meta, dict) else None),
        title=sess.get("title") or (meta.get("title") if isinstance(meta, dict) else None),
    )
    folder_name = build_clips_dir_name(
        session_date=resolved.get("date"),
        session_num=resolved.get("session_num"),
        game=resolved.get("game"),
        source_id=resolved.get("source_id"),
    )
    if output_root is not None:
        return output_root / folder_name
    return Path(folder_name)


def build_clip_plans(
    highlights: list[dict[str, Any]],
    video_path: Path,
    output_dir: Path,
    preset: str = "discord",
    hq_mode: str = "copy",
    discord_passes: int = 2,
    max_mb: float = 9.5,
    top_n: int = 5,
    indices: Optional[list[int]] = None,
    min_score: Optional[float] = None,
    ffmpeg_bin: str = "ffmpeg",
    passlog_dir: Optional[Path] = None,
    timestamp_offset: float = 0.0,
) -> list[ClipPlan]:
    """Select target highlights and construct exact ffmpeg commands for each clip."""
    selected = list(highlights)
    if indices:
        idx_set = set(indices)
        selected = [h for h in selected if h["rank"] in idx_set]
    if min_score is not None:
        selected = [h for h in selected if h["score"] >= min_score]
    if not indices:
        selected = selected[: max(1, top_n)]

    plans: list[ClipPlan] = []
    null_sink = os.devnull  # "nul" on Windows, "/dev/null" on POSIX
    log_root = passlog_dir or Path(tempfile.gettempdir()) / "twitch_highlights_passlogs"

    for h in selected:
        rank = h["rank"]
        start_s = max(0.0, float(h["start_sec"]))
        end_s = float(h["end_sec"])
        dur = round(max(1.0, end_s - start_s), 2)
        title = h["suggested_title"]
        label_sec = h["vod_start_sec"] if h.get("vod_start_sec") is not None else (start_s + timestamp_offset)
        ts_slug = format_timestamp_slug(label_sec)
        name_slug = slugify(title, max_len=44)
        suffix_tag = "discord" if preset == "discord" else "hq"
        out_file = output_dir / f"{rank:02d}_{ts_slug}_{name_slug}_{suffix_tag}.mp4"

        commands: list[list[str]] = []
        v_kbps: Optional[int] = None
        a_kbps: Optional[int] = None
        est_mb: Optional[float] = None

        if preset == "discord":
            v_kbps, a_kbps, est_mb = compute_discord_bitrates(dur, max_mb=max_mb)
            maxrate = int(v_kbps * 1.2)
            bufsize = int(v_kbps * 2.0)
            vf_filter = "scale=-2:'min(720,ih)':flags=lanczos"

            if discord_passes == 2:
                passlog = str(log_root / f"clip_{rank:02d}_{ts_slug}")
                pass1 = [
                    ffmpeg_bin, "-y",
                    "-ss", f"{start_s:.2f}",
                    "-i", str(video_path),
                    "-t", f"{dur:.2f}",
                    "-vf", vf_filter,
                    "-r", "30",
                    "-c:v", "libx264",
                    "-b:v", f"{v_kbps}k",
                    "-maxrate", f"{maxrate}k",
                    "-bufsize", f"{bufsize}k",
                    "-pix_fmt", "yuv420p",
                    "-preset", "medium",
                    "-pass", "1",
                    "-passlogfile", passlog,
                    "-an",
                    "-f", "mp4",
                    null_sink,
                ]
                pass2 = [
                    ffmpeg_bin, "-y",
                    "-ss", f"{start_s:.2f}",
                    "-i", str(video_path),
                    "-t", f"{dur:.2f}",
                    "-vf", vf_filter,
                    "-r", "30",
                    "-c:v", "libx264",
                    "-b:v", f"{v_kbps}k",
                    "-maxrate", f"{maxrate}k",
                    "-bufsize", f"{bufsize}k",
                    "-pix_fmt", "yuv420p",
                    "-preset", "medium",
                    "-pass", "2",
                    "-passlogfile", passlog,
                    "-c:a", "aac",
                    "-b:a", f"{a_kbps}k",
                    "-ac", "2",
                    "-movflags", "+faststart",
                    str(out_file),
                ]
                commands = [pass1, pass2]
            else:
                one_pass = [
                    ffmpeg_bin, "-y",
                    "-ss", f"{start_s:.2f}",
                    "-i", str(video_path),
                    "-t", f"{dur:.2f}",
                    "-vf", vf_filter,
                    "-r", "30",
                    "-c:v", "libx264",
                    "-b:v", f"{v_kbps}k",
                    "-maxrate", f"{int(v_kbps * 1.15)}k",
                    "-bufsize", f"{int(v_kbps * 1.5)}k",
                    "-pix_fmt", "yuv420p",
                    "-preset", "fast",
                    "-c:a", "aac",
                    "-b:a", f"{a_kbps}k",
                    "-ac", "2",
                    "-movflags", "+faststart",
                    str(out_file),
                ]
                commands = [one_pass]
        elif preset == "hq":
            if hq_mode == "copy":
                cmd = [
                    ffmpeg_bin, "-y",
                    "-ss", f"{start_s:.2f}",
                    "-i", str(video_path),
                    "-t", f"{dur:.2f}",
                    "-c", "copy",
                    "-avoid_negative_ts", "make_zero",
                    "-movflags", "+faststart",
                    str(out_file),
                ]
            else:
                cmd = [
                    ffmpeg_bin, "-y",
                    "-ss", f"{start_s:.2f}",
                    "-i", str(video_path),
                    "-t", f"{dur:.2f}",
                    "-c:v", "libx264",
                    "-crf", "18",
                    "-preset", "medium",
                    "-pix_fmt", "yuv420p",
                    "-c:a", "aac",
                    "-b:a", "192k",
                    "-movflags", "+faststart",
                    str(out_file),
                ]
            commands = [cmd]
        else:
            raise ValueError(f"Unknown preset: {preset!r}")

        plans.append(
            ClipPlan(
                rank=rank,
                start_sec=start_s,
                end_sec=end_s,
                duration_sec=dur,
                title=title,
                score=h["score"],
                output_path=out_file,
                preset=preset,
                video_kbps=v_kbps,
                audio_kbps=a_kbps,
                estimated_mb=est_mb,
                commands=commands,
            )
        )

    return plans


def _format_cmd(cmd: list[str]) -> str:
    if os.name == "nt":
        return subprocess.list2cmdline(cmd)
    return " ".join(shlex.quote(arg) for arg in cmd)


def execute_plans(
    plans: list[ClipPlan],
    video_path: Path,
    max_mb: float = 9.5,
    dry_run: bool = False,
    ffmpeg_bin: str = "ffmpeg",
) -> list[dict[str, Any]]:
    """Run (or preview with dry_run=True) all planned ffmpeg clip cuts."""
    results: list[dict[str, Any]] = []

    if not dry_run:
        if not video_path.exists():
            raise FileNotFoundError(f"Source video not found: {video_path}")
        if shutil.which(ffmpeg_bin) is None:
            raise RuntimeError(
                f"ffmpeg binary {ffmpeg_bin!r} not found on PATH. "
                "Install ffmpeg (e.g. `winget install Gyan.FFmpeg`) or pass --dry-run to preview commands."
            )

    for plan in plans:
        size_note = (
            f" | target {plan.video_kbps}k/{plan.audio_kbps}k (~{plan.estimated_mb} MB)"
            if plan.preset == "discord"
            else f" | preset={plan.preset}"
        )
        print(
            f"[#{plan.rank:02d}] {format_timestamp(plan.start_sec)} -> {format_timestamp(plan.end_sec)} "
            f"({plan.duration_sec:.1f}s){size_note}"
        )
        print(f"      Title: {plan.title}")
        print(f"      Out:   {plan.output_path}")

        if dry_run:
            for idx, cmd in enumerate(plan.commands, start=1):
                prefix = f"      Pass {idx}: " if len(plan.commands) > 1 else "      Cmd:    "
                print(prefix + _format_cmd(cmd))
            results.append(
                {
                    "rank": plan.rank,
                    "output_path": str(plan.output_path),
                    "status": "dry_run",
                    "estimated_mb": plan.estimated_mb,
                    "commands": plan.commands,
                }
            )
            continue

        plan.output_path.parent.mkdir(parents=True, exist_ok=True)
        # Ensure passlog directory exists when using two-pass
        for cmd in plan.commands:
            if "-passlogfile" in cmd:
                pl_idx = cmd.index("-passlogfile") + 1
                Path(cmd[pl_idx]).parent.mkdir(parents=True, exist_ok=True)

        ok = True
        err_msg = ""
        for cmd in plan.commands:
            proc = subprocess.run(cmd, capture_output=True, text=True)
            if proc.returncode != 0:
                ok = False
                err_msg = proc.stderr.strip()[-400:]
                print(f"      ERROR: ffmpeg exited {proc.returncode}: {err_msg}", file=sys.stderr)
                break

        actual_mb: Optional[float] = None
        if ok and plan.output_path.exists():
            actual_mb = round(plan.output_path.stat().st_size / (1024 * 1024), 2)
            warn = f" (WARNING: exceeds {max_mb} MB!)" if (plan.preset == "discord" and actual_mb > max_mb) else ""
            print(f"      DONE: {actual_mb} MB{warn}")

        results.append(
            {
                "rank": plan.rank,
                "output_path": str(plan.output_path),
                "status": "ok" if ok else "error",
                "actual_mb": actual_mb,
                "estimated_mb": plan.estimated_mb,
                "error": err_msg,
            }
        )

    return results


def _parse_indices(raw: Optional[str]) -> Optional[list[int]]:
    if not raw:
        return None
    out: list[int] = []
    for part in raw.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            lo, hi = part.split("-", 1)
            out.extend(range(int(lo), int(hi) + 1))
        else:
            out.append(int(part))
    return out


def build_arg_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Cut ranked highlight clips using ffmpeg (Discord <9.5 MB or HQ presets)."
    )
    p.add_argument("--highlights", "-j", type=Path, required=True, help="Path to highlights.json manifest")
    p.add_argument("--video", "-i", type=Path, help="Source VOD video path (optional during --dry-run)")
    p.add_argument("--output-dir", "-o", type=Path, default=None, help="Explicit output directory for clips (overrides auto session folder naming)")
    p.add_argument("--output-root", type=Path, default=None, help="Parent directory for auto-named clips_YYYY-MM-DD_sNN_<game>_<source> folder")
    p.add_argument("--session-date", help="Real session date (YYYY-MM-DD) for auto folder naming")
    p.add_argument("--session-num", type=int, help="Megacampaign session/evening number (e.g. 24 -> s24)")
    p.add_argument("--game", help="Short game code (ir, ck3, eu4, vic2, vic3, hoi4, stellaris)")
    p.add_argument("--source-id", help="Source video ID or URL (e.g. yt-RvvHnFmSms0 or tw-2969149721)")
    p.add_argument("--timestamp-offset", type=float, default=0.0, help="Seconds offset added to filename timestamp when cutting a pre-trimmed segment")
    p.add_argument("--preset", choices=("discord", "hq"), default="discord", help="Encoding preset (default: discord)")
    p.add_argument("--hq-mode", choices=("copy", "reencode"), default="copy", help="HQ mode: fast stream copy or CRF 18 reencode")
    p.add_argument("--discord-passes", type=int, choices=(1, 2), default=2, help="Discord encoding passes: 2 (exact size) or 1 (faster)")
    p.add_argument("--max-mb", type=float, default=9.5, help="Target max file size in MB for discord preset (default: 9.5)")
    p.add_argument("--top", type=int, default=5, help="Number of top clips to cut (default: 5)")
    p.add_argument("--indices", help="Cut specific ranks instead of --top (e.g. '1,3,5' or '1-4')")
    p.add_argument("--min-score", type=float, help="Only cut highlights with score >= min-score")
    p.add_argument("--dry-run", action="store_true", help="Print planned clips & ffmpeg commands without executing")
    p.add_argument("--ffmpeg", default="ffmpeg", help="Path to ffmpeg executable (default: ffmpeg)")
    return p


def main(argv: Optional[list[str]] = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    args = build_arg_parser().parse_args(argv)
    highlights, meta = load_highlights_manifest(args.highlights)
    if not highlights:
        print("No highlights found in manifest.")
        return 0

    video_path = args.video
    if video_path is None:
        src_media = (meta.get("source") or {}).get("media") if isinstance(meta, dict) else None
        if src_media:
            video_path = Path(src_media)
        elif args.dry_run:
            video_path = Path("input_vod.mp4")
        else:
            print("Error: --video is required when not using --dry-run (or when manifest has no source.media).", file=sys.stderr)
            return 2

    resolved_out_dir = resolve_output_dir(
        output_dir=args.output_dir,
        output_root=args.output_root,
        meta=meta,
        session_date=args.session_date,
        session_num=args.session_num,
        game=args.game,
        source_id=args.source_id,
    )

    with tempfile.TemporaryDirectory(prefix="twitch_hl_pass_") as tmp_dir:
        plans = build_clip_plans(
            highlights=highlights,
            video_path=video_path,
            output_dir=resolved_out_dir,
            preset=args.preset,
            hq_mode=args.hq_mode,
            discord_passes=args.discord_passes,
            max_mb=args.max_mb,
            top_n=args.top,
            indices=_parse_indices(args.indices),
            min_score=args.min_score,
            ffmpeg_bin=args.ffmpeg,
            passlog_dir=Path(tmp_dir),
            timestamp_offset=args.timestamp_offset,
        )
        if not plans:
            print("No highlights matched the selection filters.")
            return 0

        results = execute_plans(
            plans=plans,
            video_path=video_path,
            max_mb=args.max_mb,
            dry_run=args.dry_run,
            ffmpeg_bin=args.ffmpeg,
        )

    errors = [r for r in results if r["status"] == "error"]
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
