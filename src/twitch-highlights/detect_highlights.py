#!/usr/bin/env python3
"""Multi-signal Twitch & VOD Highlight Detector (Python 3 stdlib + ffmpeg).

Combines up to 4 independent signals to find the funniest/most dramatic moments in
long (3-5 hour) CK3 multiplayer streams:
  1. Audio loudness / excitement spikes (per-second RMS via ffmpeg PCM pipe or native WAV)
  2. Twitch Stream Markers (Helix JSON, normalized JSON, CSV, or manual HH:MM:SS notes)
  3. Twitch Chat velocity & emote bursts (TwitchDownloaderCLI JSON)
  4. Timestamped transcript keywords & spoken quotes (.srt, .vtt, or Whisper JSON)

Outputs:
  - Ranked `highlights.json` manifest (ready for `cut_clips.py` and `merge_session_context.py`)
  - Optional compact `score_prompt.md` for AI/Gemini narrative re-ranking
"""

from __future__ import annotations

import argparse
import array
import datetime as dt
import json
import math
import re
import shutil
import statistics
import subprocess
import sys
import wave
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from common import (  # noqa: E402
    Marker,
    TranscriptSegment,
    build_session_metadata,
    extract_transcript_excerpt,
    format_timestamp,
    load_markers,
    load_transcript,
    parse_timestamp,
)

# --- Reaction Emotes & Chat Excitement Patterns ---

CHAT_REACTION_TOKENS = {
    # Twitch / BTTV / 7TV / FFZ / English reactions
    "kekw", "lul", "lulw", "omegalul", "pog", "pogchamp", "poggers", "pogu",
    "monkas", "monkaw", "pepelaugh", "sadge", "feelsbadman", "feelsgoodman",
    "clap", "ez", "gg", "rip", "f", "w", "l", "xd", "xdd", "lmao", "lmfao",
    "rofl", "wtf", "omg", "bruh", "copium", "based", "catjam", "huh", "icant",
    "kreygasm", "notlikethis", "biblethump", "wutface", "jebaited", "kapp", "kappa",
    "clip", "clipit", "clipped",
    # Ukrainian / Slavic chat reactions
    "кек", "кекв", "лол", "ор", "ору", "ржу", "жесть", "капець", "імба",
    "зрада", "ганьба", "гг", "база", "кліп", "кліпніть", "пхах", "ахах",
    "ахаха", "хаха", "хахаха", "ахахах", "ого", "шок", "лолшто",
}

_CHAT_LAUGH_RE = re.compile(
    r"(?:[ахп]{4,}|(?:ха){2,}|(?:ах){2,}|(?:he){2,}h|(?:ha){2,}|\?{3,}|!{3,}|d:)",
    re.IGNORECASE,
)

# --- Drama & CK3 MP Transcript Keywords (lowercase stem/substring -> weight) ---

DEFAULT_DRAMA_KEYWORDS: dict[str, float] = {
    # Explicit clip callouts & YouTube laughter tags (highest boost)
    "кліпніть": 3.0,
    "запиши кліп": 3.0,
    "зроби кліп": 3.0,
    "clip it": 3.0,
    "clip that": 3.0,
    "[сміх]": 2.6,
    "[laughter]": 2.6,
    "[аплодисменти]": 2.0,
    # CK3 / Grand Strategy drama (Ukrainian)
    "війна": 1.6,
    "війну": 1.6,
    "війни": 1.4,
    "зрада": 2.2,
    "зрадив": 2.2,
    "зрадник": 2.0,
    "халіфат": 1.7,
    "авантюрист": 1.8,
    "смерть": 1.6,
    "помер": 1.5,
    "вбив": 1.7,
    "вбили": 1.8,
    "убивство": 1.8,
    "замах": 1.8,
    "хрестовий": 2.0,
    "джихад": 1.9,
    "васал": 1.2,
    "повстання": 1.8,
    "бунт": 1.6,
    "імперія": 1.2,
    "візантія": 1.4,
    "орда": 1.5,
    "монгол": 1.6,
    "чума": 1.7,
    "тиран": 1.5,
    "капітуляція": 1.8,
    "розгром": 1.8,
    "перемога": 1.4,
    "поразка": 1.5,
    "заколот": 1.7,
    "страта": 1.8,
    "стратив": 1.8,
    "відлучення": 1.8,
    "єресь": 1.5,
    "банкрут": 1.6,
    "десинхрон": 1.7,
    "рассинхрон": 1.7,
    "виліт": 1.4,
    "баг": 1.2,
    "гг": 1.5,
    "кек": 1.3,
    "жесть": 1.4,
    "капець": 1.4,
    "офігеть": 1.5,
    "ніфіга": 1.4,
    "шо це": 1.3,
    "що це": 1.3,
    "як так": 1.3,
    # Imperator: Rome & Megacampaign drama (Ukrainian)
    "громадянська": 1.9,
    "цивілка": 1.9,
    "легіон": 1.4,
    "легіони": 1.5,
    "слони": 1.6,
    "карфаген": 1.5,
    "тускія": 1.3,
    "альбіон": 1.3,
    "скіфія": 1.3,
    "дакія": 1.3,
    "македонія": 1.3,
    "бельгія": 1.3,
    "іберія": 1.3,
    "мавританія": 1.3,
    "коаліція": 1.7,
    "штурм": 1.4,
    "флот": 1.3,
    "дипломатія": 1.3,
    "перемир'я": 1.4,
    "піпець": 1.5,
    "капітулюю": 1.8,
    "допоможіть": 1.6,
    "рятуйте": 1.6,
    "ахах": 1.4,
    "ржу": 1.5,
    "ору": 1.5,
    # English CK3 / MP drama
    "betrayal": 2.2,
    "betrayed": 2.2,
    "caliphate": 1.7,
    "adventurer": 1.8,
    "crusade": 2.0,
    "jihad": 1.9,
    "assassinated": 1.9,
    "murder": 1.7,
    "rebellion": 1.7,
    "vassal": 1.2,
    "plague": 1.6,
    "mongol": 1.6,
    "byzantium": 1.4,
    "excommunicated": 1.8,
    "desync": 1.7,
    "surrender": 1.6,
    "gg": 1.4,
    "no way": 1.5,
    "wtf": 1.5,
}


