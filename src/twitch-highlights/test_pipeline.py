#!/usr/bin/env python3
"""Automated self-test suite for the Twitch & Video Highlights pipeline (stdlib unittest).

Run:
  python test_pipeline.py
"""

from __future__ import annotations

import array
import json
import math
import subprocess
import sys
import tempfile
import unittest
import wave
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import archive_youtube as ay  # noqa: E402
import build_compilation as bc  # noqa: E402
import common  # noqa: E402
import cut_clips  # noqa: E402
import detect_highlights as dh  # noqa: E402
import fetch_twitch_markers as ftm  # noqa: E402
import merge_session_context as msc  # noqa: E402
import search_archive as sa  # noqa: E402


def _write_synthetic_wav(path: Path, duration_sec: int, spikes: dict[int, float], sample_rate: int = 8000) -> None:
    """Create a 16-bit mono PCM WAV with calm baseline (~-32 dBFS) and loud bursts (~-6 dBFS)."""
    base_amp = 900  # ~ -31 dBFS
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        for sec in range(duration_sec):
            amp = int(spikes.get(sec, base_amp))
            freq = 440.0 if sec in spikes else 220.0
            samples = array.array(
                "h",
                (
                    max(-32767, min(32767, int(amp * math.sin(2.0 * math.pi * freq * i / sample_rate))))
                    for i in range(sample_rate)
                ),
            )
            wf.writeframes(samples.tobytes())


class TestCommonUtilities(unittest.TestCase):
    def test_timestamp_roundtrip_and_parsing(self) -> None:
        self.assertEqual(common.format_timestamp(3725), "01:02:05")
        self.assertEqual(common.format_timestamp_slug(3725), "01h02m05s")
        self.assertAlmostEqual(common.parse_timestamp("01:02:05"), 3725.0)
        self.assertAlmostEqual(common.parse_timestamp("02:05.500"), 125.5)
        self.assertAlmostEqual(common.parse_timestamp("1h2m5s"), 3725.0)
        self.assertAlmostEqual(common.parse_timestamp("90s"), 90.0)

    def test_slugify_ukrainian(self) -> None:
        slug = common.slugify("Зрада васала! Хрестовий похід (КЕКВ)")
        self.assertEqual(slug, "zrada-vasala-khrestovyi-pokhid-kekv")
        self.assertTrue(slug.isascii())


class TestAudioSignal(unittest.TestCase):
    def test_pcm16_rms_math(self) -> None:
        # Constant amplitude 16384 -> RMS should be exactly 0.5
        buf = array.array("h", [16384] * 1000).tobytes()
        self.assertAlmostEqual(dh.rms_from_pcm16_bytes(buf), 0.5, places=4)
        self.assertEqual(dh.rms_from_pcm16_bytes(b""), 0.0)

    def test_synthetic_wav_spike_detection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            wav_path = Path(tmp) / "synthetic_vod.wav"
            # 180s audio with loud bursts at 45-47s and 130-132s
            spikes = {45: 18000, 46: 22000, 47: 16000, 130: 20000, 131: 24000}
            _write_synthetic_wav(wav_path, duration_sec=180, spikes=spikes)

            rms_series = dh.extract_audio_rms_per_second(wav_path)
            self.assertEqual(len(rms_series), 180)
            self.assertGreater(rms_series[46], rms_series[10] * 10)

            events = dh.detect_audio_spikes(rms_series, window_sec=90, z_threshold=2.5, min_db=-30.0)
            self.assertEqual(len(events), 2)
            peaks = sorted(int(e.peak_sec) for e in events)
            self.assertIn(peaks[0], (45, 46, 47))
            self.assertIn(peaks[1], (130, 131))


