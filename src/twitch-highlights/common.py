#!/usr/bin/env python3
"""Shared utilities for the Twitch & Video Highlights pipeline (stdlib-only)."""

from __future__ import annotations

import csv
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Optional

# Ukrainian / Cyrillic -> ASCII transliteration table for clean cross-platform filenames
_CYRILLIC_MAP = {
    "а": "a", "б": "b", "в": "v", "г": "h", "ґ": "g", "д": "d", "е": "e",
    "є": "ye", "ж": "zh", "з": "z", "и": "y", "і": "i", "ї": "yi", "й": "i",
    "к": "k", "л": "l", "м": "m", "н": "n", "о": "o", "п": "p", "р": "r",
    "с": "s", "т": "t", "у": "u", "ф": "f", "х": "kh", "ц": "ts", "ч": "ch",
    "ш": "sh", "щ": "shch", "ь": "", "ю": "yu", "я": "ya",
    "ё": "yo", "ы": "y", "э": "e", "ъ": "",
}


@dataclass
class Marker:
    position_sec: float
    description: str
    source: str = "marker"
    created_at: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "position_seconds": round(self.position_sec, 2),
            "timestamp": format_timestamp(self.position_sec),
            "description": self.description,
            "source": self.source,
            "created_at": self.created_at,
        }


@dataclass
class TranscriptSegment:
    start_sec: float
    end_sec: float
    text: str


def format_timestamp(seconds: float, include_ms: bool = False) -> str:
    """Format seconds as HH:MM:SS (or HH:MM:SS.mmm)."""
    sec = max(0.0, float(seconds))
    total_ms = int(round(sec * 1000))
    ms = total_ms % 1000
    total_s = total_ms // 1000
    h = total_s // 3600
    m = (total_s % 3600) // 60
    s = total_s % 60
    if include_ms:
        return f"{h:02d}:{m:02d}:{s:02d}.{ms:03d}"
    return f"{h:02d}:{m:02d}:{s:02d}"


def format_timestamp_slug(seconds: float) -> str:
    """Format seconds as 01h23m45s for filenames."""
    total_s = max(0, int(round(float(seconds))))
    h = total_s // 3600
    m = (total_s % 3600) // 60
    s = total_s % 60
    return f"{h:02d}h{m:02d}m{s:02d}s"


_HMS_RE = re.compile(
    r"^\s*(?:(?P<h>\d+):)?(?P<m>\d{1,2}):(?P<s>\d{1,2}(?:[.,]\d+)?)\s*$"
)
_UNIT_RE = re.compile(
    r"^\s*(?:(?P<h>\d+)h)?(?:(?P<m>\d+)m)?(?:(?P<s>\d+(?:\.\d+)?)s?)?\s*$",
    re.IGNORECASE,
)


def parse_timestamp(value: Any) -> float:
    """Parse seconds from int/float, HH:MM:SS(.mmm), MM:SS, 1h23m45s, or '123s'."""
    if isinstance(value, (int, float)):
        if value < 0:
            raise ValueError(f"Negative timestamp: {value}")
        return float(value)

    text = str(value).strip().strip("[]()")
    if not text:
        raise ValueError("Empty timestamp")

    # Plain number (optionally ending in 's')
    plain = text[:-1] if text.lower().endswith("s") and ":" not in text and "h" not in text.lower() and "m" not in text.lower() else text
    try:
        val = float(plain.replace(",", "."))
        if val < 0:
            raise ValueError(f"Negative timestamp: {value}")
        return val
    except ValueError:
        pass

    m = _HMS_RE.match(text)
    if m:
        h = int(m.group("h")) if m.group("h") else 0
        mins = int(m.group("m"))
        secs = float(m.group("s").replace(",", "."))
        return h * 3600.0 + mins * 60.0 + secs

    m_u = _UNIT_RE.match(text)
    if m_u and any(m_u.group(k) for k in ("h", "m", "s")):
        h = int(m_u.group("h") or 0)
        mins = int(m_u.group("m") or 0)
        secs = float(m_u.group("s") or 0.0)
        return h * 3600.0 + mins * 60.0 + secs

    raise ValueError(f"Unrecognized timestamp format: {value!r}")