@dataclass
class SignalEvent:
    signal: str  # "audio" | "marker" | "chat" | "transcript"
    start_sec: float
    end_sec: float
    peak_sec: float
    intensity: float  # signal-native strength (e.g. z-score or keyword score)
    details: dict[str, Any] = field(default_factory=dict)


# =============================================================================
# Signal 1: Audio Loudness / Excitement Spikes
# =============================================================================


def rms_from_pcm16_bytes(pcm_bytes: bytes) -> float:
    """Compute normalized RMS (0.0 .. 1.0) from signed 16-bit little-endian PCM bytes."""
    n_bytes = len(pcm_bytes) - (len(pcm_bytes) % 2)
    if n_bytes <= 0:
        return 0.0
    samples = array.array("h")
    samples.frombytes(pcm_bytes[:n_bytes])
    if sys.byteorder == "big":
        samples.byteswap()
    n = len(samples)
    if n == 0:
        return 0.0
    sum_sq = sum(s * s for s in samples)
    return math.sqrt(sum_sq / n) / 32768.0


def _extract_wav_rms_native(wav_path: Path) -> list[float]:
    """Pure-stdlib per-second RMS extraction for uncompressed PCM WAV files."""
    with wave.open(str(wav_path), "rb") as wf:
        n_channels = wf.getnchannels()
        sampwidth = wf.getsampwidth()
        framerate = wf.getframerate()
        if sampwidth != 2:
            raise ValueError(f"Native WAV reader supports 16-bit PCM (got {sampwidth * 8}-bit); use ffmpeg.")
        if framerate <= 0:
            return []

        rms_list: list[float] = []
        while True:
            frames = wf.readframes(framerate)
            if not frames:
                break
            n_bytes = len(frames) - (len(frames) % (2 * n_channels))
            if n_bytes <= 0:
                break
            samples = array.array("h")
            samples.frombytes(frames[:n_bytes])
            if sys.byteorder == "big":
                samples.byteswap()
            n_samples = len(samples)
            if n_samples == 0:
                break
            # Root-mean-square across all channels in this 1-second slice
            sum_sq = sum(s * s for s in samples)
            rms_list.append(math.sqrt(sum_sq / n_samples) / 32768.0)
        return rms_list


def extract_audio_rms_per_second(
    media_path: Path,
    sample_rate: int = 8000,
    ffmpeg_bin: str = "ffmpeg",
) -> list[float]:
    """Extract per-second normalized audio RMS using native WAV reader or ffmpeg pipe."""
    media_path = Path(media_path)
    if not media_path.exists():
        raise FileNotFoundError(f"Media file not found: {media_path}")

    # Fast native path for standard 16-bit PCM WAV files (works even without ffmpeg)
    if media_path.suffix.lower() == ".wav":
        try:
            return _extract_wav_rms_native(media_path)
        except (wave.Error, ValueError):
            pass  # Fall back to ffmpeg for non-PCM or exotic WAVs

    if shutil.which(ffmpeg_bin) is None:
        raise RuntimeError(
            f"ffmpeg binary {ffmpeg_bin!r} not found on PATH. "
            "Install ffmpeg (e.g. `winget install Gyan.FFmpeg`) to analyze video/audio files, "
            "or pass a 16-bit PCM .wav file."
        )

    cmd = [
        ffmpeg_bin,
        "-v", "error",
        "-i", str(media_path),
        "-vn",
        "-ac", "1",
        "-ar", str(sample_rate),
        "-f", "s16le",
        "pipe:1",
    ]
    bytes_per_sec = sample_rate * 2
    rms_list: list[float] = []

    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    assert proc.stdout is not None
    assert proc.stderr is not None
    try:
        while True:
            chunk = proc.stdout.read(bytes_per_sec)
            if not chunk:
                break
            rms_list.append(rms_from_pcm16_bytes(chunk))
    finally:
        stderr_data = proc.stderr.read().decode("utf-8", errors="replace")
        ret = proc.wait()

    if ret != 0 and not rms_list:
        raise RuntimeError(f"ffmpeg failed (exit {ret}): {stderr_data.strip()}")
    return rms_list


def _rms_to_db(rms: float) -> float:
    return 20.0 * math.log10(max(rms, 1e-6))


