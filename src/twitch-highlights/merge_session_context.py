#!/usr/bin/env python3
"""Combine CK3 save-diff JSON + Twitch highlights/markers + transcript into a single LLM prompt bundle.

Generates `session_bundle.md` so you can feed one clean Markdown context to an AI agent / Gemini
and produce both:
  1. A factual `EVENTS.md` session log (grounded in the CK3 save-diff facts)
  2. A lively, funny Discord Chronicle ("Хроніка сесії") weaving in Twitch moments & quotes.

Examples:
  python merge_session_context.py --save-diff session_diff.json --highlights highlights.json --output session_bundle.md
  python merge_session_context.py --save-diff session_diff.json --highlights highlights.json --markers markers.txt --transcript vod.srt -o session_bundle.md
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Optional
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from common import (  # noqa: E402
    Marker,
    TranscriptSegment,
    extract_transcript_excerpt,
    format_timestamp,
    format_timestamp_slug,
    load_markers,
    load_transcript,
)


def format_vod_timestamp_url(vod_url: str, start_sec: float) -> str:
    """Attach a clickable start-time query param cleanly for YouTube (&t=123s) or Twitch (?t=01h02m03s)."""
    url = vod_url.strip()
    if not url:
        return ""
    sec_int = max(0, int(round(start_sec)))
    parsed = urlparse(url)
    host = parsed.netloc.lower()
    if "youtube.com" in host or "youtu.be" in host:
        params = [(k, v) for k, v in parse_qsl(parsed.query, keep_blank_values=True) if k != "t"]
        params.append(("t", f"{sec_int}s"))
        return urlunparse(parsed._replace(query=urlencode(params)))
    # Twitch VOD / generic fallback
    params = [(k, v) for k, v in parse_qsl(parsed.query, keep_blank_values=True) if k != "t"]
    params.append(("t", format_timestamp_slug(sec_int)))
    return urlunparse(parsed._replace(query=urlencode(params)))


def _format_player_row(player: Any) -> str:
    if isinstance(player, str):
        return f"| {player} | — | — | — |"
    if not isinstance(player, dict):
        return f"| {player} | — | — | — |"

    curr = player.get("current") if isinstance(player.get("current"), dict) else player
    deltas = player.get("deltas") if isinstance(player.get("deltas"), dict) else {}

    name = str(
        player.get("player_name")
        or player.get("player")
        or player.get("name")
        or player.get("user")
        or "—"
    )
    ruler_base = str(curr.get("ruler") or curr.get("character") or curr.get("ruler_name") or "—")
    nick = str(curr.get("nickname") or "").strip()
    ruler = f'{ruler_base} "{nick}"' if nick and ruler_base != "—" else ruler_base
    realm = str(curr.get("realm") or curr.get("title") or curr.get("primary_title") or curr.get("country") or "—")

    # Collect compact notes / deltas if present
    notes_parts: list[str] = []
    pol = curr.get("political_status")
    if isinstance(pol, dict) and pol.get("status_uk"):
        liege_t = pol.get("liege_title")
        notes_parts.append(f"{pol['status_uk']} ({liege_t})" if liege_t else str(pol["status_uk"]))
    if curr.get("realm_size") is not None:
        rs = curr["realm_size"]
        rd = deltas.get("realm_size")
        rd_str = f" ({rd:+d})" if isinstance(rd, int) and rd != 0 else ""
        notes_parts.append(f"графств: {rs}{rd_str}")
    if curr.get("gold") is not None:
        gd = deltas.get("gold")
        gd_str = f" ({gd:+.0f})" if isinstance(gd, (int, float)) and round(gd) != 0 else ""
        notes_parts.append(f"золото: {curr['gold']:.0f}{gd_str}")
    for key in ("notes", "summary", "status", "changes", "realm_delta", "gold_delta", "counties_delta"):
        val = player.get(key)
        if val not in (None, "", [], {}):
            if isinstance(val, list):
                notes_parts.append("; ".join(str(x) for x in val[:4]))
            elif isinstance(val, dict):
                notes_parts.append(", ".join(f"{k}: {v}" for k, v in list(val.items())[:4]))
            else:
                notes_parts.append(str(val))
    notes = " | ".join(notes_parts) if notes_parts else "—"
    return f"| {name} | {ruler} | {realm} | {notes} |"


def _format_save_event(ev: Any) -> str:
    if isinstance(ev, str):
        return f"- {ev}"
    if not isinstance(ev, dict):
        return f"- {ev}"
    date = ev.get("date") or ev.get("in_game_date") or ev.get("year") or ""
    ev_type = ev.get("type") or ev.get("category") or ""
    actor = ev.get("actor") or ev.get("player") or ev.get("ruler") or ""
    desc = (
        ev.get("summary_uk")
        or ev.get("description")
        or ev.get("summary")
        or ev.get("text")
        or ev.get("title")
        or ""
    )
    if not desc:
        # Fallback: stringify remaining keys concisely
        extra = {k: v for k, v in ev.items() if k not in ("date", "in_game_date", "year", "type", "category")}
        desc = json.dumps(extra, ensure_ascii=False)

    prefix_parts: list[str] = []
    if date:
        prefix_parts.append(f"**{date}**")
    if ev_type:
        prefix_parts.append(f"`{ev_type}`")
    if actor and str(actor).lower() not in str(desc).lower():
        prefix_parts.append(f"({actor})")
    prefix = " ".join(prefix_parts)
    return f"- {prefix}: {desc}" if prefix else f"- {desc}"


def _build_transcript_digest(
    segments: list[TranscriptSegment],
    max_chars: int = 5000,
) -> str:
    """Create a compact chronological transcript digest within max_chars."""
    if not segments or max_chars <= 0:
        return ""
    total_len = sum(len(s.text) + 12 for s in segments)
    if total_len <= max_chars:
        return "\n".join(f"- `[{format_timestamp(s.start_sec)}]` {s.text}" for s in segments)

    # Sample evenly across the VOD timeline so start, middle, and end are represented
    target_lines = max(8, max_chars // 110)
    step = max(1, len(segments) // target_lines)
    lines: list[str] = []
    used_chars = 0
    for seg in segments[::step]:
        line = f"- `[{format_timestamp(seg.start_sec)}]` {seg.text[:160]}"
        if used_chars + len(line) + 1 > max_chars:
            break
        lines.append(line)
        used_chars += len(line) + 1
    return "\n".join(lines)


def build_session_bundle(
    save_diff: Optional[dict[str, Any]] = None,
    highlights_manifest: Optional[dict[str, Any]] = None,
    markers: Optional[list[Marker]] = None,
    transcript_segments: Optional[list[TranscriptSegment]] = None,
    top_highlights: int = 12,
    max_transcript_chars: int = 5000,
    session_title: Optional[str] = None,
    lang: str = "uk",
) -> str:
    """Render the unified Markdown prompt bundle for EVENTS.md + Discord Chronicle generation."""
    save_diff = save_diff or {}
    highlights = list((highlights_manifest or {}).get("highlights") or [])[:top_highlights]
    markers = markers or []
    transcript_segments = transcript_segments or []

    meta = save_diff.get("meta") if isinstance(save_diff.get("meta"), dict) else {}
    curr_save_name = str(meta.get("curr_save") or "")
    session_date = str(
        save_diff.get("session_date")
        or save_diff.get("date")
        or (Path(curr_save_name).stem if curr_save_name else "")
        or "Невідома дата"
    )
    in_game_range = ""
    if save_diff.get("in_game_dates"):
        in_game_range = str(save_diff["in_game_dates"])
    elif meta.get("prev_date") or meta.get("curr_date"):
        in_game_range = f"{meta.get('prev_date', '?')} → {meta.get('curr_date', '?')}"
    elif save_diff.get("start_date") or save_diff.get("end_date"):
        in_game_range = f"{save_diff.get('start_date', '?')} → {save_diff.get('end_date', '?')}"

    title = session_title or f"Сесія CK3 — {session_date}"
    if in_game_range and in_game_range not in title:
        title += f" ({in_game_range})"

    lines: list[str] = [f"# {title}", ""]

    # --- Prompt instructions for the LLM ---
    if lang == "en":
        lines.extend(
            [
                "## Prompt Instructions (Generate All Outputs in One Shot)",
                "Using the factual CK3 save-diff data AND the Twitch highlights / markers / quotes below, produce:",
                "1. **`EVENTS.md` Entry**: Concise, factual, chronologically structured bullets grounded strictly in the CK3 save-diff (do not invent dates, wars, or title transfers not present in the data).",
                "2. **Discord Chronicle**: An engaging, humorous post (~250-450 words) for our multiplayer Discord server that weaves the real in-game events together with the funniest Twitch reactions, stream markers, and spoken quotes (include `[HH:MM:SS]` VOD timestamps for top clips).",
                "3. **Stellaris Memory Vault Candidates (`game-7-stellaris/memory-vault/`)**: Pick **at most 2–3 standout items** (1–2 best Ukrainian stream quotes/memes with clickable links — prefer permanent YouTube `&t=...s` links from `src/twitch-highlights/archive/` over expiring Twitch VODs + 1 notable artifact, wonder, war, or AI boss from `vault_candidates`). Write descriptions in English and keep verbatim stream quotes in Ukrainian.",
                "",
            ]
        )
    else:
        lines.extend(
            [
                "## Інструкція для AI (згенеруй усі три блоки за один прохід)",
                "На основі **фактів із CK3 save-diff** та **моментів із Twitch (хайлайти, маркери, цитати)** нижче створи три блоки:",
                "1. **Запис для `EVENTS.md`**: чіткий, фактологічний, хронологічний список подій сесії (спирайся строго на факти з save-diff — не вигадуй дат, війн чи титулів, яких немає в даних).",
                "2. **Хроніка для Discord**: живий, дотепний і атмосферний підсумок сесії українською (~250–450 слів) для нашого мультиплеєрного Discord, де ігрові факти поєднані з найсмішнішими реакціями зі стріму, маркерами та цитатами гравців (додай таймкоди `[HH:MM:SS]` для найкращих кліпів).",
                "3. **Кандидати до Stellaris Memory Vault (`game-7-stellaris/memory-vault/`)**: відбери **максимум 2–3 найкрутіші елементи** (1–2 найсмішніші українські цитати зі стріму з клікабельним посиланням — пріоритетно постійне YouTube `&t=...s` із `src/twitch-highlights/archive/` замість тимчасового Twitch VOD + 1 знаковий артефакт, споруду, війну чи AI-гіганта з `vault_candidates`). Опис для Stellaris пиши англійською, а живі цитати зі стріму залишай українською в оригіналі.",
                "",
            ]
        )

    # --- Section 1: Save-diff Metadata & Players ---
    lines.append("## 1. Дані сесії та гравці (CK3 Save-Diff)")
    lines.append("")
    if save_diff:
        meta_bits: list[str] = [f"- **Дата сесії:** {session_date}"]
        if in_game_range:
            meta_bits.append(f"- **Ігрові дати:** {in_game_range}")
        if save_diff.get("session_number") is not None:
            meta_bits.append(f"- **Номер сесії:** #{save_diff['session_number']}")
        if save_diff.get("summary"):
            meta_bits.append(f"- **Короткий підсумок:** {save_diff['summary']}")
        lines.extend(meta_bits)
        lines.append("")

        players = save_diff.get("players") or []
        if players:
            lines.extend(
                [
                    "| Гравець | Правитель | Держава / Титул | Зміни / Примітки |",
                    "| --- | --- | --- | --- |",
                ]
            )
            if isinstance(players, dict):
                for p_name, p_info in players.items():
                    if isinstance(p_info, dict):
                        row_dict = {"player": p_name, **p_info}
                        lines.append(_format_player_row(row_dict))
                    else:
                        lines.append(f"| {p_name} | {p_info} | — | — |")
            elif isinstance(players, list):
                for p in players:
                    lines.append(_format_player_row(p))
            lines.append("")
    else:
        lines.append("_Save-diff JSON не надано — використовуються лише дані Twitch._")
        lines.append("")

    # --- Section 2: CK3 Save-Diff Events ---
    lines.append("## 2. Фактичні події з CK3 Save-Diff")
    lines.append("")
    events = save_diff.get("events") or []
    # Also pick up optional categorized lists if present in a save-diff schema
    extra_sections = [
        ("wars", "Війни"),
        ("deaths", "Смерті / Спадкування"),
        ("titles", "Титули та землі"),
        ("realm_changes", "Зміни кордонів"),
    ]
    has_any_events = bool(events)
    for ev in events:
        lines.append(_format_save_event(ev))

    for field_name, heading in extra_sections:
        sub_items = save_diff.get(field_name)
        if isinstance(sub_items, list) and sub_items:
            has_any_events = True
            lines.append("")
            lines.append(f"### {heading}")
            for item in sub_items:
                lines.append(_format_save_event(item))

    if not has_any_events:
        lines.append("_Подій у save-diff не знайдено._")
    lines.append("")

    # --- Section 3: Twitch / YouTube Stream Highlights ---
    lines.append("## 3. Топ хайлайти стріму (Twitch / YouTube)")
    lines.append("")
    manifest_session = (highlights_manifest or {}).get("session") or {}
    default_vod_url = str(
        (highlights_manifest or {}).get("youtube_url")
        or (highlights_manifest or {}).get("vod_url")
        or (manifest_session.get("vod_url") if isinstance(manifest_session, dict) else "")
        or ""
    ).strip()
    if highlights:
        for h in highlights:
            start_s = float(h.get("start_sec", 0.0))
            end_s = float(h.get("end_sec", start_s))
            peak_s = float(h.get("peak_sec", start_s))
            start_ts = h.get("start_ts") or format_timestamp(start_s)
            end_ts = h.get("end_ts") or format_timestamp(end_s)
            peak_ts = h.get("peak_ts") or format_timestamp(peak_s)
            title_h = h.get("suggested_title") or h.get("title") or "Момент"
            score = h.get("score", 0)
            reason = h.get("reason") or ""

            excerpt = str(h.get("transcript_excerpt") or "").strip()
            if not excerpt and transcript_segments:
                excerpt = extract_transcript_excerpt(transcript_segments, start_s, end_s, max_chars=360)

            item_vod_url = str(h.get("video_url") or h.get("vod_url") or default_vod_url).strip()
            if item_vod_url:
                link_label = "YT" if ("youtube.com" in item_vod_url.lower() or "youtu.be" in item_vod_url.lower()) else "VOD"
                vod_link = f" • [{link_label}]({format_vod_timestamp_url(item_vod_url, start_s)})"
            else:
                vod_link = ""
            lines.append(f"### #{h.get('rank', '?')} `{start_ts}–{end_ts}` (пік `{peak_ts}`, score {score}){vod_link} — {title_h}")
            if reason:
                lines.append(f"- **Чому цікаво:** {reason}")
            if h.get("markers"):
                lines.append(f"- **Маркери:** {' | '.join(str(m) for m in h['markers'])}")
            chat_sig = (h.get("signals") or {}).get("chat")
            if isinstance(chat_sig, dict) and chat_sig.get("sample_messages"):
                lines.append(f"- **Реакції чату:** {' / '.join(chat_sig['sample_messages'][:4])}")
            if excerpt:
                lines.append(f"- **Цитата:** «{excerpt}»")
            lines.append("")
    else:
        lines.append("_Файл `highlights.json` не надано або хайлайтів не знайдено._")
        lines.append("")

    # --- Section 4: Stream Markers Timeline ---
    if markers:
        lines.append("## 4. Повний список Stream Markers / Нотаток стріму")
        lines.append("")
        for m in markers:
            quote = ""
            if transcript_segments:
                q = extract_transcript_excerpt(transcript_segments, max(0.0, m.position_sec - 12.0), m.position_sec + 12.0, max_chars=180)
                if q:
                    quote = f" — «{q}»"
            lines.append(f"- `[{format_timestamp(m.position_sec)}]` **{m.description}**{quote}")
        lines.append("")

    # --- Section 5: Transcript Digest (if provided) ---
    if transcript_segments:
        digest = _build_transcript_digest(transcript_segments, max_chars=max_transcript_chars)
        if digest:
            lines.append("## 5. Оглядові фрагменти транскрипту")
            lines.append("")
            lines.append(digest)
            lines.append("")

    # --- Section 6: Stellaris Memory Vault Candidates (if present in save_diff) ---
    vc = save_diff.get("vault_candidates")
    if isinstance(vc, dict) and any(vc.values()):
        lines.append("## 6. Кандидати до Stellaris Memory Vault (CK3 Save)")
        lines.append("")
        arts = vc.get("artifacts") or []
        if arts:
            lines.append("### Артефакти гравців")
            for a in arts[:8]:
                p_tag = f" [`{a['player']}`]" if a.get("player") else ""
                lines.append(f"- **{a.get('name', '?')}** (`{a.get('rarity', '?')}`, q={a.get('quality', 0)}){p_tag} — {a.get('owner_name', '?')}")
            lines.append("")
        sbs = vc.get("special_buildings") or []
        if sbs:
            lines.append("### Особливі споруди / Святині")
            for sb in sbs[:6]:
                p_tag = f" [`{sb['player']}`]" if sb.get("player") else ""
                lines.append(f"- **{sb.get('building_label', sb.get('building_type', '?'))}** у {sb.get('location', '?')} ({sb.get('realm', '?')}){p_tag}")
            lines.append("")
        bdeaths = vc.get("bizarre_deaths") or []
        nicks = vc.get("nicknames") or []
        if nicks or bdeaths:
            lines.append("### Прізвиська та нетипові смерті")
            for n in nicks[:6]:
                lines.append(f"- 👑 `{n.get('player', '?')}`: **{n.get('ruler_name', '?')}**")
            for bd in bdeaths[:6]:
                lines.append(f"- 💀 `{bd.get('date', '?')}` `{bd.get('player', '?')}`: **{bd.get('ruler_name', '?')}** — {bd.get('death_reason_uk', bd.get('death_reason', '?'))}")
            lines.append("")
        ai_threats = vc.get("top_ai_threats") or []
        if ai_threats:
            lines.append("### Топ AI-гіганти (Fallen Empire / Marauder watch)")
            for t in ai_threats[:5]:
                lines.append(f"- **{t.get('realm', '?')}** ({t.get('counties', 0)} гр., ~{t.get('military_strength', 0)} військ) — {t.get('ruler_name', '?')}")
            lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def build_arg_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Merge CK3 save-diff JSON, Twitch highlights/markers, and transcript into session_bundle.md."
    )
    p.add_argument("--save-diff", type=Path, help="Path to CK3 save-diff JSON (session_date, players, events)")
    p.add_argument("--highlights", type=Path, help="Path to highlights.json from detect_highlights.py")
    p.add_argument("--markers", type=Path, help="Optional Twitch markers JSON/CSV or manual notes .txt")
    p.add_argument("--transcript", type=Path, help="Optional transcript (.srt, .vtt, or Whisper .json)")
    p.add_argument("--output", "-o", type=Path, default=Path("session_bundle.md"), help="Output Markdown bundle path")
    p.add_argument("--top-highlights", type=int, default=12, help="Max number of highlights to include (default: 12)")
    p.add_argument("--max-transcript-chars", type=int, default=5000, help="Max characters for transcript digest (default: 5000)")
    p.add_argument("--session-title", help="Optional custom title for the bundle")
    p.add_argument("--lang", choices=("uk", "en"), default="uk", help="Prompt instructions language (default: uk)")
    return p


def main(argv: Optional[list[str]] = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    args = build_arg_parser().parse_args(argv)
    if not any([args.save_diff, args.highlights, args.markers, args.transcript]):
        print("Error: Provide at least one input (--save-diff, --highlights, --markers, or --transcript).", file=sys.stderr)
        return 2

    save_diff = json.loads(args.save_diff.read_text(encoding="utf-8-sig")) if args.save_diff else None
    highlights_manifest = json.loads(args.highlights.read_text(encoding="utf-8-sig")) if args.highlights else None
    markers = load_markers(args.markers) if args.markers else None
    transcript_segments = load_transcript(args.transcript) if args.transcript else None

    md = build_session_bundle(
        save_diff=save_diff,
        highlights_manifest=highlights_manifest,
        markers=markers,
        transcript_segments=transcript_segments,
        top_highlights=args.top_highlights,
        max_transcript_chars=args.max_transcript_chars,
        session_title=args.session_title,
        lang=args.lang,
    )

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(md, encoding="utf-8")
    print(f"Wrote session context bundle ({len(md)} chars) -> {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