def slugify(text: str, max_len: int = 48) -> str:
    """Convert a Ukrainian/English title into a safe ASCII filename slug."""
    if not text:
        return "clip"
    out_chars: list[str] = []
    for ch in text.lower():
        if ch in _CYRILLIC_MAP:
            out_chars.append(_CYRILLIC_MAP[ch])
        elif ch.isascii() and ch.isalnum():
            out_chars.append(ch)
        else:
            out_chars.append("-")
    slug = re.sub(r"-+", "-", "".join(out_chars)).strip("-")
    if len(slug) > max_len:
        slug = slug[:max_len].rstrip("-")
    return slug or "clip"


def _extract_marker_from_dict(item: dict[str, Any], default_source: str = "marker") -> Optional[Marker]:
    time_keys = ("position_seconds", "position_sec", "timestamp", "time", "offset", "offset_seconds", "seconds", "start_sec")
    text_keys = ("description", "text", "label", "note", "comment", "title")

    pos_val = None
    for k in time_keys:
        if k in item and item[k] not in (None, ""):
            pos_val = item[k]
            break
    if pos_val is None:
        return None

    try:
        pos_sec = parse_timestamp(pos_val)
    except ValueError:
        return None

    desc = ""
    for k in text_keys:
        if k in item and item[k] is not None:
            desc = str(item[k]).strip()
            if desc:
                break

    return Marker(
        position_sec=pos_sec,
        description=desc or "Stream Marker",
        source=str(item.get("source") or default_source),
        created_at=str(item.get("created_at") or ""),
    )


_NOTE_LINE_RE = re.compile(
    r"^\s*(?:[-*]\s*)?[\[\(]?(?P<ts>(?:\d+:)?\d{1,2}:\d{1,2}(?:[.,]\d+)?|\d+h(?:\d+m)?(?:\d+s)?|\d+m\d+s|\d+(?:\.\d+)?s)[\]\)]?(?:\s*[-–—:]\s*|\s+|$)(?P<desc>.*)$",
    re.IGNORECASE,
)


def load_markers(path: Path) -> list[Marker]:
    """Load Twitch Stream Markers or manual timestamp notes from JSON, CSV, or TXT/MD."""
    path = Path(path)
    suffix = path.suffix.lower()
    raw_text = path.read_text(encoding="utf-8-sig")
    markers: list[Marker] = []

    if suffix == ".json":
        data = json.loads(raw_text)
        if isinstance(data, list):
            for item in data:
                if isinstance(item, dict):
                    m = _extract_marker_from_dict(item)
                    if m:
                        markers.append(m)
        elif isinstance(data, dict):
            # Case 1: Normalized format {"markers": [...]}
            if isinstance(data.get("markers"), list):
                for item in data["markers"]:
                    if isinstance(item, dict):
                        m = _extract_marker_from_dict(item)
                        if m:
                            markers.append(m)
            # Case 2: Raw Twitch Helix API response {"data": [{"videos": [{"markers": [...]}]}]}
            elif isinstance(data.get("data"), list):
                for entry in data["data"]:
                    if not isinstance(entry, dict):
                        continue
                    videos = entry.get("videos")
                    if isinstance(videos, list):
                        for video in videos:
                            if not isinstance(video, dict):
                                continue
                            for raw_m in video.get("markers", []) or []:
                                if isinstance(raw_m, dict):
                                    m = _extract_marker_from_dict(raw_m, default_source="twitch_marker")
                                    if m:
                                        markers.append(m)
                    else:
                        m = _extract_marker_from_dict(entry, default_source="twitch_marker")
                        if m:
                            markers.append(m)
    elif suffix == ".csv":
        lines = [ln for ln in raw_text.splitlines() if ln.strip()]
        if lines:
            reader = csv.DictReader(lines)
            fieldnames_lower = {fn.strip().lower(): fn for fn in (reader.fieldnames or []) if fn}
            time_col = next(
                (fieldnames_lower[k] for k in ("position_seconds", "position_sec", "timestamp", "time", "offset", "seconds", "start") if k in fieldnames_lower),
                None,
            )
            desc_col = next(
                (fieldnames_lower[k] for k in ("description", "text", "note", "label", "comment", "title") if k in fieldnames_lower),
                None,
            )
            if time_col:
                for row in reader:
                    raw_t = (row.get(time_col) or "").strip()
                    if not raw_t:
                        continue
                    try:
                        pos_sec = parse_timestamp(raw_t)
                    except ValueError:
                        continue
                    desc = (row.get(desc_col) or "").strip() if desc_col else ""
                    markers.append(Marker(position_sec=pos_sec, description=desc or "Stream Marker", source="csv_marker"))
            else:
                # Headerless fallback: col0 = timestamp, col1 = description
                for row_list in csv.reader(lines):
                    if not row_list:
                        continue
                    try:
                        pos_sec = parse_timestamp(row_list[0])
                    except ValueError:
                        continue
                    desc = row_list[1].strip() if len(row_list) > 1 else ""
                    markers.append(Marker(position_sec=pos_sec, description=desc or "Stream Marker", source="csv_marker"))
    else:
        for line in raw_text.splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            m_line = _NOTE_LINE_RE.match(stripped)
            if not m_line:
                continue
            try:
                pos_sec = parse_timestamp(m_line.group("ts"))
            except ValueError:
                continue
            desc = (m_line.group("desc") or "").strip()
            markers.append(Marker(position_sec=pos_sec, description=desc or "Manual Marker", source="manual_note"))

    markers.sort(key=lambda m: m.position_sec)
    return markers