def _rolling_median_mad(values: list[float], idx: int, half_win: int, active_floor: Optional[float] = None) -> tuple[float, float]:
    lo = max(0, idx - half_win)
    hi = min(len(values), idx + half_win + 1)
    window = values[lo:hi]
    if active_floor is not None:
        active = [v for v in window if v > active_floor]
        if len(active) >= max(5, len(window) // 6):
            window = active
    med = statistics.median(window)
    mad = statistics.median(abs(v - med) for v in window)
    return med, 1.4826 * mad


def detect_audio_spikes(
    rms_per_sec: list[float],
    window_sec: int = 120,
    z_threshold: float = 2.5,
    min_db: float = -35.0,
    bridge_gap_sec: int = 3,
) -> list[SignalEvent]:
    """Detect excitement/laughter audio spikes above rolling robust baseline."""
    if not rms_per_sec:
        return []

    db_series = [_rms_to_db(r) for r in rms_per_sec]
    half_win = max(10, window_sec // 2)
    flagged: list[tuple[int, float, float, float]] = []  # (sec, z, db, baseline_db)

    for sec, db_val in enumerate(db_series):
        if db_val < min_db:
            continue
        med, robust_std = _rolling_median_mad(db_series, sec, half_win, active_floor=-65.0)
        eff_std = max(robust_std, 2.5)  # 2.5 dB floor avoids false spikes on super-steady audio
        z = (db_val - med) / eff_std
        if z >= z_threshold:
            flagged.append((sec, z, db_val, med))

    if not flagged:
        return []

    # Group nearby flagged seconds into spike events
    events: list[SignalEvent] = []
    group: list[tuple[int, float, float, float]] = [flagged[0]]

    def _flush(grp: list[tuple[int, float, float, float]]) -> None:
        peak = max(grp, key=lambda x: (x[1], x[2]))
        events.append(
            SignalEvent(
                signal="audio",
                start_sec=float(grp[0][0]),
                end_sec=float(grp[-1][0] + 1),
                peak_sec=float(peak[0]),
                intensity=round(peak[1], 2),
                details={
                    "z_score": round(peak[1], 2),
                    "peak_db": round(peak[2], 1),
                    "baseline_db": round(peak[3], 1),
                    "spike_seconds": len(grp),
                },
            )
        )

    for item in flagged[1:]:
        if item[0] - group[-1][0] <= bridge_gap_sec:
            group.append(item)
        else:
            _flush(group)
            group = [item]
    _flush(group)
    return events


# =============================================================================
# Signal 3: Twitch Chat Velocity & Emote Spikes (TwitchDownloaderCLI JSON)
# =============================================================================


def load_twitch_chat(path: Path) -> list[dict[str, Any]]:
    """Load Twitch chat from TwitchDownloaderCLI JSON (or simplified JSON/NDJSON)."""
    path = Path(path)
    raw = path.read_text(encoding="utf-8-sig").strip()
    if not raw:
        return []

    raw_items: list[dict[str, Any]]
    if raw.startswith("{"):
        data = json.loads(raw)
        raw_items = list(data.get("comments") or data.get("messages") or [])
    elif raw.startswith("["):
        raw_items = json.loads(raw)
    else:
        raw_items = [json.loads(ln) for ln in raw.splitlines() if ln.strip()]

    parsed: list[dict[str, Any]] = []
    for item in raw_items:
        if not isinstance(item, dict):
            continue
        offset = item.get("content_offset_seconds", item.get("offset_seconds", item.get("timestamp", item.get("time"))))
        if offset is None:
            continue
        try:
            sec = parse_timestamp(offset)
        except ValueError:
            continue

        msg_obj = item.get("message")
        if isinstance(msg_obj, dict):
            body = str(msg_obj.get("body") or "")
            emoticon_count = len(msg_obj.get("emoticons") or [])
        else:
            body = str(item.get("body") or item.get("text") or item.get("message") or "")
            emoticon_count = 0

        commenter = item.get("commenter")
        author = ""
        if isinstance(commenter, dict):
            author = str(commenter.get("display_name") or commenter.get("name") or "")
        elif item.get("author"):
            author = str(item["author"])

        parsed.append(
            {
                "sec": sec,
                "body": body.strip(),
                "author": author,
                "emoticon_count": emoticon_count,
            }
        )

    parsed.sort(key=lambda c: c["sec"])
    return parsed


def _extract_chat_reactions(body: str) -> list[str]:
    hits: list[str] = []
    tokens = re.findall(r"[A-Za-zА-Яа-яІіЇїЄєҐґ0-9_]+|[?!]{3,}|D:", body)
    for tok in tokens:
        low = tok.lower()
        if low in CHAT_REACTION_TOKENS:
            hits.append(tok)
        elif _CHAT_LAUGH_RE.fullmatch(tok):
            hits.append(tok)
    return hits


def detect_chat_spikes(
    comments: list[dict[str, Any]],
    bin_sec: int = 5,
    window_sec: int = 120,
    z_threshold: float = 2.2,
    min_msgs: int = 4,
) -> list[SignalEvent]:
    """Detect Twitch chat velocity & reaction-emote spikes."""
    if not comments:
        return []

    max_sec = max(c["sec"] for c in comments)
    n_bins = int(max_sec // bin_sec) + 1

    bin_msgs: list[list[dict[str, Any]]] = [[] for _ in range(n_bins)]
    for c in comments:
        b = min(n_bins - 1, max(0, int(c["sec"] // bin_sec)))
        bin_msgs[b].append(c)

    scores: list[float] = []
    bin_stats: list[dict[str, Any]] = []
    for msgs in bin_msgs:
        msg_count = len(msgs)
        authors = {m["author"] for m in msgs if m["author"]}
        reaction_counter: Counter[str] = Counter()
        emote_hits = 0
        for m in msgs:
            reacts = _extract_chat_reactions(m["body"])
            if reacts:
                emote_hits += len(reacts)
                for r in reacts:
                    reaction_counter[r.upper() if r.isascii() else r.lower()] += 1
            elif m["emoticon_count"] > 0:
                emote_hits += min(m["emoticon_count"], 2)
        # Discount pure single-user spam slightly when author info is present
        author_factor = 1.0 if not authors else min(1.0, (len(authors) + 1) / max(2, msg_count * 0.6))
        excitement = (msg_count + 1.4 * emote_hits) * author_factor
        scores.append(excitement)
        bin_stats.append(
            {
                "msg_count": msg_count,
                "emote_hits": emote_hits,
                "unique_authors": len(authors),
                "top_reactions": reaction_counter,
                "msgs": msgs,
            }
        )

    half_win = max(4, (window_sec // bin_sec) // 2)
    flagged: list[tuple[int, float]] = []
    for idx, val in enumerate(scores):
        st = bin_stats[idx]
        if st["msg_count"] < min_msgs and st["emote_hits"] < min_msgs:
            continue
        med, robust_std = _rolling_median_mad(scores, idx, half_win)
        eff_std = max(robust_std, 2.0)
        z = (val - med) / eff_std
        if z >= z_threshold:
            flagged.append((idx, z))

    if not flagged:
        return []

    events: list[SignalEvent] = []
    group: list[tuple[int, float]] = [flagged[0]]

    def _flush(grp: list[tuple[int, float]]) -> None:
        peak_bin, peak_z = max(grp, key=lambda x: x[1])
        total_msgs = sum(bin_stats[b]["msg_count"] for b, _ in grp)
        total_emotes = sum(bin_stats[b]["emote_hits"] for b, _ in grp)
        combined_reacts: Counter[str] = Counter()
        samples: list[str] = []
        for b, _ in grp:
            combined_reacts.update(bin_stats[b]["top_reactions"])
            for m in bin_stats[b]["msgs"]:
                if m["body"] and len(samples) < 5:
                    samples.append(m["body"][:80])
        peak_rate = round(bin_stats[peak_bin]["msg_count"] / float(bin_sec), 2)
        events.append(
            SignalEvent(
                signal="chat",
                start_sec=float(grp[0][0] * bin_sec),
                end_sec=float((grp[-1][0] + 1) * bin_sec),
                peak_sec=float(peak_bin * bin_sec + bin_sec / 2.0),
                intensity=round(peak_z, 2),
                details={
                    "z_score": round(peak_z, 2),
                    "total_messages": total_msgs,
                    "peak_msgs_per_sec": peak_rate,
                    "emote_hits": total_emotes,
                    "top_emotes": [[k, v] for k, v in combined_reacts.most_common(4)],
                    "sample_messages": samples,
                },
            )
        )

    for item in flagged[1:]:
        if item[0] - group[-1][0] <= 2:
            group.append(item)
        else:
            _flush(group)
            group = [item]
    _flush(group)
    return events


# =============================================================================
# Signal 4: Transcript Keywords & Drama Scoring
# =============================================================================


def load_custom_keywords(path: Optional[Path]) -> dict[str, float]:
    keywords = dict(DEFAULT_DRAMA_KEYWORDS)
    if not path:
        return keywords
    text = Path(path).read_text(encoding="utf-8-sig")
    if Path(path).suffix.lower() == ".json":
        custom = json.loads(text)
        if isinstance(custom, dict):
            for k, v in custom.items():
                keywords[str(k).lower().strip()] = float(v)
    else:
        for line in text.splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if ":" in line:
                kw, wt = line.rsplit(":", 1)
                try:
                    keywords[kw.strip().lower()] = float(wt.strip())
                    continue
                except ValueError:
                    pass
            keywords[line.lower()] = 1.5
    return keywords


def score_text_keywords(text: str, keywords: dict[str, float]) -> tuple[float, list[str]]:
    """Score drama keywords in a Ukrainian/English transcript snippet."""
    low = text.lower()
    score = 0.0
    matched: list[str] = []
    for kw, wt in keywords.items():
        if not kw:
            continue
        if len(kw) <= 3 and kw.isascii():
            # Whole-word check for short ASCII tokens like 'gg', 'wtf'
            if re.search(rf"(?<!\w){re.escape(kw)}(?!\w)", low):
                score += wt
                matched.append(kw)
        else:
            if kw in low:
                score += wt
                matched.append(kw)
    return round(score, 2), matched


def detect_transcript_spikes(
    segments: list[TranscriptSegment],
    keywords: dict[str, float],
    min_cluster_score: float = 2.5,
    cluster_gap_sec: float = 12.0,
) -> list[SignalEvent]:
    """Detect high-drama keyword clusters in a timestamped transcript."""
    if not segments:
        return []

    scored_segs: list[tuple[TranscriptSegment, float, list[str]]] = []
    for seg in segments:
        sc, kws = score_text_keywords(seg.text, keywords)
        if sc > 0:
            scored_segs.append((seg, sc, kws))

    if not scored_segs:
        return []

    events: list[SignalEvent] = []
    cluster: list[tuple[TranscriptSegment, float, list[str]]] = [scored_segs[0]]

    def _flush(grp: list[tuple[TranscriptSegment, float, list[str]]]) -> None:
        total_sc = sum(x[1] for x in grp)
        if total_sc < min_cluster_score:
            return
        peak_seg = max(grp, key=lambda x: x[1])[0]
        all_kws: list[str] = []
        for _, _, kws in grp:
            for k in kws:
                if k not in all_kws:
                    all_kws.append(k)
        events.append(
            SignalEvent(
                signal="transcript",
                start_sec=grp[0][0].start_sec,
                end_sec=grp[-1][0].end_sec,
                peak_sec=(peak_seg.start_sec + peak_seg.end_sec) / 2.0,
                intensity=round(total_sc, 2),
                details={
                    "keyword_score": round(total_sc, 2),
                    "keywords": all_kws[:8],
                    "quote": peak_seg.text[:160],
                },
            )
        )

    for item in scored_segs[1:]:
        if item[0].start_sec - cluster[-1][0].end_sec <= cluster_gap_sec:
            cluster.append(item)
        else:
            _flush(cluster)
            cluster = [item]
    _flush(cluster)
    return events


# =============================================================================
# Multi-Signal Fusion, Merging, Padding & Manifest Generation
# =============================================================================


@dataclass
class FusionConfig:
    pre_sec: float = 20.0
    post_sec: float = 15.0
    merge_gap_sec: float = 12.0
    min_duration_sec: float = 10.0
    max_duration_sec: float = 90.0
    weight_audio: float = 1.5
    weight_marker: float = 4.0
    weight_chat: float = 2.0
    weight_transcript: float = 1.2
    synergy_bonus: float = 1.5
    top_n: int = 30
    media_duration_sec: Optional[float] = None


def _build_suggested_title(
    markers: list[str],
    keywords: list[str],
    chat_top_emotes: list[list[Any]],
    transcript_excerpt: str,
    signals_present: list[str],
    peak_sec: float,
) -> str:
    if markers:
        best = max(markers, key=len)
        if best.lower() not in ("stream marker", "manual marker"):
            return best[:80]
    if keywords:
        kw_label = ", ".join(keywords[:3]).capitalize()
        if "chat" in signals_present and chat_top_emotes:
            return f"{kw_label} ({chat_top_emotes[0][0]})"[:80]
        return f"Драма: {kw_label}"[:80]
    if chat_top_emotes:
        em = chat_top_emotes[0][0]
        return f"Реакція чату {em} @ {format_timestamp(peak_sec)}"
    if transcript_excerpt:
        first_sentence = re.split(r"[.!?]", transcript_excerpt)[0].strip()
        if len(first_sentence) >= 8:
            return first_sentence[:72]
    if "audio" in signals_present:
        return f"Гучна реакція @ {format_timestamp(peak_sec)}"
    return f"Момент @ {format_timestamp(peak_sec)}"


def _build_reason(signal_map: dict[str, Any], markers: list[str], keywords: list[str]) -> str:
    parts: list[str] = []
    if "marker" in signal_map:
        label = markers[0] if markers else "Stream Marker"
        parts.append(f"Marker: '{label[:45]}'")
    if "audio" in signal_map:
        a = signal_map["audio"]
        parts.append(f"Audio spike (z={a['z_score']}, {a['peak_db']} dBFS)")
    if "chat" in signal_map:
        c = signal_map["chat"]
        emote_txt = ""
        if c.get("top_emotes"):
            em, cnt = c["top_emotes"][0]
            emote_txt = f", {em} x{cnt}"
        parts.append(f"Chat surge ({c['peak_msgs_per_sec']} msg/s{emote_txt})")
    if "transcript" in signal_map or keywords:
        kws = keywords[:4]
        if kws:
            parts.append(f"Keywords: {', '.join(kws)}")
    return " + ".join(parts) if parts else "Detected activity"


def fuse_and_rank_highlights(
    events: list[SignalEvent],
    transcript_segments: list[TranscriptSegment],
    keywords: dict[str, float],
    cfg: FusionConfig,
) -> list[dict[str, Any]]:
    """Cluster multi-signal events, pad, resolve overlaps, attach quotes, and rank."""
    if not events:
        return []

    sorted_events = sorted(events, key=lambda e: (e.start_sec, e.peak_sec))

    # Step 1: Cluster raw events separated by <= merge_gap_sec
    clusters: list[list[SignalEvent]] = []
    cur_cluster: list[SignalEvent] = [sorted_events[0]]
    cur_end = sorted_events[0].end_sec

    for ev in sorted_events[1:]:
        if ev.start_sec <= cur_end + cfg.merge_gap_sec:
            cur_cluster.append(ev)
            cur_end = max(cur_end, ev.end_sec)
        else:
            clusters.append(cur_cluster)
            cur_cluster = [ev]
            cur_end = ev.end_sec
    clusters.append(cur_cluster)

    # Step 2: Score each cluster and compute padded window
    candidates: list[dict[str, Any]] = []
    for cl in clusters:
        by_sig: dict[str, list[SignalEvent]] = {}
        for ev in cl:
            by_sig.setdefault(ev.signal, []).append(ev)

        signal_details: dict[str, Any] = {}
        score = 0.0
        weighted_peaks: list[tuple[float, float]] = []  # (weight, peak_sec)

        if "audio" in by_sig:
            best_a = max(by_sig["audio"], key=lambda e: e.intensity)
            contrib = cfg.weight_audio * min(best_a.intensity / 2.5, 3.0)
            score += contrib
            signal_details["audio"] = {**best_a.details, "contribution": round(contrib, 2)}
            weighted_peaks.append((contrib * 1.2, best_a.peak_sec))

        markers_list: list[str] = []
        if "marker" in by_sig:
            ms = by_sig["marker"]
            markers_list = [str(m.details.get("description") or "Stream Marker") for m in ms]
            contrib = cfg.weight_marker * (1.0 + 0.25 * (len(ms) - 1))
            score += contrib
            signal_details["marker"] = {"count": len(ms), "descriptions": markers_list, "contribution": round(contrib, 2)}
            weighted_peaks.append((contrib * 1.5, ms[0].peak_sec))

        chat_top_emotes: list[list[Any]] = []
        chat_summary: dict[str, Any] = {}
        if "chat" in by_sig:
            best_c = max(by_sig["chat"], key=lambda e: e.intensity)
            contrib = cfg.weight_chat * min(best_c.intensity / 2.2, 3.0)
            score += contrib
            chat_top_emotes = list(best_c.details.get("top_emotes") or [])
            chat_summary = {**best_c.details, "contribution": round(contrib, 2)}
            signal_details["chat"] = chat_summary
            weighted_peaks.append((contrib * 1.1, best_c.peak_sec))

        kw_list: list[str] = []
        if "transcript" in by_sig:
            best_t = max(by_sig["transcript"], key=lambda e: e.intensity)
            contrib = cfg.weight_transcript * min(best_t.intensity / 2.5, 2.5)
            score += contrib
            for ev in by_sig["transcript"]:
                for k in ev.details.get("keywords", []):
                    if k not in kw_list:
                        kw_list.append(k)
            signal_details["transcript"] = {**best_t.details, "keywords": kw_list[:8], "contribution": round(contrib, 2)}
            weighted_peaks.append((contrib, best_t.peak_sec))

        # Synergy bonus when multiple independent signals corroborate the moment
        n_signals = len(by_sig)
        if n_signals >= 2:
            synergy = cfg.synergy_bonus * (n_signals - 1)
            score += synergy
            signal_details["synergy_bonus"] = round(synergy, 2)

        peak_sec = max(weighted_peaks, key=lambda x: x[0])[1] if weighted_peaks else cl[0].peak_sec
        raw_start = min(e.start_sec for e in cl)
        raw_end = max(e.end_sec for e in cl)

        start_sec = max(0.0, raw_start - cfg.pre_sec)
        end_sec = raw_end + cfg.post_sec
        if cfg.media_duration_sec is not None:
            end_sec = min(end_sec, cfg.media_duration_sec)

        # Enforce max_duration centered proportionally around peak_sec
        if end_sec - start_sec > cfg.max_duration_sec:
            pre_ratio = cfg.pre_sec / max(1.0, cfg.pre_sec + cfg.post_sec)
            start_sec = max(0.0, peak_sec - cfg.max_duration_sec * pre_ratio)
            end_sec = start_sec + cfg.max_duration_sec
            if cfg.media_duration_sec is not None and end_sec > cfg.media_duration_sec:
                end_sec = cfg.media_duration_sec
                start_sec = max(0.0, end_sec - cfg.max_duration_sec)

        # Enforce min_duration
        if end_sec - start_sec < cfg.min_duration_sec:
            deficit = cfg.min_duration_sec - (end_sec - start_sec)
            start_sec = max(0.0, start_sec - deficit / 2.0)
            end_sec = start_sec + cfg.min_duration_sec
            if cfg.media_duration_sec is not None:
                end_sec = min(end_sec, cfg.media_duration_sec)

        candidates.append(
            {
                "start_sec": round(start_sec, 2),
                "end_sec": round(end_sec, 2),
                "peak_sec": round(peak_sec, 2),
                "score": round(score, 2),
                "signals": signal_details,
                "markers": markers_list,
                "chat_top_emotes": chat_top_emotes,
                "keywords": kw_list,
            }
        )

    # Step 3: Resolve overlapping padded windows cleanly
    candidates.sort(key=lambda c: c["start_sec"])
    resolved: list[dict[str, Any]] = []
    for cand in candidates:
        if not resolved:
            resolved.append(cand)
            continue
        prev = resolved[-1]
        if cand["start_sec"] < prev["end_sec"]:
            combined_span = max(prev["end_sec"], cand["end_sec"]) - prev["start_sec"]
            if combined_span <= cfg.max_duration_sec:
                # Merge overlapping windows into one cohesive clip
                prev["end_sec"] = round(max(prev["end_sec"], cand["end_sec"]), 2)
                if cand["score"] > prev["score"]:
                    prev["peak_sec"] = cand["peak_sec"]
                prev["score"] = round(max(prev["score"], cand["score"]) + 0.35 * min(prev["score"], cand["score"]), 2)
                for sig_k, sig_v in cand["signals"].items():
                    if sig_k not in prev["signals"]:
                        prev["signals"][sig_k] = sig_v
                for m in cand["markers"]:
                    if m not in prev["markers"]:
                        prev["markers"].append(m)
                for kw in cand["keywords"]:
                    if kw not in prev["keywords"]:
                        prev["keywords"].append(kw)
                if not prev["chat_top_emotes"] and cand["chat_top_emotes"]:
                    prev["chat_top_emotes"] = cand["chat_top_emotes"]
            else:
                # Split cleanly at the midpoint between peaks so clips do not duplicate footage
                mid = round((prev["peak_sec"] + cand["peak_sec"]) / 2.0, 2)
                mid = max(prev["start_sec"] + cfg.min_duration_sec, min(cand["end_sec"] - cfg.min_duration_sec, mid))
                if mid > prev["start_sec"] and mid < cand["end_sec"]:
                    prev["end_sec"] = round(mid, 2)
                    cand["start_sec"] = round(mid, 2)
                resolved.append(cand)
        else:
            resolved.append(cand)

    # Step 4: Attach transcript quotes & contextual keyword boosts, finalize fields
    final_list: list[dict[str, Any]] = []
    for item in resolved:
        excerpt = extract_transcript_excerpt(transcript_segments, item["start_sec"], item["end_sec"], max_chars=420)
        if excerpt and "transcript" not in item["signals"]:
            kw_sc, extra_kws = score_text_keywords(excerpt, keywords)
            if kw_sc > 0:
                boost = round(min(kw_sc * 0.4, 2.0), 2)
                item["score"] = round(item["score"] + boost, 2)
                for k in extra_kws:
                    if k not in item["keywords"]:
                        item["keywords"].append(k)
                item["signals"]["transcript_context"] = {"keyword_score": kw_sc, "keywords": extra_kws[:6], "boost": boost}

        sig_names = [k for k in item["signals"].keys() if k != "synergy_bonus"]
        suggested_title = _build_suggested_title(
            markers=item["markers"],
            keywords=item["keywords"],
            chat_top_emotes=item["chat_top_emotes"],
            transcript_excerpt=excerpt,
            signals_present=sig_names,
            peak_sec=item["peak_sec"],
        )
        reason = _build_reason(item["signals"], item["markers"], item["keywords"])

        final_list.append(
            {
                "start_sec": item["start_sec"],
                "end_sec": item["end_sec"],
                "duration_sec": round(max(0.0, item["end_sec"] - item["start_sec"]), 2),
                "peak_sec": item["peak_sec"],
                "start_ts": format_timestamp(item["start_sec"]),
                "end_ts": format_timestamp(item["end_sec"]),
                "peak_ts": format_timestamp(item["peak_sec"]),
                "score": item["score"],
                "signals": item["signals"],
                "markers": item["markers"],
                "keywords": item["keywords"],
                "transcript_excerpt": excerpt,
                "suggested_title": suggested_title,
                "reason": reason,
            }
        )

    final_list.sort(key=lambda h: (-h["score"], h["start_sec"]))
    top_highlights = final_list[: cfg.top_n]
    for rank, h in enumerate(top_highlights, start=1):
        h["rank"] = rank
    return top_highlights


def export_llm_score_prompt(
    highlights: list[dict[str, Any]],
    output_path: Path,
    source_name: str = "",
    max_candidates: int = 30,
) -> str:
    """Export a compact Markdown prompt for Gemini / AI Agent narrative clip selection."""
    chosen = highlights[:max_candidates]
    lines: list[str] = [
        "# AI Відбір Найкращих Кліпів зі Стріму CK3",
        "",
        "## Задача",
        "Ти — режисер монтажу та хронікер мультиплеєрної мегакампанії Crusader Kings 3.",
        "Нижче наведено кандидатів на хайлайти, автоматично знайдених за сплесками звуку (сміх/крики у Discord), маркерами стрімера, чатом Twitch та транскриптом.",
        "",
        "Вибери **5–8 абсолютно найкращих, найсмішніших або найдраматичніших кліпів** (які реально хочеться скинути у Discord або залити як Shorts).",
        "Для кожного обраного кліпу:",
        "1. Дай влучну, живу українську назву (`suggested_title`).",
        "2. За потреби уточни `start_sec` та `end_sec` (бажано 15–55 сек для Discord <9.5 MB).",
        "3. Поясни в 1 реченні, чому це топ-момент (`reason`).",
        "",
        "Поверни результат у форматі JSON, сумісному з `cut_clips.py`:",
        "```json",
        '{',
        '  "highlights": [',
        '    {"rank": 1, "start_sec": 1234.0, "end_sec": 1275.0, "peak_sec": 1255.0, "score": 10.0, "suggested_title": "Коротка смішна назва", "reason": "Чому це варто вирізати"}',
        '  ]',
        '}',
        "```",
        "",
        f"## Кандидати ({len(chosen)} шт.){f' — {source_name}' if source_name else ''}",
        "",
    ]

    for h in chosen:
        lines.append(
            f"### #{h['rank']} [{h['start_ts']} – {h['end_ts']}] "
            f"(peak {h['peak_ts']}, {h['duration_sec']:.0f}s, score {h['score']})"
        )
        lines.append(f"- **Попередня назва:** {h['suggested_title']}")
        lines.append(f"- **Сигнали:** {h['reason']}")
        if h.get("markers"):
            lines.append(f"- **Маркери:** {' | '.join(h['markers'])}")
        chat_sig = h.get("signals", {}).get("chat")
        if isinstance(chat_sig, dict) and chat_sig.get("sample_messages"):
            samples = " / ".join(chat_sig["sample_messages"][:4])
            lines.append(f"- **Чат:** {samples}")
        if h.get("transcript_excerpt"):
            lines.append(f"- **Цитата:** \"{h['transcript_excerpt']}\"")
        lines.append(f"- **Межі (sec):** `start_sec={h['start_sec']}`, `end_sec={h['end_sec']}`, `peak_sec={h['peak_sec']}`")
        lines.append("")

    content = "\n".join(lines)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(content, encoding="utf-8")
    return content


def run_detection(
    media_path: Optional[Path] = None,
    markers_path: Optional[Path] = None,
    chat_path: Optional[Path] = None,
    transcript_path: Optional[Path] = None,
    keywords_path: Optional[Path] = None,
    cfg: Optional[FusionConfig] = None,
    audio_z: float = 2.5,
    audio_min_db: float = -35.0,
    audio_window: int = 120,
    chat_z: float = 2.2,
    chat_min_msgs: int = 4,
    ffmpeg_bin: str = "ffmpeg",
    session_meta: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    """Run full multi-signal highlight detection and return the manifest dictionary."""
    cfg = cfg or FusionConfig()
    keywords = load_custom_keywords(keywords_path)
    all_events: list[SignalEvent] = []
    signals_used: list[str] = []
    media_duration: Optional[float] = cfg.media_duration_sec

    if media_path:
        rms_series = extract_audio_rms_per_second(media_path, ffmpeg_bin=ffmpeg_bin)
        if rms_series:
            media_duration = float(len(rms_series))
            audio_events = detect_audio_spikes(
                rms_series,
                window_sec=audio_window,
                z_threshold=audio_z,
                min_db=audio_min_db,
            )
            all_events.extend(audio_events)
            signals_used.append("audio")

    if markers_path:
        markers = load_markers(markers_path)
        for m in markers:
            all_events.append(
                SignalEvent(
                    signal="marker",
                    start_sec=max(0.0, m.position_sec - 5.0),
                    end_sec=m.position_sec + 5.0,
                    peak_sec=m.position_sec,
                    intensity=1.0,
                    details={"description": m.description, "source": m.source},
                )
            )
        if markers:
            signals_used.append("marker")

    if chat_path:
        comments = load_twitch_chat(chat_path)
        if comments:
            chat_events = detect_chat_spikes(
                comments,
                z_threshold=chat_z,
                min_msgs=chat_min_msgs,
            )
            all_events.extend(chat_events)
            signals_used.append("chat")

    transcript_segments: list[TranscriptSegment] = []
    if transcript_path:
        transcript_segments = load_transcript(transcript_path)
        if transcript_segments:
            tr_events = detect_transcript_spikes(transcript_segments, keywords)
            all_events.extend(tr_events)
            signals_used.append("transcript")

    cfg.media_duration_sec = media_duration
    highlights = fuse_and_rank_highlights(all_events, transcript_segments, keywords, cfg)

    result = {
        "schema_version": "1.0",
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "source": {
            "media": str(media_path) if media_path else None,
            "markers": str(markers_path) if markers_path else None,
            "chat": str(chat_path) if chat_path else None,
            "transcript": str(transcript_path) if transcript_path else None,
            "media_duration_sec": media_duration,
        },
        "params": {
            "pre_sec": cfg.pre_sec,
            "post_sec": cfg.post_sec,
            "merge_gap_sec": cfg.merge_gap_sec,
            "min_duration_sec": cfg.min_duration_sec,
            "max_duration_sec": cfg.max_duration_sec,
            "audio_z": audio_z,
            "chat_z": chat_z,
        },
        "signals_used": signals_used,
        "raw_event_count": len(all_events),
        "total_highlights": len(highlights),
        "highlights": highlights,
    }
    if session_meta:
        result["session"] = session_meta
    return result


def build_arg_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Detect interesting/funny/dramatic moments in Twitch VODs using multi-signal scoring."
    )
    p.add_argument("--media", type=Path, help="Path to VOD video or audio file (.mp4, .mkv, .m4a, .wav, ...)")
    p.add_argument("--markers", type=Path, help="Twitch markers JSON/CSV or manual timestamp notes .txt")
    p.add_argument("--chat", type=Path, help="TwitchDownloaderCLI chat JSON file")
    p.add_argument("--transcript", type=Path, help="Timestamped transcript (.srt, .vtt, or Whisper .json)")
    p.add_argument("--keywords-file", type=Path, help="Optional extra drama keywords file (.txt or .json)")
    p.add_argument("--output", "-o", type=Path, default=Path("highlights.json"), help="Output highlights JSON path")
    p.add_argument("--export-prompt", type=Path, help="Optional path to export compact LLM scoring prompt (e.g. score_prompt.md)")

    p.add_argument("--pre", type=float, default=20.0, help="Seconds of padding before event (default: 20)")
    p.add_argument("--post", type=float, default=15.0, help="Seconds of padding after event (default: 15)")
    p.add_argument("--merge-gap", type=float, default=12.0, help="Merge raw events within N seconds (default: 12)")
    p.add_argument("--min-duration", type=float, default=10.0, help="Minimum clip duration in seconds (default: 10)")
    p.add_argument("--max-duration", type=float, default=90.0, help="Maximum clip duration in seconds (default: 90)")
    p.add_argument("--top", type=int, default=30, help="Keep top N ranked highlights (default: 30)")

    p.add_argument("--audio-z", type=float, default=2.5, help="Audio spike z-score threshold (default: 2.5)")
    p.add_argument("--audio-min-db", type=float, default=-35.0, help="Minimum peak dBFS for audio spikes (default: -35.0)")
    p.add_argument("--audio-window", type=int, default=120, help="Rolling baseline window for audio in seconds (default: 120)")
    p.add_argument("--chat-z", type=float, default=2.2, help="Chat surge z-score threshold (default: 2.2)")
    p.add_argument("--chat-min-msgs", type=int, default=4, help="Minimum messages in 5s bin for chat spikes (default: 4)")

    p.add_argument("--weight-audio", type=float, default=1.5)
    p.add_argument("--weight-marker", type=float, default=4.0)
    p.add_argument("--weight-chat", type=float, default=2.0)
    p.add_argument("--weight-transcript", type=float, default=1.2)
    p.add_argument("--ffmpeg", default="ffmpeg", help="Path to ffmpeg executable (default: ffmpeg)")
    p.add_argument("--session-date", help="Real session date (YYYY-MM-DD) stored in manifest for auto clip folder naming")
    p.add_argument("--session-num", type=int, help="Megacampaign session/evening number (e.g. 24)")
    p.add_argument("--game", help="Short game code (ir, ck3, eu4, vic2, vic3, hoi4, stellaris)")
    p.add_argument("--vod-url", help="Twitch or YouTube VOD URL stored in session metadata")
    p.add_argument("--title", help="Stream title (used to auto-infer game code and session number)")
    return p


def main(argv: Optional[list[str]] = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    args = build_arg_parser().parse_args(argv)
    if not any([args.media, args.markers, args.chat, args.transcript]):
        print("Error: Provide at least one input signal (--media, --markers, --chat, or --transcript).", file=sys.stderr)
        return 2

    cfg = FusionConfig(
        pre_sec=args.pre,
        post_sec=args.post,
        merge_gap_sec=args.merge_gap,
        min_duration_sec=args.min_duration,
        max_duration_sec=args.max_duration,
        weight_audio=args.weight_audio,
        weight_marker=args.weight_marker,
        weight_chat=args.weight_chat,
        weight_transcript=args.weight_transcript,
        top_n=args.top,
    )

    session_meta = build_session_metadata(
        session_date=args.session_date,
        session_num=args.session_num,
        game=args.game,
        vod_url=args.vod_url,
        title=args.title,
    )

    manifest = run_detection(
        media_path=args.media,
        markers_path=args.markers,
        chat_path=args.chat,
        transcript_path=args.transcript,
        keywords_path=args.keywords_file,
        cfg=cfg,
        audio_z=args.audio_z,
        audio_min_db=args.audio_min_db,
        audio_window=args.audio_window,
        chat_z=args.chat_z,
        chat_min_msgs=args.chat_min_msgs,
        ffmpeg_bin=args.ffmpeg,
        session_meta=session_meta or None,
    )

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        f"Detected {manifest['total_highlights']} highlights "
        f"(signals: {', '.join(manifest['signals_used']) or 'none'}) -> {args.output}"
    )

    for h in manifest["highlights"][:5]:
        print(f"  #{h['rank']} [{h['start_ts']}-{h['end_ts']}] score={h['score']} | {h['suggested_title']}")

    if args.export_prompt:
        src_name = args.media.name if args.media else (args.markers.name if args.markers else "")
        export_llm_score_prompt(manifest["highlights"], args.export_prompt, source_name=src_name)
        print(f"Exported LLM scoring prompt -> {args.export_prompt}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