class TestChatSignal(unittest.TestCase):
    def test_twitch_downloader_cli_chat_spikes(self) -> None:
        comments = []
        # Steady background chat: 1 msg every 10s over 240s
        for sec in range(0, 240, 10):
            comments.append(
                {
                    "content_offset_seconds": sec,
                    "commenter": {"display_name": f"viewer_{sec % 5}"},
                    "message": {"body": "nice game", "emoticons": []},
                }
            )
        # Huge laugh/emote burst at 100-104s
        burst_msgs = [
            ("u1", "KEKW KEKW KEKW"),
            ("u2", "OMEGALUL ЗРАДА"),
            ("u3", "LULW ахахахаха"),
            ("u4", "??? що це було"),
            ("u5", "KEKW кліпніть це"),
            ("u6", "F у чат"),
            ("u7", "PogChamp гг"),
        ]
        for idx, (user, body) in enumerate(burst_msgs):
            comments.append(
                {
                    "content_offset_seconds": 100.0 + idx * 0.5,
                    "commenter": {"display_name": user},
                    "message": {"body": body, "emoticons": [{"_id": "1"}]},
                }
            )

        with tempfile.TemporaryDirectory() as tmp:
            chat_path = Path(tmp) / "chat.json"
            chat_path.write_text(json.dumps({"comments": comments}), encoding="utf-8")

            loaded = dh.load_twitch_chat(chat_path)
            self.assertEqual(len(loaded), len(comments))

            events = dh.detect_chat_spikes(loaded, bin_sec=5, window_sec=120, z_threshold=2.2, min_msgs=4)
            self.assertEqual(len(events), 1)
            self.assertGreaterEqual(events[0].peak_sec, 98.0)
            self.assertLessEqual(events[0].peak_sec, 107.0)
            self.assertGreater(events[0].details["emote_hits"], 5)


class TestMarkersAndTranscriptParsing(unittest.TestCase):
    def test_marker_formats_json_csv_txt_and_helix(self) -> None:
        helix_payload = {
            "data": [
                {
                    "user_name": "HostPlayer",
                    "videos": [
                        {
                            "video_id": "999",
                            "markers": [
                                {"id": "m1", "position_seconds": 46, "description": "Васал зрадив під час облоги", "created_at": "2026-07-12T19:00:46Z"},
                                {"id": "m2", "position_seconds": 210, "description": "Халіфат розпався", "created_at": "2026-07-12T19:03:30Z"},
                            ],
                        }
                    ],
                }
            ]
        }
        norm = ftm.normalize_helix_markers(helix_payload)
        self.assertEqual(len(norm), 2)
        self.assertEqual(norm[0]["timestamp"], "00:00:46")

        with tempfile.TemporaryDirectory() as tmp:
            p_json = Path(tmp) / "helix.json"
            p_json.write_text(json.dumps(helix_payload), encoding="utf-8")
            self.assertEqual(len(common.load_markers(p_json)), 2)

            p_csv = Path(tmp) / "markers.csv"
            p_csv.write_text("timestamp,description\n00:01:30,Смішний баг\n00:05:00,Хрестовий похід\n", encoding="utf-8")
            m_csv = common.load_markers(p_csv)
            self.assertEqual(len(m_csv), 2)
            self.assertAlmostEqual(m_csv[0].position_sec, 90.0)

            p_txt = Path(tmp) / "notes.txt"
            p_txt.write_text("# comment\n00:02:15 - Авантюрист захопив столицю\n[1:00:00] ГГ ВП\n", encoding="utf-8")
            m_txt = common.load_markers(p_txt)
            self.assertEqual(len(m_txt), 2)
            self.assertAlmostEqual(m_txt[1].position_sec, 3600.0)

    def test_transcript_srt_vtt_whisper_json(self) -> None:
        srt_text = (
            "1\n00:00:42,000 --> 00:00:48,000\nО ні, це зрада! Васал оголосив війну!\n\n"
            "2\n00:02:05,000 --> 00:02:10,500\nКліпніть це, халіфат щойно впав!\n"
        )
        vtt_text = (
            "WEBVTT\n\n"
            "00:00:42.000 --> 00:00:48.000 align:start\n<i>О ні, це зрада!</i>\n"
        )
        whisper_json = {
            "segments": [
                {"start": 42.0, "end": 48.0, "text": "О ні, це зрада! Васал оголосив війну!"},
            ]
        }
        with tempfile.TemporaryDirectory() as tmp:
            p_srt = Path(tmp) / "t.srt"
            p_vtt = Path(tmp) / "t.vtt"
            p_js = Path(tmp) / "t.json"
            p_srt.write_text(srt_text, encoding="utf-8")
            p_vtt.write_text(vtt_text, encoding="utf-8")
            p_js.write_text(json.dumps(whisper_json, ensure_ascii=False), encoding="utf-8")

            segs_srt = common.load_transcript(p_srt)
            self.assertEqual(len(segs_srt), 2)
            self.assertIn("зрада", segs_srt[0].text.lower())

            segs_vtt = common.load_transcript(p_vtt)
            self.assertEqual(len(segs_vtt), 1)
            self.assertEqual(segs_vtt[0].text, "О ні, це зрада!")

            segs_js = common.load_transcript(p_js)
            self.assertEqual(len(segs_js), 1)

            tr_events = dh.detect_transcript_spikes(segs_srt, dh.DEFAULT_DRAMA_KEYWORDS)
            self.assertEqual(len(tr_events), 2)