_TAG_RE = re.compile(r"<[^>]+>")
_TIMECODE_RANGE_RE = re.compile(
    r"(?P<start>(?:\d+:)?\d{1,2}:\d{1,2}(?:[.,]\d+)?)\s*-->\s*(?P<end>(?:\d+:)?\d{1,2}:\d{1,2}(?:[.,]\d+)?)"
)


def _clean_subtitle_text(lines: Iterable[str]) -> str:
    joined = " ".join(ln.strip() for ln in lines if ln.strip())
    cleaned = _TAG_RE.sub("", joined)
    return re.sub(r"\s+", " ", cleaned).strip()


def load_transcript(path: Path) -> list[TranscriptSegment]:
    """Load timestamped transcript segments from .srt, .vtt, or Whisper JSON."""
    path = Path(path)
    suffix = path.suffix.lower()
    raw = path.read_text(encoding="utf-8-sig")
    segments: list[TranscriptSegment] = []

    if suffix == ".json":
        data = json.loads(raw)
        items = data.get("segments", []) if isinstance(data, dict) else (data if isinstance(data, list) else [])
        for item in items:
            if not isinstance(item, dict):
                continue
            start_val = item.get("start", item.get("start_sec"))
            end_val = item.get("end", item.get("end_sec"))
            text = str(item.get("text") or "").strip()
            if start_val is None or not text:
                continue
            try:
                s = parse_timestamp(start_val)
                e = parse_timestamp(end_val) if end_val is not None else s + 3.0
            except ValueError:
                continue
            segments.append(TranscriptSegment(start_sec=s, end_sec=max(s, e), text=re.sub(r"\s+", " ", text)))
    elif suffix in (".srt", ".vtt"):
        # Parse cue blocks separated by blank lines
        blocks = re.split(r"\r?\n\s*\r?\n", raw.strip())
        for block in blocks:
            lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
            if not lines:
                continue
            first_upper = lines[0].upper()
            if first_upper.startswith(("WEBVTT", "NOTE", "STYLE", "REGION")):
                continue
            tc_idx = None
            tc_match = None
            for idx, ln in enumerate(lines):
                m = _TIMECODE_RANGE_RE.search(ln)
                if m:
                    tc_idx = idx
                    tc_match = m
                    break
            if tc_idx is None or tc_match is None:
                continue
            try:
                s = parse_timestamp(tc_match.group("start"))
                e = parse_timestamp(tc_match.group("end"))
            except ValueError:
                continue
            text = _clean_subtitle_text(lines[tc_idx + 1 :])
            if text:
                segments.append(TranscriptSegment(start_sec=s, end_sec=max(s, e), text=text))
    else:
        raise ValueError(f"Unsupported transcript format: {path.suffix} (use .srt, .vtt, or .json)")

    segments.sort(key=lambda seg: seg.start_sec)
    return segments


def extract_transcript_excerpt(
    segments: list[TranscriptSegment],
    start_sec: float,
    end_sec: float,
    max_chars: int = 450,
    include_timestamps: bool = False,
) -> str:
    """Return spoken text overlapping [start_sec, end_sec], truncated cleanly."""
    if not segments:
        return ""
    parts: list[str] = []
    for seg in segments:
        if seg.end_sec < start_sec:
            continue
        if seg.start_sec > end_sec:
            break
        if include_timestamps:
            parts.append(f"[{format_timestamp(seg.start_sec)}] {seg.text}")
        else:
            parts.append(seg.text)
    if not parts:
        return ""
    text = " ".join(parts)
    if len(text) > max_chars:
        text = text[: max_chars - 1].rstrip() + "…"
    return text