class TestEndToEndFusionCuttingAndMerge(unittest.TestCase):
    def test_overlap_merging_and_max_duration_cap(self) -> None:
        # Two events 25s apart -> padded windows [30, 75] and [55, 100] overlap -> combined 70s <= max_duration 80s -> merge!
        events = [
            dh.SignalEvent(signal="marker", start_sec=50.0, end_sec=55.0, peak_sec=52.0, intensity=1.0, details={"description": "Перший удар"}),
            dh.SignalEvent(signal="audio", start_sec=75.0, end_sec=80.0, peak_sec=77.0, intensity=4.0, details={"z_score": 4.0, "peak_db": -8.0, "baseline_db": -28.0, "spike_seconds": 5}),
        ]
        merged = dh.fuse_and_rank_highlights(
            events,
            transcript_segments=[],
            keywords=dh.DEFAULT_DRAMA_KEYWORDS,
            cfg=dh.FusionConfig(pre_sec=20.0, post_sec=15.0, merge_gap_sec=10.0, max_duration_sec=80.0),
        )
        self.assertEqual(len(merged), 1)
        self.assertLessEqual(merged[0]["duration_sec"], 80.0)
        self.assertIn("marker", merged[0]["signals"])
        self.assertIn("audio", merged[0]["signals"])

        # Same events with strict max_duration=45s -> cannot merge into 70s, must split without overlap
        split = dh.fuse_and_rank_highlights(
            events,
            transcript_segments=[],
            keywords=dh.DEFAULT_DRAMA_KEYWORDS,
            cfg=dh.FusionConfig(pre_sec=20.0, post_sec=15.0, merge_gap_sec=10.0, max_duration_sec=45.0),
        )
        self.assertEqual(len(split), 2)
        by_start = sorted(split, key=lambda h: h["start_sec"])
        self.assertLessEqual(by_start[0]["end_sec"], by_start[1]["start_sec"] + 0.01)
        for h in split:
            self.assertLessEqual(h["duration_sec"], 45.0)

    def test_full_pipeline_fusion_cut_dry_run_and_session_bundle(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_str:
            tmp = Path(tmp_str)

            # 1. Synthetic WAV with 2 loud spikes: at 50s (corroborated by marker+chat+transcript) and 140s (audio only)
            wav_path = tmp / "vod.wav"
            _write_synthetic_wav(wav_path, duration_sec=200, spikes={50: 21000, 51: 23000, 140: 19000, 141: 20000})

            # 2. Manual markers (52s overlaps 50s spike; 65s is nearby to test overlap merging)
            markers_path = tmp / "markers.txt"
            markers_path.write_text("00:00:52 Зрада васала в прямому ефірі\n", encoding="utf-8")

            # 3. Chat JSON spiking at 50-54s
            chat_comments = [
                {"content_offset_seconds": s, "commenter": {"display_name": f"v{s%3}"}, "message": {"body": "ok"}}
                for s in range(0, 200, 10)
            ]
            for i in range(7):
                chat_comments.append(
                    {
                        "content_offset_seconds": 50.0 + i * 0.4,
                        "commenter": {"display_name": f"chat_{i}"},
                        "message": {"body": "KEKW ОМЕГАЛУЛ ЗРАДА!!!"},
                    }
                )
            chat_path = tmp / "chat.json"
            chat_path.write_text(json.dumps({"comments": chat_comments}, ensure_ascii=False), encoding="utf-8")

            # 4. Transcript SRT
            srt_path = tmp / "vod.srt"
            srt_path.write_text(
                "1\n00:00:46,000 --> 00:00:55,000\nО ні, це зрада! Мій васал оголосив війну просто під час хрестового походу!\n\n"
                "2\n00:02:18,000 --> 00:02:23,000\nАхаха, це був найсмішніший десинхрон.\n",
                encoding="utf-8",
            )

            # 5. Run detection + prompt export
            manifest = dh.run_detection(
                media_path=wav_path,
                markers_path=markers_path,
                chat_path=chat_path,
                transcript_path=srt_path,
                cfg=dh.FusionConfig(pre_sec=20.0, post_sec=15.0, max_duration_sec=60.0),
            )
            self.assertEqual(set(manifest["signals_used"]), {"audio", "marker", "chat", "transcript"})
            highlights = manifest["highlights"]
            self.assertGreaterEqual(len(highlights), 2)

            # Top-ranked highlight must be the multi-signal moment around 50s
            top = highlights[0]
            self.assertEqual(top["rank"], 1)
            self.assertLessEqual(abs(top["peak_sec"] - 51.0), 5.0)
            self.assertGreater(top["score"], highlights[1]["score"])
            self.assertIn("audio", top["signals"])
            self.assertIn("marker", top["signals"])
            self.assertIn("chat", top["signals"])
            self.assertIn("synergy_bonus", top["signals"])
            self.assertIn("зрада", top["transcript_excerpt"].lower())
            self.assertLessEqual(top["duration_sec"], 60.0)

            # Verify no two clips overlap
            by_start = sorted(highlights, key=lambda h: h["start_sec"])
            for a, b in zip(by_start, by_start[1:]):
                self.assertLessEqual(a["end_sec"], b["start_sec"] + 0.01)

            hl_path = tmp / "highlights.json"
            hl_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

            prompt_path = tmp / "score_prompt.md"
            prompt_md = dh.export_llm_score_prompt(highlights, prompt_path, source_name="vod.wav")
            self.assertTrue(prompt_path.exists())
            self.assertIn("Зрада васала", prompt_md)

            # 6. Test cut_clips.py --dry-run (Discord 2-pass and HQ copy)
            loaded_hl, _ = cut_clips.load_highlights_manifest(hl_path)
            discord_plans = cut_clips.build_clip_plans(
                loaded_hl,
                video_path=Path("fake_vod.mp4"),
                output_dir=tmp / "clips",
                preset="discord",
                discord_passes=2,
                max_mb=9.5,
                top_n=2,
            )
            self.assertEqual(len(discord_plans), 2)
            for pl in discord_plans:
                self.assertEqual(len(pl.commands), 2)  # two-pass
                self.assertIsNotNone(pl.estimated_mb)
                self.assertLessEqual(pl.estimated_mb, 9.5)
                self.assertIn("libx264", pl.commands[1])

            hq_plans = cut_clips.build_clip_plans(
                loaded_hl,
                video_path=Path("fake_vod.mp4"),
                output_dir=tmp / "clips",
                preset="hq",
                hq_mode="copy",
                top_n=1,
            )
            self.assertEqual(len(hq_plans), 1)
            self.assertIn("copy", hq_plans[0].commands[0])

            # Test CLI invocation of cut_clips.py --dry-run
            proc = subprocess.run(
                [sys.executable, str(SCRIPT_DIR / "cut_clips.py"), "--highlights", str(hl_path), "--preset", "discord", "--dry-run"],
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertIn("Pass 1:", proc.stdout)
            self.assertIn("Pass 2:", proc.stdout)

            # 7. Test merge_session_context.py with synthetic CK3 save-diff JSON (including vault_candidates & vod_url)
            manifest["vod_url"] = "https://www.twitch.tv/videos/999888777"
            hl_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
            save_diff = {
                "session_date": "2026-07-19",
                "in_game_dates": "1088-03-01 → 1112-09-14",
                "players": [
                    {"player": "Ostap", "ruler": "King Yaroslav II", "realm": "Kingdom of Ruthenia", "notes": "+4 counties"},
                    {"player": "Taras", "ruler": "Basileus Alexios", "realm": "Byzantine Empire", "notes": "Lost Antioch"},
                ],
                "events": [
                    {"date": "1091-06-12", "type": "war", "description": "Перший Хрестовий похід за Єрусалим"},
                    {"date": "1095-11-03", "type": "rebellion", "description": "Повстання галицького васала під час війни"},
                ],
                "vault_candidates": {
                    "artifacts": [
                        {"name": "Arverus' Battle-Axe", "rarity": "illustrious", "quality": 108, "player": "Ostap", "owner_name": "King Yaroslav II"},
                    ],
                    "top_ai_threats": [
                        {"realm": "Abbasid Hegemony", "counties": 435, "military_strength": 3600, "ruler_name": "Caliph Mahdi"},
                    ],
                },
            }
            save_diff_path = tmp / "save_diff.json"
            save_diff_path.write_text(json.dumps(save_diff, ensure_ascii=False, indent=2), encoding="utf-8")

            bundle_path = tmp / "session_bundle.md"
            proc_merge = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT_DIR / "merge_session_context.py"),
                    "--save-diff", str(save_diff_path),
                    "--highlights", str(hl_path),
                    "--markers", str(markers_path),
                    "--transcript", str(srt_path),
                    "--output", str(bundle_path),
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertIn("Wrote session context bundle", proc_merge.stdout)
            bundle_md = bundle_path.read_text(encoding="utf-8")
            self.assertIn("2026-07-19", bundle_md)
            self.assertIn("Kingdom of Ruthenia", bundle_md)
            self.assertIn("Перший Хрестовий похід", bundle_md)
            self.assertIn("Зрада васала", bundle_md)
            self.assertIn("EVENTS.md", bundle_md)
            self.assertIn("Stellaris Memory Vault", bundle_md)
            self.assertIn("Arverus' Battle-Axe", bundle_md)
            self.assertIn("https://www.twitch.tv/videos/999888777?t=", bundle_md)


class TestSessionNamingAndArchiveTools(unittest.TestCase):
    def test_session_metadata_and_folder_naming(self) -> None:
        meta = common.build_session_metadata(
            session_date="20260912",
            youtube_url="https://www.youtube.com/watch?v=RvvHnFmSms0",
            title="Paradox Megacampaign — Imperator: Rome - вечір #11",
        )
        self.assertEqual(meta["date"], "2026-09-12")
        self.assertEqual(meta["session_num"], 11)
        self.assertEqual(meta["game"], "ir")
        self.assertEqual(meta["source_id"], "yt-RvvHnFmSms0")

        folder = common.build_clips_dir_name(
            session_date=meta["date"],
            session_num=meta["session_num"],
            game=meta["game"],
            source_id=meta["source_id"],
        )
        self.assertEqual(folder, "clips_2026-09-12_s11_ir_yt-RvvHnFmSms0")

        # cut_clips.resolve_output_dir auto-uses manifest session block when --output-dir is omitted
        resolved = cut_clips.resolve_output_dir(
            output_dir=None,
            output_root=Path("out_root"),
            meta={"session": meta},
        )
        self.assertEqual(resolved, Path("out_root") / "clips_2026-09-12_s11_ir_yt-RvvHnFmSms0")

    def test_vtt_rolling_caption_deduplication(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vtt = Path(tmp) / "sample.vtt"
            vtt.write_text(
                "WEBVTT\n\n"
                "00:00:10.000 --> 00:00:12.000\n"
                "Карфаген має бути\n\n"
                "00:00:12.000 --> 00:00:12.010\n"
                "Карфаген має бути\n\n"
                "00:00:12.010 --> 00:00:15.000\n"
                "Карфаген має бути зруйнований сьогодні\n\n",
                encoding="utf-8",
            )
            segs = common.load_transcript(vtt, deduplicate=True)
            self.assertEqual(len(segs), 2)
            self.assertEqual(segs[0].text, "Карфаген має бути")
            self.assertEqual(segs[1].text, "зруйнований сьогодні")

    def test_archive_search_and_compilation_dry_run(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_str:
            tmp = Path(tmp_str)
            rec = {
                "video_id": "RvvHnFmSms0",
                "session_slug": "2026-09-12_s11_ir_yt-RvvHnFmSms0",
                "date": "2026-09-12",
                "session_num": 11,
                "game": "ir",
                "title": "Paradox Megacampaign — Imperator: Rome - вечір #11",
                "url": "https://www.youtube.com/watch?v=RvvHnFmSms0",
                "duration_sec": 14826.0,
                "caption_lang": "uk-orig",
                "segment_count": 2,
            }
            segs = [
                common.TranscriptSegment(100.0, 104.0, "Ізраїль отримав незалежність"),
                common.TranscriptSegment(104.0, 108.0, "Пообіцяли дружбу навіки з Албіоном"),
            ]
            j_rel, t_rel = ay.write_transcript_files(tmp, rec["session_slug"], rec, segs)
            rec["transcript_json"] = j_rel
            rec["transcript_txt"] = t_rel
            manifest = {
                "schema_version": "1.0",
                "updated_at": "2026-12-29T00:00:00+00:00",
                "playlist": {"id": "PLTEST", "title": "Test"},
                "archived_count": 1,
                "unavailable_count": 0,
                "videos": [rec],
                "unavailable": [],
            }
            (tmp / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
            md = ay.render_archive_index_md(manifest)
            self.assertIn("RvvHnFmSms0", md)

            hits = sa.search_transcripts(tmp, "незалежність", game="ir", session_num=11)
            self.assertEqual(len(hits), 1)
            self.assertIn("t=97s", hits[0]["youtube_link"])
            self.assertIn("дружбу навіки", hits[0]["context"])

            # Test build_compilation.py --dry-run
            comp_manifest = tmp / "comp.json"
            comp_manifest.write_text(
                json.dumps(
                    {
                        "title": "Best of Imperator",
                        "clips": [
                            {
                                "rank": 1,
                                "video_id": "RvvHnFmSms0",
                                "session_label": "Вечір #11 (2026-09-12)",
                                "start_sec": 95.0,
                                "end_sec": 125.0,
                                "title": "Ізраїль та Албіон",
                            },
                            {
                                "rank": 2,
                                "video_id": "IbZeiJbS3g8",
                                "session_label": "Вечір #02 (2026-07-19)",
                                "start_sec": 300.0,
                                "end_sec": 340.0,
                                "title": "Карфагенський розгром",
                            },
                        ],
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            res = bc.build_compilation(
                manifest_path=comp_manifest,
                output_mp4=tmp / "best_of_ir.mp4",
                work_dir=tmp / "work",
                dry_run=True,
            )
            self.assertEqual(res["clip_count"], 2)
            self.assertAlmostEqual(res["total_duration_sec"], 70.0)
            self.assertIn("00:00 [Вечір #11 (2026-09-12)] Ізраїль та Албіон", res["chapters_text"])
            self.assertIn("00:30 [Вечір #02 (2026-07-19)] Карфагенський розгром", res["chapters_text"])

    def test_merge_youtube_and_twitch_timestamp_urls(self) -> None:
        self.assertEqual(
            msc.format_vod_timestamp_url("https://www.youtube.com/watch?v=tsSknnX9BF4", 4412.0),
            "https://www.youtube.com/watch?v=tsSknnX9BF4&t=4412s",
        )
        self.assertEqual(
            msc.format_vod_timestamp_url("https://youtu.be/tsSknnX9BF4", 95.0),
            "https://youtu.be/tsSknnX9BF4?t=95s",
        )
        self.assertEqual(
            msc.format_vod_timestamp_url("https://www.twitch.tv/videos/2969149721", 4412.0),
            "https://www.twitch.tv/videos/2969149721?t=01h13m32s",
        )
        yt_bundle = msc.build_session_bundle(
            highlights_manifest={
                "session": {"vod_url": "https://www.youtube.com/watch?v=tsSknnX9BF4"},
                "highlights": [
                    {"rank": 1, "start_sec": 8574.0, "end_sec": 8610.0, "title": "Аббасид багнутий", "score": 9.1},
                ],
            }
        )
        self.assertIn("[YT](https://www.youtube.com/watch?v=tsSknnX9BF4&t=8574s)", yt_bundle)


if __name__ == "__main__":
    unittest.main(verbosity=2)
