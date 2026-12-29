#!/usr/bin/env python3
"""
CK3 Multiplayer Save Parser & Session-Diff CLI Tool.
v2

Fast, Python 3 stdlib-only parser for Crusader Kings III `.ck3` save files.
Supports single-save inspection and two-save session diffs, producing
structured JSON (`session_diff.json`) and a ready-to-paste Ukrainian Markdown
report (`session_report.md`) for campaign chronicles.

Usage:
    python parse_ck3.py <save.ck3> [--out-dir DIR] [--loc-dir DIR]
    python parse_ck3.py <prev.ck3> <curr.ck3> [--out-dir DIR] [--loc-dir DIR]
"""

from __future__ import annotations

import argparse
import io
import json
import os
import re
import sys
import time
import zipfile
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple

# ---------------------------------------------------------------------------
# Constants & Mappings
# ---------------------------------------------------------------------------

UINT32_MAX = 4294967295

TIER_LABELS_UK = {
    "h": "Гегемонія",
    "e": "Імперія",
    "k": "Королівство",
    "d": "Герцогство",
    "c": "Графство",
    "b": "Баронство",
    "adventurer": "Авантюрист",
}

TIER_ORDER = {"h": 6, "e": 5, "k": 4, "d": 3, "c": 2, "b": 1, "adventurer": 0}

GOVERNMENT_LABELS_UK = {
    "feudal_government": "Феодалізм",
    "clan_government": "Клан",
    "tribal_government": "Плем'я",
    "nomad_government": "Кочовики",
    "administrative_government": "Адміністративна",
    "republic_government": "Республіка",
    "theocracy_government": "Теократія",
    "landless_adventurer_government": "Авантюрист",
    "celestial_government": "Небесна",
    "meritocratic_government": "Меритократія",
    "japan_administrative_government": "Ріцурьо",
    "japan_feudal_government": "Сорьо",
    "mandala_government": "Мандала",
}

CAMP_PURPOSE_LABELS_UK = {
    "camp_purpose_mercenaries": "Найманці",
    "camp_purpose_wanderers": "Мандрівники",
    "camp_purpose_scholars": "Вчені",
    "camp_purpose_explorers": "Дослідники",
    "camp_purpose_brigands": "Розбійники",
    "camp_purpose_legitimists": "Легітимісти",
}

DEATH_REASON_LABELS_UK = {
    "death_natural_causes": "природна смерть",
    "death_old_age": "старість",
    "death_sickly": "хворобливість",
    "death_ill": "хвороба",
    "death_wounds": "рани",
    "death_battle": "загибель у бою",
    "death_murder": "вбивство",
    "death_assassination": "вбивство",
    "death_execution": "страта",
    "death_dungeon": "смерть у в'язниці",
    "death_depressed": "меланхолія / самогубство",
    "death_suicide": "самогубство",
    "death_drinking_passive": "пияцтво",
    "death_stress": "стрес",
    "death_heart_attack": "серцевий напад",
    "death_apoplexy": "апоплексія",
    "death_childbirth": "пологи",
    "death_cancer": "рак",
    "death_typhus": "тиф",
    "death_consumption": "сухоти",
    "death_bubonic_plague": "чума",
    "death_smallpox": "віспа",
    "death_possessed": "одержимість",
    "death_accident": "нещасний випадок",
    "death_hunting_accident": "нещасний випадок на полюванні",
    "death_duel": "загибель на дуелі",
    "death_vanished": "зникнення безвісти",
    "death_broken_bones": "переломи / травми",
    "death_siege": "загибель під час облоги",
    "death_killed_by_monstrous_bear": "загибель від гігантського ведмедя",
    "death_raid": "загибель під час набігу",
    "death_treatment": "невдале лікування",
    "death_bleeding": "втрата крові",
    "death_drowned": "утоплення",
    "death_fall": "падіння",
    "death_poison": "отруєння",
    "death_burnt": "спалення",
    "death_starved": "голод",
    "death_mauled": "розтерзання звіром",
    "death_plague": "чума",
    "death_typhoid": "черевний тиф",
    "death_measles": "кір",
    "death_dysentery": "дизентерія",
    "death_pneumonia": "пневмонія",
    "death_leper": "проказа",
    "death_gout_ridden": "подагра",
    "death_melancholic": "меланхолія",
    "death_flagellant": "самобичування",
    "death_drinking": "пияцтво",
    "death_obesity": "ожиріння",
    "death_malnourished": "виснаження",
}

# Memory classification
HIGH_SIGNAL_MEMORIES = {
    "became_landless_adventurer_memory",
    "lost_title_memory",
    "gained_title_memory",
    "created_title_memory",
    "usurped_title_memory",
    "destroyed_title_memory",
    "war_won",
    "war_lost",
    "white_peace_memory",
    "offensive_war",
    "defensive_war",
    "crusade_won",
    "crusade_lost",
    "great_holy_war_won",
    "great_holy_war_lost",
    "joined_great_holy_war",
    "converted_faith",
    "created_faith",
    "reformed_faith",
    "converted_culture",
    "diverged_culture",
    "hybridized_culture",
    "imprisoned",
    "released_from_prison_memory",
    "escaped_from_prison_memory",
    "successful_murder",
    "murdered_memory",
    "execution_memory",
    "held_a_coronation_memory",
    "conquest_oath_memory",
    "became_nemesis",
    "hostage_created_home_court",
    "hostage_created_warden",
    "ce1_contracted_epidemic",
    "became_vassal_memory",
    "gained_independence_memory",
}

MEDIUM_SIGNAL_MEMORIES = {
    "joined_allys_war",
    "married",
    "first_born",
    "twins_born",
    "became_rivals",
    "spouse_died",
    "ascended_throne_memory",
}

TITLE_CHANGE_LABELS_UK = {
    "conquest": "завоювання",
    "conquest_claim": "завоювання за претензією",
    "conquest_holy_war": "священна війна",
    "conquest_populist": "повстання популістів",
    "usurped": "узурпація",
    "revoked": "відкликання титулу",
    "faction_demand": "вимога фракції",
    "created": "створення титулу",
    "destroyed": "знищення титулу",
    "granted": "надання титулу",
    "election": "вибори",
    "independency": "незалежність",
    "swear_fealty": "присяга вірності",
    "inheritance": "успадкування",
    "abdication": "зречення",
    "returned": "повернення титулу",
}

SIGNIFICANT_TITLE_CHANGE_TYPES = {
    "conquest",
    "conquest_claim",
    "conquest_holy_war",
    "conquest_populist",
    "usurped",
    "revoked",
    "faction_demand",
    "created",
    "destroyed",
    "independency",
    "swear_fealty",
    "abdication",
    "election",
}

# ---------------------------------------------------------------------------
# Date & String Utilities
# ---------------------------------------------------------------------------


def parse_date(s: str) -> Tuple[int, int, int]:
    """Parse a CK3 date string like '908.8.21' or '-444.1.1' into (Y, M, D)."""
    s = s.strip().strip('"')
    parts = s.split(".")
    if len(parts) != 3:
        return (0, 0, 0)
    try:
        return (int(parts[0]), int(parts[1]), int(parts[2]))
    except ValueError:
        return (0, 0, 0)


def format_date(d: Tuple[int, int, int]) -> str:
    return f"{d[0]}.{d[1]}.{d[2]}"


def format_date_iso(d: Tuple[int, int, int]) -> str:
    if d[0] < 0:
        return f"{d[0]}.{d[1]:02d}.{d[2]:02d}"
    return f"{d[0]:04d}-{d[1]:02d}-{d[2]:02d}"


def calc_age(birth: Tuple[int, int, int], ref: Tuple[int, int, int]) -> Optional[int]:
    if birth == (0, 0, 0) or ref == (0, 0, 0):
        return None
    age = ref[0] - birth[0]
    if (ref[1], ref[2]) < (birth[1], birth[2]):
        age -= 1
    return max(0, age)


CK3_DIACRITIC_MAP = (
    ("AE_", "Æ"),
    ("ae_", "æ"),
    ("OE_", "Œ"),
    ("oe_", "œ"),
    ("TH_", "Þ"),
    ("th_", "þ"),
    ("D_", "ð"),
    ("T_", "þ"),
    ("A_", "á"),
    ("E_", "é"),
    ("I_", "í"),
    ("O_", "ö"),
    ("U_", "ú"),
    ("Y_", "ý"),
    ("a_", "á"),
    ("e_", "é"),
    ("i_", "í"),
    ("o_", "ö"),
    ("u_", "ú"),
    ("y_", "ý"),
)


def decode_ck3_name(s: str) -> str:
    """Decode Paradox ASCII-encoded diacritics in raw character/dynasty names (e.g. VE_mundr -> Vémundr)."""
    if not s or "_" not in s:
        return s
    out = s
    for src, dst in CK3_DIACRITIC_MAP:
        if src in out:
            out = out.replace(src, dst)
    return out


def humanize_key(key: str, strip_prefixes: Tuple[str, ...] = ()) -> str:
    """Convert an internal CK3 key into a readable name when localization is absent."""
    if not key:
        return ""
    s = key.strip().strip('"')
    for pref in strip_prefixes:
        if s.startswith(pref):
            s = s[len(pref) :]
    s = decode_ck3_name(s)
    s = s.replace("_", " ").strip()
    if not s:
        return key
    # Keep already-capitalized custom names (e.g. "Romano-Etruscan")
    if any(c.isupper() for c in s):
        return s
    return " ".join(w.capitalize() for w in s.split())


def clean_ck3_markup(s: str) -> str:
    """Strip CK3 inline tooltip/onclick control markup from artifact descriptions."""
    if not s:
        return ""
    # Control-char delimited markup (CK3 uses 0x15 NAK)
    out = re.sub(r"\x15(?:ONCLICK|TOOLTIP):[^\x15\s]+", "", s)
    out = re.sub(r"\x15[A-Za-z;]+", "", out)
    out = out.replace("\x15!", "").replace("\x15", "")
    # Fallback when control bytes were replaced or stripped
    out = re.sub(r"(?:ONCLICK|TOOLTIP):[A-Z_]+,\d+", "", out)
    out = re.sub(r"\s*!\s*", " ", out)
    out = re.sub(r"\s+", " ", out).strip()
    out = re.sub(r"\s+([.,;:?!])", r"\1", out)
    return out


def fmt_delta(val: Optional[float], is_float: bool = False) -> str:
    if val is None:
        return "—"
    if is_float:
        if abs(val) < 0.05:
            return "0"
        return f"{val:+.1f}"
    ival = int(round(val))
    if ival == 0:
        return "0"
    return f"{ival:+d}"


def extract_balanced_block(buf: bytes, brace_pos: int) -> Tuple[bytes, int]:
    """
    Given `brace_pos` pointing at `{` in `buf`, return `(block_bytes, end_pos)`
    where `end_pos` is the index immediately after the matching `}`.
    Handles quoted strings safely.
    """
    depth = 0
    in_str = False
    i = brace_pos
    n = len(buf)
    while i < n:
        c = buf[i]
        if c == 34:  # '"'
            # Check escaped quote
            if i == 0 or buf[i - 1] != 92:
                in_str = not in_str
        elif not in_str:
            if c == 123:  # '{'
                depth += 1
            elif c == 125:  # '}'
                depth -= 1
                if depth == 0:
                    return buf[brace_pos : i + 1], i + 1
        i += 1
    return buf[brace_pos:], n


# ---------------------------------------------------------------------------
# Localization Loader (read-only, optional / auto-discovered)
# ---------------------------------------------------------------------------


class LocalizationTable:
    """Read-only loader for CK3 `*_l_english.yml` localization files."""

    LINE_RE = re.compile(r'^\s*([A-Za-z0-9_.\-]+):\d*\s+"((?:[^"\\]|\\.)*)"')

    def __init__(self) -> None:
        self.entries: Dict[str, str] = {}
        self.loaded_dirs: List[str] = []

    def load_dir(self, directory: Path) -> None:
        if not directory.is_dir():
            return
        self.loaded_dirs.append(str(directory))
        # Load normal files first, then `replace` overrides last
        normal_files: List[Path] = []
        replace_files: List[Path] = []
        for root, _, files in os.walk(directory):
            low_root = root.lower()
            if "english" not in low_root:
                continue
            for fn in sorted(files):
                if fn.lower().endswith("_l_english.yml"):
                    p = Path(root) / fn
                    if "replace" in low_root:
                        replace_files.append(p)
                    else:
                        normal_files.append(p)
        for p in normal_files + replace_files:
            self._load_file(p)

    def _load_file(self, path: Path) -> None:
        try:
            with open(path, "r", encoding="utf-8-sig", errors="replace") as f:
                for line in f:
                    m = self.LINE_RE.match(line)
                    if m:
                        val = m.group(2).replace('\\"', '"').strip()
                        # Ignore CK3 script macro references like [GetTitle...]
                        if val and not (val.startswith("$") and val.endswith("$")):
                            self.entries[m.group(1)] = val
        except OSError:
            pass

    def get(self, key: str) -> Optional[str]:
        return self.entries.get(key)

    def resolve_dynasty(self, key: str) -> str:
        if not key:
            return "—"
        if key in self.entries:
            return self.entries[key]
        return humanize_key(key, strip_prefixes=("dynn_", "dynnp_"))

    def resolve_title_key(self, key: str) -> str:
        if not key:
            return "—"
        if key in self.entries:
            return self.entries[key]
        return humanize_key(
            key,
            strip_prefixes=(
                "h_IR_",
                "e_IR_",
                "k_IR_",
                "d_IR_",
                "c_IR_",
                "h_",
                "e_",
                "k_",
                "d_",
                "c_",
                "b_",
                "x_",
            ),
        )

    def resolve_faith(self, tag: str, custom_name: str = "") -> str:
        if custom_name:
            return self.entries.get(custom_name, custom_name)
        if tag in self.entries:
            return self.entries[tag]
        return humanize_key(tag)

    def resolve_culture(self, name: str, template: str = "") -> str:
        if name in self.entries:
            return self.entries[name]
        if name and any(c.isupper() for c in name):
            return name
        if template and template in self.entries:
            return self.entries[template]
        return humanize_key(name or template)

    def resolve_nickname(self, nick_text: str, nick_key: str) -> str:
        if nick_text:
            return self.entries.get(nick_text, nick_text)
        if nick_key:
            if nick_key in self.entries:
                return self.entries[nick_key]
            return humanize_key(nick_key, strip_prefixes=("nick_",))
        return ""


def discover_loc_dirs(save_paths: List[Path], explicit_loc_dirs: List[Path]) -> LocalizationTable:
    loc = LocalizationTable()
    seen: Set[Path] = set()
    candidates: List[Path] = []
    for sp in save_paths:
        # Typical layout: <game_dir>/save-games/<file.ck3> and <game_dir>/mod/*/localization
        game_dir = sp.resolve().parent.parent
        mod_dir = game_dir / "mod"
        if mod_dir.is_dir():
            for child in sorted(mod_dir.iterdir()):
                ldir = child / "localization"
                if ldir.is_dir():
                    candidates.append(ldir)
    for d in explicit_loc_dirs:
        candidates.append(d.resolve())
    for c in candidates:
        if c not in seen:
            seen.add(c)
            loc.load_dir(c)
    return loc


# ---------------------------------------------------------------------------
# Save File Data Structures
# ---------------------------------------------------------------------------


@dataclass
class LegacyEntry:
    character_id: int
    date: Tuple[int, int, int]
    wars_raw: List[int] = field(default_factory=lambda: [0, 0, 0, 0])
    lifestyle: str = ""
    score: int = 0
    dread: float = 0.0
    prestige_lvl: int = 0
    piety_lvl: int = 0


@dataclass
class PlayedCharacterRecord:
    player_name: str
    character_id: int  # UINT32_MAX when disconnected
    player_slot: int  # -1 when disconnected
    legacy: List[LegacyEntry] = field(default_factory=list)
    last_court_event_date: Tuple[int, int, int] = (0, 0, 0)
    last_activity_date: Tuple[int, int, int] = (0, 0, 0)

    @property
    def effective_character_id(self) -> Optional[int]:
        if self.character_id and self.character_id != UINT32_MAX:
            return self.character_id
        if self.legacy:
            return self.legacy[-1].character_id
        return None


@dataclass
class TitleRecord:
    tid: int
    key: str
    holder: Optional[int] = None
    de_facto_liege: Optional[int] = None
    de_jure_liege: Optional[int] = None
    name: str = ""
    article: str = ""
    landless: bool = False
    domicile: Optional[int] = None
    capital: Optional[int] = None
    province: Optional[int] = None
    history_raw: str = ""

    @property
    def tier(self) -> str:
        if self.landless and ("laamp" in self.key or self.domicile is not None):
            return "adventurer"
        if len(self.key) >= 2 and self.key[1] == "_":
            prefix = self.key[0]
            if prefix in ("h", "e", "k", "d", "c", "b"):
                return prefix
        if self.key.startswith("x_d_"):
            return "d"
        if self.key.startswith("x_k_"):
            return "k"
        if self.key.startswith("x_e_"):
            return "e"
        return "d"


@dataclass
class CharacterRecord:
    cid: int
    alive: bool
    first_name: str = ""
    birth: Tuple[int, int, int] = (0, 0, 0)
    female: bool = False
    nickname_key: str = ""
    nickname_text: str = ""
    culture_id: Optional[int] = None
    faith_id: Optional[int] = None
    dynasty_house_id: Optional[int] = None
    # Alive/landed stats
    gold: float = 0.0
    income: float = 0.0
    balance: float = 0.0
    prestige: float = 0.0
    piety: float = 0.0
    dread: float = 0.0
    strength: int = 0
    government: str = ""
    domain: List[int] = field(default_factory=list)
    realm_capital: Optional[int] = None
    laws: List[str] = field(default_factory=list)
    wars_raw: List[int] = field(default_factory=lambda: [0, 0, 0, 0])
    memories: List[int] = field(default_factory=list)
    primary_spouse: Optional[int] = None
    children: List[int] = field(default_factory=list)
    heir: Optional[int] = None
    # Adventurer / travel variables
    contracts_noncrim: int = 0
    contracts_crim: int = 0
    provinces_traversed: int = 0
    location_province: Optional[int] = None
    # Dead stats
    death_date: Tuple[int, int, int] = (0, 0, 0)
    death_reason: str = ""


@dataclass
class DomicileRecord:
    did: int
    domicile_type: str = ""
    owner_title: Optional[int] = None
    provisions: float = 0.0
    herd: float = 0.0
    province: Optional[int] = None
    buildings: List[str] = field(default_factory=list)

    @property
    def camp_tier(self) -> Optional[int]:
        for b in self.buildings:
            m = re.match(r"camp_main_0?(\d+)", b)
            if m:
                return int(m.group(1))
        return None


@dataclass
class MemoryRecord:
    mid: int
    mtype: str
    date: Tuple[int, int, int]
    participants: Dict[str, int] = field(default_factory=dict)
    variables: Dict[str, Tuple[str, str]] = field(default_factory=dict)


# ---------------------------------------------------------------------------
# Fast Streaming / Targeted CK3 Gamestate Parser
# ---------------------------------------------------------------------------


class CK3Save:
    """Targeted fast parser for a single CK3 `.ck3` save file."""

    def __init__(self, path: Path, loc: LocalizationTable) -> None:
        self.path = path
        self.loc = loc
        self.parse_time_s: float = 0.0
        self.date: Tuple[int, int, int] = (0, 0, 0)
        self.version: str = ""
        self.currently_played_characters: Set[int] = set()
        self.played_characters: List[PlayedCharacterRecord] = []

        # Parsed lookup tables
        self.titles: Dict[int, TitleRecord] = {}
        self.title_by_key: Dict[str, TitleRecord] = {}
        self.province_to_title: Dict[int, int] = {}
        self.counties: Dict[str, Dict[str, Any]] = {}
        self.faiths: Dict[int, Dict[str, str]] = {}
        self.cultures: Dict[int, Dict[str, str]] = {}
        self.houses: Dict[int, Dict[str, Any]] = {}
        self.dynasties: Dict[int, Dict[str, Any]] = {}
        self.living_house_counts: Dict[int, int] = {}
        self.dynasty_living_counts: Dict[int, int] = {}
        self.vassal_contracts: Dict[int, List[Tuple[int, str]]] = defaultdict(list)
        self.domiciles_by_id: Dict[int, DomicileRecord] = {}
        self.domiciles_by_title: Dict[int, DomicileRecord] = {}

        # Derived political graph
        self.char_titles: Dict[int, List[int]] = defaultdict(list)
        self.char_primary_title: Dict[int, int] = {}
        self.char_liege: Dict[int, int] = {}
        self.char_vassals: Dict[int, Set[int]] = defaultdict(set)

        # On-demand caches
        self.characters: Dict[int, CharacterRecord] = {}
        self.memories: Dict[int, MemoryRecord] = {}

        # Internal raw bytes & section spans (kept until close() or GC)
        self._gs: bytes = b""
        self._sections: Dict[str, Tuple[int, int]] = {}

        self._load()

    # -- Loading & Section Indexing --

    def _load(self) -> None:
        t0 = time.perf_counter()
        raw = self.path.read_bytes()
        pk_idx = raw.find(b"PK\x03\x04")
        if pk_idx != -1:
            with zipfile.ZipFile(io.BytesIO(raw[pk_idx:])) as zf:
                name = "gamestate" if "gamestate" in zf.namelist() else zf.namelist()[0]
                self._gs = zf.read(name)
        else:
            self._gs = raw
        del raw

        self._index_sections()
        self._parse_header()
        self._parse_played_characters()
        self._parse_landed_titles()
        self._parse_vassal_contracts()
        self._parse_county_manager()
        self._parse_religion()
        self._parse_cultures()
        self._parse_dynasties()
        self._scan_living_dynasty_counts()
        self._parse_domiciles()
        self._build_realm_graph()

        # Fetch all player characters (current + all legacy) + their lieges/suzerains
        initial_cids: Set[int] = set()
        for pc in self.played_characters:
            if pc.character_id != UINT32_MAX:
                initial_cids.add(pc.character_id)
            for leg in pc.legacy:
                initial_cids.add(leg.character_id)
        # Also include lieges/suzerains of any of those characters
        extra_cids: Set[int] = set()
        for cid in initial_cids:
            liege_cid = self.char_liege.get(cid)
            if liege_cid:
                extra_cids.add(liege_cid)
            for suz_cid, _ in self.vassal_contracts.get(cid, []):
                extra_cids.add(suz_cid)
        self.fetch_characters(initial_cids | extra_cids)

        # Also resolve top lieges if liege is itself a vassal
        top_cids: Set[int] = set()
        for cid in initial_cids:
            cur = cid
            seen = {cur}
            while cur in self.char_liege and self.char_liege[cur] not in seen:
                cur = self.char_liege[cur]
                seen.add(cur)
                if cur not in self.characters:
                    top_cids.add(cur)
        if top_cids:
            self.fetch_characters(top_cids)

        self.parse_time_s = time.perf_counter() - t0

    def release_raw(self) -> None:
        """Free the raw gamestate buffer once all needed IDs have been extracted."""
        self._gs = b""

    def _index_sections(self) -> None:
        gs = self._gs
        # Locate key top-level sections quickly via targeted find
        section_names = [
            "meta_data",
            "provinces",
            "landed_titles",
            "dynasties",
            "character_lookup",
            "living",
            "dead_unprunable",
            "characters",
            "units",
            "armies",
            "vassal_contracts",
            "religion",
            "wars",
            "county_manager",
            "fleet_manager",
            "culture_manager",
            "holy_orders",
            "character_memory_manager",
            "diarchies",
            "domiciles",
            "task_contracts",
        ]
        found: List[Tuple[int, str]] = []
        for name in section_names:
            needle = f"\n{name}={{".encode()
            pos = gs.find(needle)
            if pos == -1 and gs.startswith(f"{name}={{".encode()):
                pos = 0
            if pos != -1:
                found.append((pos, name))
        found.sort()
        for i, (pos, name) in enumerate(found):
            end = found[i + 1][0] if i + 1 < len(found) else len(gs)
            self._sections[name] = (pos, end)

    def _section_span(self, name: str, next_hint: Optional[str] = None) -> Tuple[int, int]:
        if name not in self._sections:
            return (-1, -1)
        s, e = self._sections[name]
        if next_hint and next_hint in self._sections:
            ns = self._sections[next_hint][0]
            if ns > s:
                e = min(e, ns)
        return (s, e)

    def _get_top_section(self, name: str) -> Tuple[int, int]:
        """Locate exact byte span `(start, end)` of any top-level `name={ ... }` section."""
        if not self._gs:
            return (-1, -1)
        needle = f"\n{name}={{".encode()
        pos = self._gs.find(needle)
        if pos == -1:
            if self._gs.startswith(f"{name}={{".encode()):
                pos = 0
            else:
                return (-1, -1)
        end = self._gs.find(b"\n}\n", pos)
        if end == -1:
            end = self._gs.find(b"\n}\r\n", pos)
        if end == -1:
            end = len(self._gs)
        else:
            end += 2
        return (pos, end)

    def _parse_header(self) -> None:
        head = self._gs[:65536]
        m_date = re.search(rb"(?m)^date=([^\r\n]+)", head)
        if m_date:
            self.date = parse_date(m_date.group(1).decode("utf-8", errors="replace"))
        m_ver = re.search(rb'\bversion="([^"]+)"', head)
        if m_ver:
            self.version = m_ver.group(1).decode("utf-8", errors="replace")

    def _parse_played_characters(self) -> None:
        gs = self._gs
        p0 = gs.find(b"\nplayed_character={")
        if p0 == -1:
            return
        armies_pos = self._sections.get("armies", (len(gs), len(gs)))[0]
        chunk = gs[p0:armies_pos]

        # Extract currently_played_characters
        m_cur = re.search(rb"(?m)^currently_played_characters=\{\s*([^}]*)\}", chunk)
        if m_cur:
            for tok in m_cur.group(1).split():
                if tok.isdigit():
                    self.currently_played_characters.add(int(tok))

        # Parse each played_character={ ... } block
        pos = 0
        while True:
            idx = chunk.find(b"played_character={", pos)
            if idx == -1:
                break
            brace = chunk.find(b"{", idx)
            blk_bytes, end_pos = extract_balanced_block(chunk, brace)
            pos = end_pos
            blk = blk_bytes.decode("utf-8", errors="replace")

            m_name = re.search(r'^\tname="([^"]*)"', blk, re.M)
            m_char = re.search(r"^\tcharacter=(\d+)", blk, re.M)
            m_player = re.search(r"^\tplayer=(-?\d+)", blk, re.M)
            m_court_dt = re.search(r"^\tlast_triggered_court_events_date=([^\s]+)", blk, re.M)

            rec = PlayedCharacterRecord(
                player_name=m_name.group(1) if m_name else "Unknown",
                character_id=int(m_char.group(1)) if m_char else UINT32_MAX,
                player_slot=int(m_player.group(1)) if m_player else -1,
                last_court_event_date=parse_date(m_court_dt.group(1)) if m_court_dt else (0, 0, 0),
            )

            # Max date from last_open_activity_dates
            act_m = re.search(r"last_open_activity_dates=\{([^}]*)\}", blk)
            if act_m:
                best_d = (0, 0, 0)
                for dm in re.finditer(r"=(\d+\.\d+\.\d+)", act_m.group(1)):
                    d = parse_date(dm.group(1))
                    if d > best_d:
                        best_d = d
                rec.last_activity_date = best_d

            # Parse legacy={ { ... } { ... } }
            leg_pos = blk.find("\tlegacy={")
            if leg_pos != -1:
                leg_brace = blk.find("{", leg_pos)
                leg_bytes, _ = extract_balanced_block(blk.encode("utf-8"), leg_brace)
                leg_txt = leg_bytes.decode("utf-8", errors="replace")
                # Iterate inner { ... } blocks
                i = 1
                n = len(leg_txt)
                while i < n:
                    if leg_txt[i] == "{":
                        depth = 0
                        j = i
                        while j < n:
                            if leg_txt[j] == "{":
                                depth += 1
                            elif leg_txt[j] == "}":
                                depth -= 1
                                if depth == 0:
                                    break
                            j += 1
                        item = leg_txt[i : j + 1]
                        mc = re.search(r"\bcharacter=(\d+)", item)
                        md = re.search(r"\bdate=([^\s}]+)", item)
                        if mc and md:
                            mw = re.search(r"\bwars=\{\s*([^}]+)\}", item)
                            wars_vals = [int(x) for x in mw.group(1).split()] if mw else [0, 0, 0, 0]
                            while len(wars_vals) < 4:
                                wars_vals.append(0)
                            ml = re.search(r"\blifestyle=([^\s}]+)", item)
                            ms = re.search(r"\bscore=(\d+)", item)
                            mdr = re.search(r"\bdread=([\d.\-]+)", item)
                            mpr = re.search(r"\bprestige=(\d+)", item)
                            mpi = re.search(r"\bpiety=(\d+)", item)
                            rec.legacy.append(
                                LegacyEntry(
                                    character_id=int(mc.group(1)),
                                    date=parse_date(md.group(1)),
                                    wars_raw=wars_vals[:4],
                                    lifestyle=ml.group(1) if ml else "",
                                    score=int(ms.group(1)) if ms else 0,
                                    dread=float(mdr.group(1)) if mdr else 0.0,
                                    prestige_lvl=int(mpr.group(1)) if mpr else 0,
                                    piety_lvl=int(mpi.group(1)) if mpi else 0,
                                )
                            )
                        i = j + 1
                    else:
                        i += 1
            self.played_characters.append(rec)

    def _parse_landed_titles(self) -> None:
        s, e = self._section_span("landed_titles", "dynasties")
        if s == -1:
            return
        gs = self._gs
        sub = gs.find(b"\n\tlanded_titles={", s, e)
        if sub == -1:
            return
        chunk = gs[sub:e]

        # Each title starts at column 0: `\n<tid>={` and ends at `\n}`
        # Split cleanly by `\n(\d+)=\{\r?\n`
        matches = list(re.finditer(rb"\n(\d+)=\{\r?\n", chunk))
        re_key = re.compile(rb"^\tkey=([^\r\n]+)", re.M)
        re_holder = re.compile(rb"^\tholder=(\d+)", re.M)
        re_dfl = re.compile(rb"^\tde_facto_liege=(\d+)", re.M)
        re_djl = re.compile(rb"^\tde_jure_liege=(\d+)", re.M)
        re_dom = re.compile(rb"^\tdomicile=(\d+)", re.M)
        re_cap = re.compile(rb"^\tcapital=(\d+)", re.M)
        re_prov = re.compile(rb"^\tprovince=(\d+)", re.M)
        re_name = re.compile(rb'\t\tname="([^"]*)"')
        re_art = re.compile(rb'\t\tarticle="([^"]*)"')

        for i, m in enumerate(matches):
            tid = int(m.group(1))
            bstart = m.end()
            bend = matches[i + 1].start() if i + 1 < len(matches) else len(chunk)
            blk = chunk[bstart:bend]

            mk = re_key.search(blk)
            if not mk:
                continue
            key = mk.group(1).decode("utf-8", errors="replace").strip().strip('"')
            mh = re_holder.search(blk)
            mdfl = re_dfl.search(blk)
            mdjl = re_djl.search(blk)
            mdom = re_dom.search(blk)
            mcap = re_cap.search(blk)
            mprov = re_prov.search(blk)

            # Extract title_name_data name/article if present
            tname = ""
            tart = ""
            tnd_pos = blk.find(b"\ttitle_name_data={")
            if tnd_pos != -1:
                tnd_slice = blk[tnd_pos : tnd_pos + 320]
                mn = re_name.search(tnd_slice)
                if mn:
                    tname = mn.group(1).decode("utf-8", errors="replace")
                ma = re_art.search(tnd_slice)
                if ma:
                    tart = ma.group(1).decode("utf-8", errors="replace")

            # Keep raw history string only for non-barony titles (much smaller & faster)
            hist_raw = ""
            if not key.startswith("b_"):
                hp = blk.find(b"\thistory={")
                if hp != -1:
                    hbrace = blk.find(b"{", hp)
                    hblk, _ = extract_balanced_block(blk, hbrace)
                    hist_raw = hblk.decode("utf-8", errors="replace")

            tr = TitleRecord(
                tid=tid,
                key=key,
                holder=int(mh.group(1)) if mh else None,
                de_facto_liege=int(mdfl.group(1)) if mdfl else None,
                de_jure_liege=int(mdjl.group(1)) if mdjl else None,
                name=tname,
                article=tart,
                landless=(b"\tlandless=yes" in blk),
                domicile=int(mdom.group(1)) if mdom else None,
                capital=int(mcap.group(1)) if mcap else None,
                province=int(mprov.group(1)) if mprov else None,
                history_raw=hist_raw,
            )
            self.titles[tid] = tr
            self.title_by_key[key] = tr
            if tr.province is not None:
                self.province_to_title[tr.province] = tid

    def _parse_vassal_contracts(self) -> None:
        s, e = self._section_span("vassal_contracts", "religion")
        if s == -1:
            return
        chunk = self._gs[s:e]
        re_entry = re.compile(
            rb"\tvassal=(\d+)\s+liege=(\d+).*?contract_group=([^\s\}]+)",
            re.S,
        )
        # Split on `\n\t\t\d+={` inside active={}
        matches = list(re.finditer(rb"\n\t\t(\d+)=\{\r?\n", chunk))
        for i, m in enumerate(matches):
            bstart = m.end()
            bend = matches[i + 1].start() if i + 1 < len(matches) else len(chunk)
            blk = chunk[bstart:bend]
            mv = re.search(rb"\tvassal=(\d+)", blk)
            ml = re.search(rb"\tliege=(\d+)", blk)
            mg = re.search(rb"\tcontract_group=([^\s\}]+)", blk)
            if mv and ml and mg:
                v_id = int(mv.group(1))
                l_id = int(ml.group(1))
                grp = mg.group(1).decode("utf-8", errors="replace")
                self.vassal_contracts[v_id].append((l_id, grp))

    def _parse_county_manager(self) -> None:
        s, e = self._section_span("county_manager", "fleet_manager")
        if s == -1:
            return
        chunk = self._gs[s:e]
        matches = list(re.finditer(rb"\n\t\t(c_[A-Za-z0-9_]+)=\{\r?\n", chunk))
        re_dev = re.compile(rb"\t\t\tdevelopment=(\d+)")
        re_cul = re.compile(rb"\t\t\tculture=(\d+)")
        re_fai = re.compile(rb"\t\t\tfaith=(\d+)")
        re_ctl = re.compile(rb"\t\t\tcounty_control=([\d.]+)")
        for i, m in enumerate(matches):
            ckey = m.group(1).decode("utf-8", errors="replace")
            bstart = m.end()
            bend = matches[i + 1].start() if i + 1 < len(matches) else len(chunk)
            blk = chunk[bstart:bend]
            md = re_dev.search(blk)
            mc = re_cul.search(blk)
            mf = re_fai.search(blk)
            mct = re_ctl.search(blk)
            self.counties[ckey] = {
                "development": int(md.group(1)) if md else 0,
                "culture": int(mc.group(1)) if mc else None,
                "faith": int(mf.group(1)) if mf else None,
                "control": float(mct.group(1)) if mct else 100.0,
            }

    def _parse_religion(self) -> None:
        s, e = self._section_span("religion", "wars")
        if s == -1:
            return
        gs = self._gs
        f_start = gs.find(b"\n\tfaiths={", s, e)
        if f_start == -1:
            return
        ghw = gs.find(b"\n\tgreat_holy_wars={", f_start, e)
        f_end = ghw if ghw != -1 else e
        chunk = gs[f_start:f_end]

        matches = list(re.finditer(rb"\n\t\t(\d+)=\{\r?\n", chunk))
        re_tag = re.compile(rb'tag="([^"]*)"')
        re_ft = re.compile(rb"faith_type=([^\s]+)")
        re_name = re.compile(rb'\n\t\t\tname="([^"]*)"')
        for i, m in enumerate(matches):
            fid = int(m.group(1))
            bstart = m.end()
            bend = matches[i + 1].start() if i + 1 < len(matches) else len(chunk)
            blk = chunk[bstart:bend]
            mt = re_tag.search(blk)
            mft = re_ft.search(blk)
            mn = re_name.search(blk)
            tag = (
                mt.group(1).decode("utf-8", errors="replace")
                if mt
                else (mft.group(1).decode("utf-8", errors="replace") if mft else "")
            )
            cname = mn.group(1).decode("utf-8", errors="replace") if mn else ""
            self.faiths[fid] = {"tag": tag, "name": cname}

    def _parse_cultures(self) -> None:
        s, e = self._section_span("culture_manager", "holy_orders")
        if s == -1:
            return
        chunk = self._gs[s:e]
        matches = list(re.finditer(rb"\n\t\t(\d+)=\{\r?\n", chunk))
        re_name = re.compile(rb'\n\t\t\tname="([^"]*)"')
        re_tpl = re.compile(rb'\n\t\t\tculture_template="([^"]*)"')
        for i, m in enumerate(matches):
            cid = int(m.group(1))
            bstart = m.end()
            bend = matches[i + 1].start() if i + 1 < len(matches) else len(chunk)
            blk = chunk[bstart:bend]
            mn = re_name.search(blk)
            mt = re_tpl.search(blk)
            self.cultures[cid] = {
                "name": mn.group(1).decode("utf-8", errors="replace") if mn else "",
                "template": mt.group(1).decode("utf-8", errors="replace") if mt else "",
            }

    def _parse_dynasties(self) -> None:
        s, e = self._section_span("dynasties", "character_lookup")
        if s == -1:
            return
        gs = self._gs
        sub_dyn = gs.find(b"\n\tdynasties={", s, e)
        houses_end = sub_dyn if sub_dyn != -1 else e

        # Houses
        h_chunk = gs[s:houses_end]
        matches = list(re.finditer(rb"\n(\d+)=\{\r?\n", h_chunk))
        re_name = re.compile(rb'\tname="([^"]*)"')
        re_dyn = re.compile(rb"\tdynasty=(\d+)")
        re_hoh = re.compile(rb"\thead_of_house=(\d+)")
        for i, m in enumerate(matches):
            hid = int(m.group(1))
            bstart = m.end()
            bend = matches[i + 1].start() if i + 1 < len(matches) else len(h_chunk)
            blk = h_chunk[bstart:bend]
            mn = re_name.search(blk)
            md = re_dyn.search(blk)
            mh = re_hoh.search(blk)
            self.houses[hid] = {
                "name": mn.group(1).decode("utf-8", errors="replace") if mn else "",
                "dynasty": int(md.group(1)) if md else hid,
                "head_of_house": int(mh.group(1)) if mh else None,
            }

        # Dynasties
        if sub_dyn != -1:
            d_chunk = gs[sub_dyn:e]
            d_matches = list(re.finditer(rb"\n(\d+)=\{\r?\n", d_chunk))
            re_key = re.compile(rb"\tkey=([^\s]+)")
            re_dh = re.compile(rb"\tdynasty_head=(\d+)")
            for i, m in enumerate(d_matches):
                did = int(m.group(1))
                bstart = m.end()
                bend = d_matches[i + 1].start() if i + 1 < len(d_matches) else len(d_chunk)
                blk = d_chunk[bstart:bend]
                mk = re_key.search(blk)
                mdh = re_dh.search(blk)
                self.dynasties[did] = {
                    "key": mk.group(1).decode("utf-8", errors="replace") if mk else "",
                    "dynasty_head": int(mdh.group(1)) if mdh else None,
                }

    def _scan_living_dynasty_counts(self) -> None:
        s, e = self._section_span("living", "dead_unprunable")
        if s == -1:
            return
        hc: Dict[int, int] = defaultdict(int)
        for m in re.finditer(rb"\tdynasty_house=(\d+)", self._gs[s:e]):
            hc[int(m.group(1))] += 1
        self.living_house_counts = dict(hc)

        dc: Dict[int, int] = defaultdict(int)
        for hid, cnt in hc.items():
            hinfo = self.houses.get(hid)
            did = hinfo["dynasty"] if hinfo else hid
            dc[did] += cnt
        self.dynasty_living_counts = dict(dc)

    def _parse_domiciles(self) -> None:
        s, e = self._section_span("domiciles", "task_contracts")
        if s == -1:
            return
        chunk = self._gs[s:e]
        matches = list(re.finditer(rb"\n\t\t(\d+)=\{\r?\n", chunk))
        re_type = re.compile(rb"domicile_type=([^\s]+)")
        re_ot = re.compile(rb"owner_title=(\d+)")
        re_prov = re.compile(rb"provisions=([\d.\-]+)")
        re_herd = re.compile(rb"herd=([\d.\-]+)")
        re_pr = re.compile(rb"\t\t\tprovince=(\d+)")
        re_b = re.compile(rb"buildings=\{\s*([^}]*)\}")
        for i, m in enumerate(matches):
            did = int(m.group(1))
            bstart = m.end()
            bend = matches[i + 1].start() if i + 1 < len(matches) else len(chunk)
            blk = chunk[bstart:bend]
            mt = re_type.search(blk)
            mot = re_ot.search(blk)
            mp = re_prov.search(blk)
            mh = re_herd.search(blk)
            mpr = re_pr.search(blk)
            mb = re_b.search(blk)
            rec = DomicileRecord(
                did=did,
                domicile_type=mt.group(1).decode("utf-8", errors="replace") if mt else "",
                owner_title=int(mot.group(1)) if mot else None,
                provisions=float(mp.group(1)) if mp else 0.0,
                herd=float(mh.group(1)) if mh else 0.0,
                province=int(mpr.group(1)) if mpr else None,
                buildings=(
                    mb.group(1).decode("utf-8", errors="replace").split() if mb else []
                ),
            )
            self.domiciles_by_id[did] = rec
            if rec.owner_title is not None:
                self.domiciles_by_title[rec.owner_title] = rec

    def _build_realm_graph(self) -> None:
        for tid, tr in self.titles.items():
            if tr.holder is not None:
                self.char_titles[tr.holder].append(tid)

        # Pick highest-tier title per character as primary (overridden by domain[0] once char is loaded)
        for cid, tids in self.char_titles.items():
            best_tid = max(tids, key=lambda t: (TIER_ORDER.get(self.titles[t].tier, 0), -t))
            self.char_primary_title[cid] = best_tid

        # Determine direct de facto liege for each character from their highest-tier titles
        for cid, tids in self.char_titles.items():
            pt = self.titles[self.char_primary_title[cid]]
            dfl_tid = pt.de_facto_liege
            if dfl_tid is None:
                # Fallback: check any non-barony title with a de_facto_liege
                for tid in tids:
                    t = self.titles[tid]
                    if t.tier != "b" and t.de_facto_liege is not None:
                        dfl_tid = t.de_facto_liege
                        break
            if dfl_tid is not None and dfl_tid in self.titles:
                l_holder = self.titles[dfl_tid].holder
                if l_holder is not None and l_holder != cid:
                    self.char_liege[cid] = l_holder
                    self.char_vassals[l_holder].add(cid)

    # -- Targeted On-Demand Extraction --

    def fetch_characters(self, cids: Iterable[int]) -> None:
        needed = {int(c) for c in cids if c is not None and int(c) not in self.characters and int(c) != UINT32_MAX}
        if not needed or not self._gs:
            return
        liv_s, liv_e = self._section_span("living", "dead_unprunable")
        dead_s, dead_e = self._section_span("dead_unprunable", "characters")
        prun_s, prun_e = self._section_span("characters", "units")
        gs = self._gs

        if liv_s != -1:
            for m in re.finditer(rb"\n(\d+)=\{", gs[liv_s:liv_e]):
                cid = int(m.group(1))
                if cid in needed:
                    abs_brace = liv_s + m.end() - 1
                    blk, _ = extract_balanced_block(gs, abs_brace)
                    self.characters[cid] = self._parse_character_block(cid, blk, alive=True)
                    needed.discard(cid)
                    if not needed:
                        return

        if needed and dead_s != -1:
            for m in re.finditer(rb"\n(\d+)=\{", gs[dead_s:dead_e]):
                cid = int(m.group(1))
                if cid in needed:
                    abs_brace = dead_s + m.end() - 1
                    blk, _ = extract_balanced_block(gs, abs_brace)
                    self.characters[cid] = self._parse_character_block(cid, blk, alive=False)
                    needed.discard(cid)
                    if not needed:
                        return

        if needed and prun_s != -1:
            # Pruned dead characters live inside `characters={ dead_prunable={ ... } }`
            for m in re.finditer(rb"\n\t*(\d+)=\{", gs[prun_s:prun_e]):
                cid = int(m.group(1))
                if cid in needed:
                    abs_brace = prun_s + m.end() - 1
                    blk, _ = extract_balanced_block(gs, abs_brace)
                    self.characters[cid] = self._parse_character_block(cid, blk, alive=False)
                    needed.discard(cid)
                    if not needed:
                        return

    def _parse_character_block(self, cid: int, blk_bytes: bytes, alive: bool) -> CharacterRecord:
        blk = blk_bytes.decode("utf-8", errors="replace")
        rec = CharacterRecord(cid=cid, alive=alive)

        m = re.search(r'^\tfirst_name="([^"]*)"', blk, re.M)
        if m:
            rec.first_name = m.group(1)
        m = re.search(r"^\tbirth=([^\s]+)", blk, re.M)
        if m:
            rec.birth = parse_date(m.group(1))
        rec.female = "\n\tfemale=yes" in blk
        m = re.search(r"^\tnickname=([^\s]+)", blk, re.M)
        if m:
            rec.nickname_key = m.group(1)
        m = re.search(r'^\tnickname_text="([^"]*)"', blk, re.M)
        if m:
            rec.nickname_text = m.group(1)
        m = re.search(r"^\tculture=(\d+)", blk, re.M)
        if m:
            rec.culture_id = int(m.group(1))
        m = re.search(r"^\tfaith=(\d+)", blk, re.M)
        if m:
            rec.faith_id = int(m.group(1))
        m = re.search(r"^\tdynasty_house=(\d+)", blk, re.M)
        if m:
            rec.dynasty_house_id = int(m.group(1))

        # Family data
        m = re.search(r"\t\tprimary_spouse=(\d+)", blk)
        if m:
            rec.primary_spouse = int(m.group(1))
        m = re.search(r"\t\tchild=\{\s*([^}]*)\}", blk)
        if m:
            rec.children = [int(x) for x in m.group(1).split() if x.isdigit()]

        # Memories (present in both alive_data and dead_data)
        m = re.search(r"\t\tmemories=\{\s*([^}]*)\}", blk)
        if m:
            rec.memories = [int(x) for x in m.group(1).split() if x.isdigit()]

        if alive:
            # Gold (can be `gold={ value=X }` or `gold=X`)
            m = re.search(r"\t\tgold=\{\s*value=([\d.\-]+)", blk)
            if not m:
                m = re.search(r"\t\tgold=([\d.\-]+)", blk)
            if m:
                rec.gold = float(m.group(1))

            m = re.search(r"\t\tincome=([\d.\-]+)", blk)
            if m:
                rec.income = float(m.group(1))

            m = re.search(r"\t\tprestige=\{\s*currency=([\d.\-]+)", blk)
            if m:
                rec.prestige = float(m.group(1))

            m = re.search(r"\t\tpiety=\{\s*currency=([\d.\-]+)", blk)
            if m:
                rec.piety = float(m.group(1))

            m = re.search(r"\t\twars=\{\s*([^}]+)\}", blk)
            if m:
                vals = [int(x) for x in m.group(1).split() if x.lstrip("-").isdigit()]
                while len(vals) < 4:
                    vals.append(0)
                rec.wars_raw = vals[:4]

            m = re.search(r"\t\tlocation=\{\s*location=(\d+)", blk)
            if m:
                rec.location_province = int(m.group(1))

            # Adventurer & travel variables (fixed-point scaled by 100000)
            for flag_name, attr in (
                ("laamp_total_noncrim_contracts_successfully_completed", "contracts_noncrim"),
                ("laamp_total_crim_contracts_successfully_completed", "contracts_crim"),
                ("travel_provinces_traversed", "provinces_traversed"),
            ):
                vm = re.search(
                    rf"flag={flag_name}\s+data=\{{\s*type=value(?:\s+identity=(\d+))?",
                    blk,
                )
                if vm and vm.group(1):
                    setattr(rec, attr, int(round(int(vm.group(1)) / 100000.0)))

            # Landed data
            ld_pos = blk.find("\n\tlanded_data={")
            if ld_pos != -1:
                ld = blk[ld_pos:]
                m = re.search(r"\t\tdomain=\{\s*([^}]*)\}", ld)
                if m:
                    rec.domain = [int(x) for x in m.group(1).split() if x.isdigit()]
                m = re.search(r"\t\tgovernment=([^\s]+)", ld)
                if m:
                    rec.government = m.group(1)
                m = re.search(r"\t\tdread=([\d.\-]+)", ld)
                if m:
                    rec.dread = float(m.group(1))
                m = re.search(r"\t\tstrength=(\d+)", ld)
                if m:
                    rec.strength = int(m.group(1))
                m = re.search(r"\t\tbalance=([\d.\-]+)", ld)
                if m:
                    rec.balance = float(m.group(1))
                m = re.search(r"\t\trealm_capital=(\d+)", ld)
                if m:
                    rec.realm_capital = int(m.group(1))
                m = re.search(r"\t\tlaws=\{\s*([^}]*)\}", ld)
                if m:
                    rec.laws = m.group(1).split()
                m = re.search(r"\t\tsuccession=\{\s*(\d+)", ld)
                if m:
                    rec.heir = int(m.group(1))
        else:
            dd_pos = blk.find("\n\tdead_data={")
            if dd_pos != -1:
                dd = blk[dd_pos:]
                m = re.search(r"\t\tdate=([^\s]+)", dd)
                if m:
                    rec.death_date = parse_date(m.group(1))
                m = re.search(r"\t\treason=([^\s]+)", dd)
                if m:
                    rec.death_reason = m.group(1)
                m = re.search(r"\t\tdomain=\{\s*([^}]*)\}", dd)
                if m:
                    rec.domain = [int(x) for x in m.group(1).split() if x.isdigit()]
                m = re.search(r"\t\tgovernment=([^\s]+)", dd)
                if m:
                    rec.government = m.group(1)

        return rec

    def fetch_memories(self, mids: Iterable[int]) -> None:
        needed = {int(m) for m in mids if int(m) not in self.memories}
        if not needed or not self._gs:
            return
        s, e = self._section_span("character_memory_manager", "diarchies")
        if s == -1:
            return
        gs = self._gs
        for m in re.finditer(rb"\n\t\t(\d+)=\{", gs[s:e]):
            mid = int(m.group(1))
            if mid in needed:
                abs_brace = s + m.end() - 1
                blk, _ = extract_balanced_block(gs, abs_brace)
                self.memories[mid] = self._parse_memory_block(mid, blk)
                needed.discard(mid)
                if not needed:
                    return

    def _parse_memory_block(self, mid: int, blk_bytes: bytes) -> MemoryRecord:
        blk = blk_bytes.decode("utf-8", errors="replace")
        mt = re.search(r"\ttype=([^\s]+)", blk)
        md = re.search(r"\tcreation_date=([^\s]+)", blk)
        rec = MemoryRecord(
            mid=mid,
            mtype=mt.group(1) if mt else "unknown",
            date=parse_date(md.group(1)) if md else (0, 0, 0),
        )
        mp = re.search(r"\tparticipants=\{([^}]*)\}", blk)
        if mp:
            for pm in re.finditer(r"([a-zA-Z0-9_]+)=(\d+)", mp.group(1)):
                rec.participants[pm.group(1)] = int(pm.group(2))

        # Parse variables (war_title, war_cb, reason, adventurer_creation_reason, etc.)
        for vm in re.finditer(
            r"flag=([a-zA-Z0-9_]+)\s+data=\{\s*type=([a-zA-Z0-9_]+)\s+(?:identity|flag|key)=([^\s}]+)",
            blk,
        ):
            rec.variables[vm.group(1)] = (vm.group(2), vm.group(3).strip('"'))
        return rec

    # -- Name & Realm Resolution Helpers --

    def resolve_title_name(self, tid: Optional[int], include_article: bool = False) -> str:
        if tid is None or tid not in self.titles:
            return "—"
        tr = self.titles[tid]
        if tr.name:
            base = self.loc.get(tr.name) or tr.name
        else:
            base = self.loc.resolve_title_key(tr.key)
        if include_article and tr.article and not base.lower().startswith(tr.article.lower()):
            return f"{tr.article}{base}".strip()
        return base

    def resolve_char_name(self, cid: Optional[int], with_house: bool = False, with_nickname: bool = False) -> str:
        if cid is None or cid == UINT32_MAX:
            return "—"
        ch = self.characters.get(cid)
        if not ch:
            return f"Персонаж #{cid}"
        raw_first = self.loc.get(ch.first_name) or decode_ck3_name(ch.first_name) or f"#{cid}"
        name = raw_first
        if with_nickname:
            nick = self.loc.resolve_nickname(ch.nickname_text, ch.nickname_key)
            if nick:
                name = f"{name} {nick}"
        if with_house and ch.dynasty_house_id is not None:
            hinfo = self.houses.get(ch.dynasty_house_id)
            if hinfo and hinfo.get("name"):
                hname = self.loc.resolve_dynasty(hinfo["name"])
                if hname and hname != "—":
                    name = f"{name} ({hname})"
        return name

    def get_primary_title_id(self, cid: int) -> Optional[int]:
        ch = self.characters.get(cid)
        if ch and ch.domain:
            # domain[0] is the true primary title in CK3
            if ch.domain[0] in self.titles:
                return ch.domain[0]
        return self.char_primary_title.get(cid)

    def get_political_status(self, cid: int) -> Dict[str, Any]:
        ch = self.characters.get(cid)
        pt_id = self.get_primary_title_id(cid)
        pt = self.titles.get(pt_id) if pt_id is not None else None

        if ch and ch.government == "landless_adventurer_government":
            return {
                "status": "adventurer",
                "status_uk": "Авантюрист",
                "liege_char_id": None,
                "liege_name": None,
                "liege_title": None,
                "top_liege_title": None,
            }

        # Check de facto liege (vassal)
        liege_cid = None
        if pt and pt.de_facto_liege is not None and pt.de_facto_liege in self.titles:
            cand = self.titles[pt.de_facto_liege].holder
            if cand is not None and cand != cid:
                liege_cid = cand
        if liege_cid is None:
            liege_cid = self.char_liege.get(cid)

        if liege_cid is not None:
            l_pt_id = self.get_primary_title_id(liege_cid)
            # Walk up to top liege
            top_cid = liege_cid
            seen = {cid, top_cid}
            while top_cid in self.char_liege and self.char_liege[top_cid] not in seen:
                top_cid = self.char_liege[top_cid]
                seen.add(top_cid)
            top_pt_id = self.get_primary_title_id(top_cid)
            return {
                "status": "vassal",
                "status_uk": "Васал",
                "liege_char_id": liege_cid,
                "liege_name": self.resolve_char_name(liege_cid),
                "liege_title": self.resolve_title_name(l_pt_id),
                "top_liege_title": self.resolve_title_name(top_pt_id) if top_cid != liege_cid else None,
            }

        # Check tributary status (Khans of the Steppe / 1.16+ nomadic tributaries)
        for suz_cid, grp in self.vassal_contracts.get(cid, []):
            if "tributary" in grp and suz_cid != cid:
                s_pt_id = self.get_primary_title_id(suz_cid)
                return {
                    "status": "tributary",
                    "status_uk": "Данник",
                    "liege_char_id": suz_cid,
                    "liege_name": self.resolve_char_name(suz_cid),
                    "liege_title": self.resolve_title_name(s_pt_id),
                    "top_liege_title": None,
                    "contract_group": grp,
                }

        return {
            "status": "independent",
            "status_uk": "Незалежний",
            "liege_char_id": None,
            "liege_name": None,
            "liege_title": None,
            "top_liege_title": None,
        }

    def get_realm_counties(self, cid: int) -> Tuple[List[str], List[str]]:
        """
        Return `(domain_county_keys, realm_county_keys)` for character `cid`.
        `domain_county_keys`: `c_*` titles held directly by `cid`.
        `realm_county_keys`: `c_*` titles held by `cid` or any direct/indirect de facto vassal.
        """
        ch = self.characters.get(cid)
        if ch and ch.government == "landless_adventurer_government":
            return ([], [])

        # BFS over de facto vassals
        members: Set[int] = {cid}
        queue = [cid]
        while queue:
            cur = queue.pop()
            for v in self.char_vassals.get(cur, ()):
                if v not in members:
                    members.add(v)
                    queue.append(v)

        domain_c: List[str] = []
        realm_c: List[str] = []
        for member in members:
            for tid in self.char_titles.get(member, ()):
                tr = self.titles[tid]
                if tr.key.startswith("c_"):
                    realm_c.append(tr.key)
                    if member == cid:
                        domain_c.append(tr.key)
        return (domain_c, realm_c)

    def avg_development(self, county_keys: List[str]) -> Optional[float]:
        if not county_keys:
            return None
        devs = [self.counties[k]["development"] for k in county_keys if k in self.counties]
        if not devs:
            return None
        return round(sum(devs) / len(devs), 1)

    def build_character_snapshot(
        self,
        cid: int,
        player_name: str,
        pc: Optional[PlayedCharacterRecord] = None,
        active: bool = True,
    ) -> Dict[str, Any]:
        """Build a complete structured snapshot dict for a player's ruler."""
        if cid not in self.characters:
            self.fetch_characters([cid])
        ch = self.characters.get(cid)
        if not ch:
            return {
                "player_name": player_name,
                "character_id": cid,
                "active": active,
                "alive": False,
                "ruler_name": f"#{cid}",
            }

        pt_id = self.get_primary_title_id(cid)
        pt = self.titles.get(pt_id) if pt_id is not None else None
        primary_title_name = self.resolve_title_name(pt_id) if pt else "—"
        tier = pt.tier if pt else ("adventurer" if ch.government == "landless_adventurer_government" else "c")
        if ch.government == "landless_adventurer_government":
            tier = "adventurer"

        # House & Dynasty
        house_name = "—"
        dynasty_name = "—"
        dynasty_id = None
        living_dynasty_members = 0
        if ch.dynasty_house_id is not None:
            hinfo = self.houses.get(ch.dynasty_house_id)
            if hinfo:
                house_name = self.loc.resolve_dynasty(hinfo.get("name", ""))
                dynasty_id = hinfo.get("dynasty", ch.dynasty_house_id)
                living_dynasty_members = self.dynasty_living_counts.get(dynasty_id, 0)
                # Parent founding house usually has hid == dynasty_id
                parent_h = self.houses.get(dynasty_id)
                if parent_h and parent_h.get("name"):
                    dynasty_name = self.loc.resolve_dynasty(parent_h["name"])
                else:
                    dynasty_name = house_name

        # Faith & Culture
        faith_name = "—"
        if ch.faith_id is not None and ch.faith_id in self.faiths:
            finfo = self.faiths[ch.faith_id]
            faith_name = self.loc.resolve_faith(finfo["tag"], finfo["name"])
        culture_name = "—"
        if ch.culture_id is not None and ch.culture_id in self.cultures:
            cinfo = self.cultures[ch.culture_id]
            culture_name = self.loc.resolve_culture(cinfo["name"], cinfo["template"])

        # Political status
        pol = self.get_political_status(cid)

        # Counties & Development
        domain_counties, realm_counties = self.get_realm_counties(cid)
        avg_dom_dev = self.avg_development(domain_counties)
        avg_realm_dev = self.avg_development(realm_counties)

        # Wars from legacy + live ruler alive_data.wars
        wars_off = 0
        wars_def = 0
        if pc and pc.legacy:
            for idx, leg in enumerate(pc.legacy):
                if idx == len(pc.legacy) - 1 and leg.character_id == cid and ch.alive:
                    # Live ruler's wars are tracked in alive_data.wars until succession
                    wars_off += ch.wars_raw[0]
                    wars_def += ch.wars_raw[1]
                else:
                    wars_off += leg.wars_raw[0]
                    wars_def += leg.wars_raw[1]
        else:
            wars_off = ch.wars_raw[0]
            wars_def = ch.wars_raw[1]

        # Adventurer details
        is_adventurer = ch.government == "landless_adventurer_government"
        adventurer_info: Optional[Dict[str, Any]] = None
        if is_adventurer:
            dom = None
            if pt and pt.domicile is not None:
                dom = self.domiciles_by_id.get(pt.domicile)
            if dom is None and pt_id is not None:
                dom = self.domiciles_by_title.get(pt_id)
            purpose_key = next((l for l in ch.laws if l.startswith("camp_purpose_")), "")
            adventurer_info = {
                "camp_name": primary_title_name,
                "camp_purpose": purpose_key,
                "camp_purpose_uk": CAMP_PURPOSE_LABELS_UK.get(purpose_key, humanize_key(purpose_key, ("camp_purpose_",))),
                "camp_tier": dom.camp_tier if dom else None,
                "provisions": round(dom.provisions, 1) if dom else None,
                "contracts_completed": ch.contracts_noncrim + ch.contracts_crim,
                "contracts_noncrim": ch.contracts_noncrim,
                "contracts_crim": ch.contracts_crim,
                "provinces_traversed": ch.provinces_traversed,
            }

        nick = self.loc.resolve_nickname(ch.nickname_text, ch.nickname_key)
        ref_date = self.date if ch.alive else ch.death_date
        age = calc_age(ch.birth, ref_date)

        return {
            "player_name": player_name,
            "active": active,
            "character_id": cid,
            "alive": ch.alive,
            "ruler_name": self.loc.get(ch.first_name) or decode_ck3_name(ch.first_name),
            "nickname": nick,
            "age": age,
            "female": ch.female,
            "dynasty_id": dynasty_id,
            "dynasty_name": dynasty_name,
            "house_name": house_name,
            "faith": faith_name,
            "culture": culture_name,
            "government": ch.government,
            "government_uk": GOVERNMENT_LABELS_UK.get(ch.government, humanize_key(ch.government)),
            "primary_title_id": pt_id,
            "primary_title_key": pt.key if pt else "",
            "primary_title": primary_title_name,
            "tier": tier,
            "tier_uk": TIER_LABELS_UK.get(tier, tier),
            "is_adventurer": is_adventurer,
            "political_status": pol,
            "held_counties": len(domain_counties),
            "realm_size": len(realm_counties),
            "avg_domain_dev": avg_dom_dev,
            "avg_realm_dev": avg_realm_dev,
            "gold": round(ch.gold, 1),
            "income": round(ch.balance if ch.balance else ch.income, 2),
            "prestige": round(ch.prestige, 1),
            "piety": round(ch.piety, 1),
            "dread": round(ch.dread, 1),
            "military_strength": ch.strength,
            "living_dynasty_members": living_dynasty_members,
            "wars_offensive_total": wars_off,
            "wars_defensive_total": wars_def,
            "provinces_traversed": ch.provinces_traversed,
            "adventurer": adventurer_info,
            "legacy_count": len(pc.legacy) if pc else 0,
        }


# ---------------------------------------------------------------------------
# Title History Parser
# ---------------------------------------------------------------------------


def parse_title_history(history_raw: str) -> List[Tuple[Tuple[int, int, int], str, Optional[int]]]:
    """
    Parse a title's `history={ ... }` block into sorted entries of
    `(date, change_type, holder_cid)`.
    """
    if not history_raw or len(history_raw) < 4:
        return []
    out: List[Tuple[Tuple[int, int, int], str, Optional[int]]] = []
    # Match either `DATE=CHAR_ID` or `DATE={ ... }`
    i = 1
    n = len(history_raw)
    date_re = re.compile(r"(-?\d+\.\d+\.\d+)=")
    while i < n:
        m = date_re.search(history_raw, i)
        if not m:
            break
        dt = parse_date(m.group(1))
        val_pos = m.end()
        if val_pos >= n:
            break
        if history_raw[val_pos] == "{":
            # Extract balanced block
            depth = 0
            j = val_pos
            while j < n:
                ch = history_raw[j]
                if ch == "{":
                    depth += 1
                elif ch == "}":
                    depth -= 1
                    if depth == 0:
                        break
                j += 1
            inner = history_raw[val_pos : j + 1]
            mt = re.search(r"\btype=([^\s}]+)", inner)
            mh = re.search(r"\bholder=(\d+)", inner)
            ctype = mt.group(1) if mt else "transfer"
            holder = int(mh.group(1)) if mh else None
            out.append((dt, ctype, holder))
            i = j + 1
        else:
            mnum = re.match(r"(\d+)", history_raw[val_pos:])
            if mnum:
                out.append((dt, "inheritance", int(mnum.group(1))))
                i = val_pos + mnum.end()
            else:
                i = val_pos + 1
    return out


# ---------------------------------------------------------------------------
# Session Diff & Event Extraction
# ---------------------------------------------------------------------------


def is_player_active_in_single(pc: PlayedCharacterRecord, save: CK3Save) -> bool:
    if pc.player_slot >= 0 or pc.character_id != UINT32_MAX:
        return True
    eff_cid = pc.effective_character_id
    ch = save.characters.get(eff_cid) if eff_cid else None
    if ch and not ch.alive:
        return False
    # Recent activity within 15 years of save date
    best_dt = max(pc.last_court_event_date, pc.last_activity_date, pc.legacy[-1].date if pc.legacy else (0, 0, 0))
    if best_dt[0] > 0 and (save.date[0] - best_dt[0]) <= 15:
        return True
    return False


def is_player_active_in_session(
    curr_pc: PlayedCharacterRecord,
    prev_pc: Optional[PlayedCharacterRecord],
    prev_save: CK3Save,
    curr_save: CK3Save,
) -> bool:
    if curr_pc.player_slot >= 0 or curr_pc.character_id != UINT32_MAX:
        return True
    if prev_pc is None:
        return True
    if len(curr_pc.legacy) != len(prev_pc.legacy):
        return True
    if curr_pc.last_court_event_date > prev_save.date:
        return True
    if curr_pc.last_activity_date > prev_save.date:
        return True
    eff_cid = curr_pc.effective_character_id
    if eff_cid and eff_cid in curr_save.characters and curr_save.characters[eff_cid].alive:
        if prev_pc.last_court_event_date != curr_pc.last_court_event_date:
            return True
    return False


def format_memory_uk(
    mem: MemoryRecord,
    owner_cid: int,
    save: CK3Save,
    player_name: str,
) -> Optional[str]:
    """Render a high/medium-signal memory into a clean, gender-aware Ukrainian summary."""
    t = mem.mtype
    owner = save.resolve_char_name(owner_cid)
    ch = save.characters.get(owner_cid)
    fem = bool(ch and ch.female)
    p = mem.participants

    def g(masc: str, fem_form: str) -> str:
        return fem_form if fem else masc

    def p_name(key: str) -> str:
        cid = p.get(key)
        return save.resolve_char_name(cid, with_house=True) if cid is not None else "—"

    def var_title() -> str:
        vt = mem.variables.get("war_title") or mem.variables.get("title") or mem.variables.get("lost_title")
        if vt and vt[0] == "lt" and vt[1].isdigit():
            return save.resolve_title_name(int(vt[1]))
        return ""

    war_t = var_title()
    war_suffix = f" (за {war_t})" if war_t else ""

    if t == "became_landless_adventurer_memory":
        reason = mem.variables.get("adventurer_creation_reason", ("", ""))[1]
        reason_map = {
            "deposition": "після втрати земель",
            "voluntary": "добровільно",
            "exile": "через вигнання",
            "conquest": "після завоювання",
        }
        r_uk = reason_map.get(reason, reason)
        extra = f" ({r_uk})" if r_uk else ""
        return f"**{owner}** {g('став безземельним авантюристом', 'стала безземельною авантюристкою')}{extra}"
    if t == "war_won":
        return f"**{owner}** {g('виграв', 'виграла')} війну проти {p_name('loser')}{war_suffix}"
    if t == "war_lost":
        return f"**{owner}** {g('програв', 'програла')} війну проти {p_name('winner')}{war_suffix}"
    if t == "white_peace_memory":
        other = p.get("other_party") or p.get("enemy")
        return f"**{owner}** {g('уклав', 'уклала')} білий мир із {save.resolve_char_name(other, with_house=True)}{war_suffix}"
    if t == "offensive_war":
        return f"**{owner}** {g('розпочав', 'розпочала')} наступальну війну проти {p_name('other_party')}{war_suffix}"
    if t == "defensive_war":
        return f"**{owner}** {g('став', 'стала')} ціллю нападу з боку {p_name('other_party')}{war_suffix}"
    if t == "joined_allys_war":
        return f"**{owner}** {g('вступив', 'вступила')} у війну на боці союзника {p_name('ally')} проти {p_name('enemy')}"
    if t == "lost_title_memory":
        nh = p_name("new_holder") if "new_holder" in p else ""
        to_str = f" на користь {nh}" if nh else ""
        return f"**{owner}** {g('втратив', 'втратила')} титул{war_suffix}{to_str}"
    if t in ("gained_title_memory", "created_title_memory", "usurped_title_memory"):
        verb = {
            "gained_title_memory": g("отримав", "отримала"),
            "created_title_memory": g("створив", "створила"),
            "usurped_title_memory": g("узурпував", "узурпувала"),
        }[t]
        return f"**{owner}** {verb} титул{war_suffix}"
    if t in ("crusade_won", "great_holy_war_won"):
        return f"**{owner}** {g('переміг', 'перемогла')} у Великій Священній війні / Хрестовому поході"
    if t in ("crusade_lost", "great_holy_war_lost"):
        return f"**{owner}** {g('зазнав', 'зазнала')} поразки у Великій Священній війні / Хрестовому поході"
    if t == "joined_great_holy_war":
        return f"**{owner}** {g('приєднався', 'приєдналася')} до Великої Священної війни"
    if t in ("converted_faith", "created_faith", "reformed_faith"):
        verbs = {
            "converted_faith": f"{g('змінив', 'змінила')} віру",
            "created_faith": f"{g('створив', 'створила')} нову віру",
            "reformed_faith": f"{g('реформував', 'реформувала')} віру",
        }
        return f"**{owner}** {verbs[t]}"
    if t in ("converted_culture", "diverged_culture", "hybridized_culture"):
        verbs = {
            "converted_culture": f"{g('змінив', 'змінила')} культуру",
            "diverged_culture": f"{g('відокремив', 'відокремила')} нову культуру",
            "hybridized_culture": f"{g('гібридизував', 'гібридизувала')} культуру",
        }
        return f"**{owner}** {verbs[t]}"
    if t == "imprisoned":
        return f"**{owner}** {g('потрапив', 'потрапила')} до полону до {p_name('imprisoner')}"
    if t == "released_from_prison_memory":
        return f"**{owner}** {g('звільнений', 'звільнена')} з полону від {p_name('imprisoner')}"
    if t == "escaped_from_prison_memory":
        return f"**{owner}** {g('втік', 'втекла')} з полону від {p_name('imprisoner')}"
    if t == "successful_murder":
        return f"**{owner}** {g('організував', 'організувала')} успішне вбивство {p_name('victim')}"
    if t == "held_a_coronation_memory":
        return f"**{owner}** {g('провів', 'провела')} коронацію (коронував: {p_name('coronator')})"
    if t == "conquest_oath_memory":
        return f"**{owner}** {g('склав', 'склала')} присягу завоювання"
    if t == "became_nemesis":
        return f"**{owner}** {g('здобув', 'здобула')} заклятого ворога — {p_name('nemesis')}"
    if t == "ce1_contracted_epidemic":
        return f"**{owner}** {g('заразився', 'заразилася')} під час епідемії"
    if t == "hostage_created_home_court":
        return f"**{owner}** {g('передав', 'передала')} заручника {p_name('hostage')} до двору {p_name('warden')}"
    if t == "hostage_created_warden":
        return f"**{owner}** {g('отримав', 'отримала')} заручника {p_name('hostage')} від {p_name('home_court')}"
    if t == "married":
        return f"**{owner}** {g('уклав', 'уклала')} шлюб із {p_name('spouse')}"
    if t == "first_born":
        return f"У **{owner}** народився первісток — {p_name('child')}"
    if t == "twins_born":
        return f"У **{owner}** народилися близнюки — {p_name('child')} та {p_name('child_2')}"
    if t == "spouse_died":
        return f"Помер(ла) чоловік/дружина **{owner}** — {p_name('dead_relation')}"
    if t == "became_rivals":
        return f"**{owner}** {g('став суперником', 'стала суперницею')} з {p_name('rival')}"
    if t == "relative_died":
        dr_cid = p.get("dead_relation")
        dr_ch = save.characters.get(dr_cid) if dr_cid else None
        verb = "Померла" if (dr_ch and dr_ch.female) else "Помер"
        return f"{verb} родич **{owner}** — {p_name('dead_relation')}"
    return None


def compute_session_diff(
    prev_save: CK3Save,
    curr_save: CK3Save,
    include_inactive: bool = False,
    include_medium_memories: bool = False,
) -> Dict[str, Any]:
    prev_by_name = {pc.player_name: pc for pc in prev_save.played_characters}
    curr_by_name = {pc.player_name: pc for pc in curr_save.played_characters}
    all_names = list(dict.fromkeys([pc.player_name for pc in curr_save.played_characters] + [pc.player_name for pc in prev_save.played_characters]))

    players_diff: List[Dict[str, Any]] = []
    # Map (player_name -> list of (cid, start_date, end_date)) for played characters during session
    session_played_windows: Dict[str, List[Tuple[int, Tuple[int, int, int], Tuple[int, int, int]]]] = {}
    all_session_player_cids: Set[int] = set()
    cid_to_player: Dict[int, str] = {}
    major_player_tids: Set[int] = set()

    for pname in all_names:
        prev_pc = prev_by_name.get(pname)
        curr_pc = curr_by_name.get(pname)
        if curr_pc is None:
            continue  # Dropped before curr_save (rare)
        active = is_player_active_in_session(curr_pc, prev_pc, prev_save, curr_save)
        if not active and not include_inactive:
            continue

        curr_cid = curr_pc.effective_character_id
        if curr_cid is None:
            continue

        # Determine previous baseline character
        is_new_player = prev_pc is None
        prev_cid: Optional[int] = None
        if prev_pc is not None:
            prev_cid = prev_pc.effective_character_id
        elif curr_pc.legacy:
            # New player in this session: try to look up their starting character in prev_save for true deltas!
            cand = curr_pc.legacy[0].character_id
            prev_save.fetch_characters([cand])
            if cand in prev_save.characters:
                prev_cid = cand

        prev_snap = (
            prev_save.build_character_snapshot(prev_cid, pname, prev_pc, active=not is_new_player)
            if prev_cid is not None
            else None
        )
        curr_snap = curr_save.build_character_snapshot(curr_cid, pname, curr_pc, active=active)

        # Track major titles held by this player in prev or curr save
        if prev_snap and prev_snap.get("primary_title_id"):
            major_player_tids.add(prev_snap["primary_title_id"])
        if curr_snap.get("primary_title_id"):
            major_player_tids.add(curr_snap["primary_title_id"])
        for cid_chk, sv in ((prev_cid, prev_save), (curr_cid, curr_save)):
            if cid_chk is not None:
                for tid in sv.char_titles.get(cid_chk, ()):
                    if sv.titles[tid].tier in ("h", "e", "k", "d", "adventurer"):
                        major_player_tids.add(tid)

        # Build exact control windows for characters played by this player during (prev_date, curr_date]
        windows: List[Tuple[int, Tuple[int, int, int], Tuple[int, int, int]]] = []
        leg = curr_pc.legacy
        for idx, entry in enumerate(leg):
            w_start = entry.date
            w_end = leg[idx + 1].date if idx + 1 < len(leg) else curr_save.date
            # Overlaps session (prev_date, curr_date]?
            if w_end >= prev_save.date and w_start <= curr_save.date:
                eff_start = max(w_start, prev_save.date)
                windows.append((entry.character_id, eff_start, w_end))
                all_session_player_cids.add(entry.character_id)
                cid_to_player[entry.character_id] = pname
        session_played_windows[pname] = windows

        # Compute deltas
        def diff_num(key: str, is_float: bool = False) -> Optional[float]:
            if not prev_snap:
                return None
            a = prev_snap.get(key)
            b = curr_snap.get(key)
            if a is None or b is None:
                return None
            return round(b - a, 2) if is_float else (b - a)

        deltas = {
            "held_counties": diff_num("held_counties"),
            "realm_size": diff_num("realm_size"),
            "avg_domain_dev": diff_num("avg_domain_dev", is_float=True),
            "avg_realm_dev": diff_num("avg_realm_dev", is_float=True),
            "gold": diff_num("gold", is_float=True),
            "income": diff_num("income", is_float=True),
            "prestige": diff_num("prestige", is_float=True),
            "piety": diff_num("piety", is_float=True),
            "dread": diff_num("dread", is_float=True),
            "military_strength": diff_num("military_strength"),
            "living_dynasty_members": diff_num("living_dynasty_members"),
            "wars_offensive": diff_num("wars_offensive_total"),
            "wars_defensive": diff_num("wars_defensive_total"),
            "title_changed": (prev_snap["primary_title"] != curr_snap["primary_title"]) if prev_snap else False,
            "faith_changed": (prev_snap["faith"] != curr_snap["faith"]) if prev_snap else False,
            "culture_changed": (prev_snap["culture"] != curr_snap["culture"]) if prev_snap else False,
            "status_changed": (
                prev_snap["political_status"]["status"] != curr_snap["political_status"]["status"]
                or prev_snap["political_status"].get("liege_title") != curr_snap["political_status"].get("liege_title")
            )
            if prev_snap
            else False,
        }

        players_diff.append(
            {
                "player_name": pname,
                "active_in_session": active,
                "new_in_session": is_new_player,
                "previous": prev_snap,
                "current": curr_snap,
                "deltas": deltas,
                "session_wars_won": 0,
                "session_wars_lost": 0,
            }
        )

    # Fetch all memories for all characters played during the session
    curr_save.fetch_characters(all_session_player_cids)
    needed_mids: Set[int] = set()
    for cid in all_session_player_cids:
        ch = curr_save.characters.get(cid)
        if ch:
            needed_mids.update(ch.memories)
    curr_save.fetch_memories(needed_mids)

    # Collect all participant character IDs from session-window memories so we can resolve their names!
    participant_cids: Set[int] = set()
    filtered_memories: List[Tuple[Tuple[int, int, int], str, int, MemoryRecord]] = []
    p_war_counts: Dict[str, List[int]] = defaultdict(lambda: [0, 0])  # [won, lost]

    for pname, windows in session_played_windows.items():
        seen_mids: Set[int] = set()
        for cid, w_start, w_end in windows:
            ch = curr_save.characters.get(cid)
            if not ch:
                continue
            for mid in ch.memories:
                if mid in seen_mids:
                    continue
                mem = curr_save.memories.get(mid)
                if not mem:
                    continue
                # Strict lower bound > prev_save.date (unless same day as succession on prev_save.date)
                if not (prev_save.date < mem.date <= curr_save.date):
                    continue
                if not (w_start <= mem.date <= w_end):
                    continue
                seen_mids.add(mid)

                if mem.mtype == "war_won":
                    p_war_counts[pname][0] += 1
                elif mem.mtype == "war_lost":
                    p_war_counts[pname][1] += 1

                # Filter signal level
                keep = False
                if mem.mtype in HIGH_SIGNAL_MEMORIES:
                    keep = True
                elif include_medium_memories and mem.mtype in MEDIUM_SIGNAL_MEMORIES:
                    keep = True
                elif mem.mtype == "relative_died":
                    dr = mem.participants.get("dead_relation")
                    if dr in all_session_player_cids:
                        keep = True
                if keep:
                    filtered_memories.append((mem.date, pname, cid, mem))
                    participant_cids.update(mem.participants.values())

    # Update session war won/lost counts on players_diff
    for pd in players_diff:
        w, l = p_war_counts.get(pd["player_name"], [0, 0])
        pd["session_wars_won"] = w
        pd["session_wars_lost"] = l

    # Collect title history changes in (prev_save.date, curr_save.date]
    raw_title_events: List[Tuple[Tuple[int, int, int], int, str, Optional[int], Optional[int]]] = []
    for tid, tr in curr_save.titles.items():
        if tr.tier == "b" or not tr.history_raw:
            continue
        hist = parse_title_history(tr.history_raw)
        if not hist:
            continue
        for idx, (dt, ctype, new_holder) in enumerate(hist):
            if not (prev_save.date < dt <= curr_save.date):
                continue
            old_holder = hist[idx - 1][2] if idx > 0 else None
            involves_player = (new_holder in all_session_player_cids) or (old_holder in all_session_player_cids)
            is_major_player_title = tid in major_player_tids
            if not (involves_player or is_major_player_title):
                continue
            # Filter noisy county inheritances; keep all major title changes (e/k/d/adventurer) or significant non-inheritance changes
            if tr.tier == "c" and ctype == "inheritance":
                continue
            if ctype == "inheritance" and not (tr.tier in ("h", "e", "k", "adventurer") and involves_player):
                continue
            if ctype == "granted" and tr.tier == "c":
                continue
            raw_title_events.append((dt, tid, ctype, old_holder, new_holder))
            if new_holder is not None:
                participant_cids.add(new_holder)
            if old_holder is not None:
                participant_cids.add(old_holder)

    # Resolve all participant characters in one fast pass!
    curr_save.fetch_characters(participant_cids)

    # Assemble chronological events list
    events: List[Dict[str, Any]] = []

    # 1. Successions & Character Switches from legacy
    succession_deaths: Set[Tuple[Tuple[int, int, int], int]] = set()
    for pname in all_names:
        curr_pc = curr_by_name.get(pname)
        prev_pc = prev_by_name.get(pname)
        if not curr_pc:
            continue
        if not is_player_active_in_session(curr_pc, prev_pc, prev_save, curr_save) and not include_inactive:
            continue

        prev_len = len(prev_pc.legacy) if prev_pc else 0
        for idx, entry in enumerate(curr_pc.legacy):
            if idx < prev_len:
                continue
            if entry.date < prev_save.date or entry.date > curr_save.date:
                continue
            new_ch_name = curr_save.resolve_char_name(entry.character_id, with_house=True)
            if idx == 0 and prev_pc is None:
                # Player joined the campaign in this session
                pt_id = curr_save.get_primary_title_id(entry.character_id)
                pt_name = curr_save.resolve_title_name(pt_id)
                summary = f"Гравець **{pname}** приєднався до кампанії за **{new_ch_name}** ({pt_name})"
                ev_type = "player_joined"
            else:
                prev_leg = curr_pc.legacy[idx - 1] if idx > 0 else None
                if prev_leg:
                    old_ch = curr_save.characters.get(prev_leg.character_id)
                    old_name = curr_save.resolve_char_name(prev_leg.character_id)
                    if old_ch and not old_ch.alive and old_ch.death_date == entry.date:
                        reason_uk = DEATH_REASON_LABELS_UK.get(
                            old_ch.death_reason, humanize_key(old_ch.death_reason, ("death_",))
                        )
                        died_v = "померла" if old_ch.female else "помер"
                        summary = f"Зміна правителя: **{old_name}** {died_v} ({reason_uk}) → новий правитель **{new_ch_name}**"
                        ev_type = "succession"
                        succession_deaths.add((entry.date, prev_leg.character_id))
                    else:
                        summary = f"Зміна персонажа: **{old_name}** → **{new_ch_name}**"
                        ev_type = "character_switch"
                else:
                    summary = f"Новий правитель: **{new_ch_name}**"
                    ev_type = "succession"

            events.append(
                {
                    "date": format_date(entry.date),
                    "date_sort": list(entry.date),
                    "category": ev_type,
                    "player": pname,
                    "character_id": entry.character_id,
                    "summary_uk": summary,
                }
            )

    # 2. High-signal memories
    for dt, pname, cid, mem in filtered_memories:
        # Suppress relative_died when already captured by a succession event on the same date
        if mem.mtype == "relative_died":
            dr = mem.participants.get("dead_relation")
            if dr is not None and (dt, dr) in succession_deaths:
                continue
        text = format_memory_uk(mem, cid, curr_save, pname)
        if not text:
            continue
        resolved_parts = {
            k: {"id": v, "name": curr_save.resolve_char_name(v, with_house=True)}
            for k, v in mem.participants.items()
        }
        events.append(
            {
                "date": format_date(dt),
                "date_sort": list(dt),
                "category": "memory",
                "memory_type": mem.mtype,
                "player": pname,
                "character_id": cid,
                "participants": resolved_parts,
                "summary_uk": text,
            }
        )

    # 3. Significant Title History Changes
    for dt, tid, ctype, old_h, new_h in raw_title_events:
        tr = curr_save.titles[tid]
        tname = curr_save.resolve_title_name(tid)
        tier_uk = TIER_LABELS_UK.get(tr.tier, tr.tier)
        ctype_uk = TITLE_CHANGE_LABELS_UK.get(ctype, humanize_key(ctype))

        p_involved = cid_to_player.get(new_h) or cid_to_player.get(old_h) or "Світ"
        old_name = curr_save.resolve_char_name(old_h, with_house=True) if old_h else None
        new_name = curr_save.resolve_char_name(new_h, with_house=True) if new_h else None

        if ctype == "created":
            if tr.tier == "adventurer":
                summary = f"Створено табір авантюристів **{tname}** (лідер: {new_name})"
            else:
                summary = f"Створено титул **{tname}** ({tier_uk}) — власник {new_name}"
        elif ctype == "destroyed":
            summary = f"Знищено титул **{tname}** ({tier_uk})"
        elif old_name and new_name and old_h != new_h:
            summary = f"Титул **{tname}** ({tier_uk}) перейшов від {old_name} до {new_name} ({ctype_uk})"
        elif new_name:
            summary = f"Титул **{tname}** ({tier_uk}) отримав(ла) {new_name} ({ctype_uk})"
        else:
            continue

        events.append(
            {
                "date": format_date(dt),
                "date_sort": list(dt),
                "category": "title_change",
                "change_type": ctype,
                "title_id": tid,
                "title_key": tr.key,
                "title_name": tname,
                "player": p_involved,
                "summary_uk": summary,
            }
        )

    # Deduplicate near-identical events on the exact same date & player, then sort chronologically
    events.sort(key=lambda e: (e["date_sort"], e["player"], e["category"]))
    deduped: List[Dict[str, Any]] = []
    seen_keys: Set[Tuple[str, str, str]] = set()
    for ev in events:
        k = (ev["date"], ev["player"], ev["summary_uk"])
        if k not in seen_keys:
            seen_keys.add(k)
            deduped.append(ev)

    # Sort players_diff: landed by realm_size desc, then adventurers
    players_diff.sort(
        key=lambda p: (
            0 if p["active_in_session"] else 1,
            1 if p["current"].get("is_adventurer") else 0,
            -(p["current"].get("realm_size") or 0),
            -(p["current"].get("avg_domain_dev") or 0),
        )
    )

    return {
        "meta": {
            "prev_save": str(prev_save.path),
            "curr_save": str(curr_save.path),
            "prev_date": format_date(prev_save.date),
            "curr_date": format_date(curr_save.date),
            "years_elapsed": round(
                (curr_save.date[0] - prev_save.date[0])
                + (curr_save.date[1] - prev_save.date[1]) / 12.0,
                1,
            ),
            "game_version": curr_save.version,
            "parse_seconds": round(prev_save.parse_time_s + curr_save.parse_time_s, 2),
        },
        "players": players_diff,
        "events": deduped,
    }


# ---------------------------------------------------------------------------
# Markdown Report Generators (Ukrainian EVENTS.md style)
# ---------------------------------------------------------------------------


def _status_str_uk(pol: Dict[str, Any]) -> str:
    st = pol.get("status")
    if st == "adventurer":
        return "🏕️ Авантюрист"
    if st == "vassal":
        lt = pol.get("liege_title") or pol.get("liege_name") or "?"
        top = pol.get("top_liege_title")
        if top and top != lt:
            return f"🔗 Васал ({lt} → {top})"
        return f"🔗 Васал ({lt})"
    if st == "tributary":
        lt = pol.get("liege_title") or pol.get("liege_name") or "?"
        return f"💰 Данник ({lt})"
    return "👑 Незалежний"


def _extract_session_date_label(save_path: Path) -> str:
    m = re.search(r"(\d{4}-\d{2}-\d{2})", save_path.name)
    return m.group(1) if m else save_path.stem


def render_diff_markdown(diff: Dict[str, Any]) -> str:
    meta = diff["meta"]
    session_label = _extract_session_date_label(Path(meta["curr_save"]))
    lines: List[str] = []

    lines.append(f"## звіт за {session_label}")
    lines.append("")
    lines.append(
        f"> **Ігрові дати:** `{meta['prev_date']}` → `{meta['curr_date']}` "
        f"(+{meta['years_elapsed']} р., CK3 {meta['game_version']})"
    )
    lines.append("")

    # Players section matching EVENTS.md style
    lines.append("### Гравці")
    lines.append("")
    for pd in diff["players"]:
        c = pd["current"]
        p = pd["previous"]
        title_str = c["primary_title"]
        if c["is_adventurer"]:
            title_str = f"{title_str} *(Авантюрист)*"
        elif p and p["primary_title"] != c["primary_title"]:
            title_str = f"{title_str} *(раніше: {p['primary_title']})*"
        tag = " *(новий у сесії)*" if pd["new_in_session"] else ""
        if not pd["active_in_session"]:
            tag += " *(неактивний)*"
        ruler = c["ruler_name"] + (f" {c['nickname']}" if c.get("nickname") else "")
        dyn = c["dynasty_name"] if c["dynasty_name"] == c["house_name"] else f"{c['house_name']} ({c['dynasty_name']})"
        lines.append(
            f"* **{title_str}** — `{pd['player_name']}`{tag} | "
            f"{ruler} ({c['age']} р., дім {dyn}) | {_status_str_uk(c['political_status'])}"
        )
    lines.append("")

    # Ledger table with deltas
    lines.append("### Ledger")
    lines.append("")
    lines.append(
        "| Держава / Табір | Гравець | Правитель (Вік) | Статус | Віра / Культура | "
        "🏰 Держава (Домен) | 📈 Dev (Домен) | 💰 Золото | ✨ Престиж | 🙏 Благочестя | "
        "💀 Страх | 👥 Династія | ⚔️ Війни (Сесія W/L) |"
    )
    lines.append(
        "| :--- | :--- | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |"
    )

    for pd in diff["players"]:
        c = pd["current"]
        d = pd["deltas"]
        ruler = c["ruler_name"] + (f" *{c['nickname']}*" if c.get("nickname") else "")
        age_s = f"{c['age']}р" if c.get("age") is not None else "?"
        status_s = _status_str_uk(c["political_status"])
        fc_s = f"{c['faith']} / {c['culture']}"

        if c["is_adventurer"]:
            adv = c.get("adventurer") or {}
            realm_s = f"0 ({fmt_delta(d['realm_size'])}) / 🏕️ Т{adv.get('camp_tier') or '?'}"
            dev_s = f"📜 {adv.get('contracts_completed', 0)} контр. / 🧭 {adv.get('provinces_traversed', 0)} пров."
        else:
            r_delta = f" ({fmt_delta(d['realm_size'])})" if d["realm_size"] is not None else ""
            realm_s = f"**{c['realm_size']}**{r_delta} ({c['held_counties']})"
            dev_val = f"{c['avg_realm_dev']:.1f}" if c["avg_realm_dev"] is not None else "—"
            dev_dom = f"{c['avg_domain_dev']:.1f}" if c["avg_domain_dev"] is not None else "—"
            dev_d = f" ({fmt_delta(d['avg_domain_dev'], True)})" if d["avg_domain_dev"] is not None else ""
            dev_s = f"{dev_val} ({dev_dom}{dev_d})"

        gold_s = f"{int(round(c['gold']))} ({fmt_delta(d['gold'])})"
        pres_s = f"{int(round(c['prestige']))} ({fmt_delta(d['prestige'])})"
        piet_s = f"{int(round(c['piety']))} ({fmt_delta(d['piety'])})"
        dread_s = f"{int(round(c['dread']))}"
        dyn_s = f"{c['living_dynasty_members']} ({fmt_delta(d['living_dynasty_members'])})"
        wars_s = (
            f"{c['wars_offensive_total']}н/{c['wars_defensive_total']}о "
            f"({pd['session_wars_won']}W/{pd['session_wars_lost']}L)"
        )

        lines.append(
            f"| **{c['primary_title']}** ({c['tier_uk']}) | `{pd['player_name']}` | "
            f"{ruler} ({age_s}) | {status_s} | {fc_s} | {realm_s} | {dev_s} | "
            f"{gold_s} | {pres_s} | {piet_s} | {dread_s} | {dyn_s} | {wars_s} |"
        )
    lines.append("")

    # Adventurer breakdown (if any player is currently an adventurer)
    adv_players = [pd for pd in diff["players"] if pd["current"].get("is_adventurer")]
    if adv_players:
        lines.append("#### Деталі авантюристів")
        lines.append("")
        for pd in adv_players:
            c = pd["current"]
            adv = c["adventurer"]
            lines.append(
                f"- **`{pd['player_name']}` — {adv['camp_name']}** "
                f"(призначення: {adv['camp_purpose_uk']}, рівень табору: {adv['camp_tier'] or '?'}, "
                f"провізія: {adv['provisions']}, виконано контрактів: {adv['contracts_completed']}, "
                f"пройдено провінцій: {adv['provinces_traversed']})"
            )
        lines.append("")

    # Key session shifts (auto-detected highlights)
    lines.append("### Помічені події")
    lines.append("")
    highlights: List[str] = []
    for pd in diff["players"]:
        c = pd["current"]
        p = pd["previous"]
        d = pd["deltas"]
        pname = pd["player_name"]
        if c["is_adventurer"] and (not p or not p["is_adventurer"]):
            prev_t = p["primary_title"] if p else "?"
            highlights.append(
                f"- **`{pname}` ({prev_t})** втратив землі й став безземельним авантюристом — **{c['primary_title']}**"
            )
        elif d["status_changed"]:
            prev_st = _status_str_uk(p["political_status"]) if p else "—"
            curr_st = _status_str_uk(c["political_status"])
            highlights.append(
                f"- **`{pname}` ({c['primary_title']})** змінив статус: {prev_st} → {curr_st}"
            )
        if d["title_changed"] and not c["is_adventurer"]:
            highlights.append(
                f"- **`{pname}`** змінив основний титул: **{p['primary_title']}** → **{c['primary_title']}**"
            )
        if d["faith_changed"]:
            highlights.append(
                f"- **`{pname}` ({c['primary_title']})** змінив віру: {p['faith']} → **{c['faith']}**"
            )
        if d["culture_changed"]:
            highlights.append(
                f"- **`{pname}` ({c['primary_title']})** змінив культуру: {p['culture']} → **{c['culture']}**"
            )
    if highlights:
        lines.extend(highlights)
        lines.append("")

    # Chronological timeline grouped by player or unified chronological
    lines.append("### Хронологія сесії")
    lines.append("")
    if not diff["events"]:
        lines.append("- *(Значущих подій не зафіксовано)*")
    else:
        for ev in diff["events"]:
            icon = {
                "succession": "👑",
                "character_switch": "🔄",
                "player_joined": "🆕",
                "title_change": "📜",
                "memory": _memory_icon(ev.get("memory_type", "")),
            }.get(ev["category"], "•")
            lines.append(f"- `{ev['date']}` {icon} **[{ev['player']}]** {ev['summary_uk']}")
    lines.append("")
    return "\n".join(lines)


def _memory_icon(mtype: str) -> str:
    if mtype == "became_landless_adventurer_memory":
        return "🏕️"
    if mtype == "war_won" or "crusade_won" in mtype:
        return "🏆"
    if mtype == "war_lost" or "crusade_lost" in mtype:
        return "💥"
    if "war" in mtype:
        return "⚔️"
    if "prison" in mtype or mtype == "imprisoned":
        return "⛓️"
    if "murder" in mtype or "execution" in mtype:
        return "🗡️"
    if "title" in mtype:
        return "📜"
    if "faith" in mtype:
        return "✝️"
    if "culture" in mtype:
        return "🎭"
    if "coronation" in mtype:
        return "👑"
    if "epidemic" in mtype:
        return "☣️"
    if mtype == "married":
        return "💍"
    if "born" in mtype:
        return "👶"
    return "•"


def build_single_save_report(save: CK3Save, include_inactive: bool = False) -> Tuple[Dict[str, Any], str]:
    players: List[Dict[str, Any]] = []
    for pc in save.played_characters:
        active = is_player_active_in_single(pc, save)
        if not active and not include_inactive:
            continue
        cid = pc.effective_character_id
        if cid is None:
            continue
        players.append(save.build_character_snapshot(cid, pc.player_name, pc, active=active))

    players.sort(
        key=lambda c: (
            0 if c["active"] else 1,
            1 if c["is_adventurer"] else 0,
            -(c.get("realm_size") or 0),
        )
    )

    payload = {
        "meta": {
            "save": str(save.path),
            "date": format_date(save.date),
            "game_version": save.version,
            "parse_seconds": round(save.parse_time_s, 2),
        },
        "players": players,
    }

    lines = [
        f"## Стан світу на `{format_date(save.date)}` (CK3 {save.version})",
        "",
        "| Держава / Табір | Гравець | Правитель (Вік) | Статус | Віра / Культура | 🏰 Держава (Домен) | 📈 Dev | 💰 Золото | ✨ Престиж | 🙏 Благочестя | 👥 Династія |",
        "| :--- | :--- | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for c in players:
        ruler = c["ruler_name"] + (f" *{c['nickname']}*" if c.get("nickname") else "")
        age_s = f"{c['age']}р" if c.get("age") is not None else "?"
        if c["is_adventurer"]:
            adv = c.get("adventurer") or {}
            realm_s = f"🏕️ Т{adv.get('camp_tier') or '?'}"
            dev_s = f"📜 {adv.get('contracts_completed', 0)} / 🧭 {adv.get('provinces_traversed', 0)}"
        else:
            realm_s = f"**{c['realm_size']}** ({c['held_counties']})"
            dev_s = f"{c['avg_realm_dev'] or '—'} ({c['avg_domain_dev'] or '—'})"
        lines.append(
            f"| **{c['primary_title']}** ({c['tier_uk']}) | `{c['player_name']}` | "
            f"{ruler} ({age_s}) | {_status_str_uk(c['political_status'])} | "
            f"{c['faith']} / {c['culture']} | {realm_s} | {dev_s} | "
            f"{int(round(c['gold']))} | {int(round(c['prestige']))} | "
            f"{int(round(c['piety']))} | {c['living_dynasty_members']} |"
        )
    lines.append("")
    return payload, "\n".join(lines)


# ---------------------------------------------------------------------------
# Stellaris Memory Vault Candidate Extractor (`--vault-candidates`)
# ---------------------------------------------------------------------------

NATURAL_DEATH_REASONS = {
    "",
    "death_natural_causes",
    "death_old_age",
    "death_ill",
    "death_sickly",
}


def _scan_special_buildings(save: CK3Save) -> Dict[int, str]:
    """Scan `provinces` section for `special_building_type=` -> {province_id: building_type}."""
    s, e = save._get_top_section("provinces")
    if s == -1:
        return {}
    chunk = save._gs[s:e]
    out: Dict[int, str] = {}
    re_sb = re.compile(rb"special_building_type=([^\s\}]+)")
    re_pid = re.compile(rb"\n\t(\d+)=\{\r?\n")
    # Fast scan: jump directly to each `special_building_type=` and look backwards for its province ID
    for m in re_sb.finditer(chunk):
        btype = m.group(1).decode("utf-8", errors="replace").strip('"')
        # Look back up to 2500 bytes for the enclosing `\n\t<pid>={` header
        lb_start = max(0, m.start() - 2500)
        window = chunk[lb_start : m.start()]
        p_matches = list(re_pid.finditer(window))
        if p_matches:
            pid = int(p_matches[-1].group(1))
            out[pid] = btype
    return out


def _resolve_province_owner(save: CK3Save, pid: int) -> Tuple[Optional[int], str, Optional[int]]:
    """Return `(top_liege_cid, barony_or_county_name, direct_holder_cid)` for a province ID."""
    tid = save.province_to_title.get(pid)
    if tid is None or tid not in save.titles:
        return (None, f"Province #{pid}", None)
    tr = save.titles[tid]
    name = save.resolve_title_name(tid)
    holder = tr.holder
    if holder is None and tr.de_jure_liege is not None and tr.de_jure_liege in save.titles:
        holder = save.titles[tr.de_jure_liege].holder
    if holder is None:
        return (None, name, None)
    top = holder
    seen = {top}
    while top in save.char_liege and save.char_liege[top] not in seen:
        top = save.char_liege[top]
        seen.add(top)
    return (top, name, holder)


def _scan_bloodlines(save: CK3Save) -> Dict[str, Any]:
    """Count living carriers of primary `blood_of_*` traits and flag crossovers/extinctions."""
    gs = save._gs
    if not gs:
        return {"counts": {}, "extinction_alerts": [], "crossovers": []}
    tl_pos = gs.find(b"\ntraits_lookup={")
    if tl_pos == -1:
        return {"counts": {}, "extinction_alerts": [], "crossovers": []}
    tl_end = gs.find(b"}", tl_pos)
    if tl_end == -1:
        return {"counts": {}, "extinction_alerts": [], "crossovers": []}
    trait_names = gs[tl_pos + len(b"\ntraits_lookup={") : tl_end].decode("utf-8", errors="replace").split()
    primary_idx: Dict[int, str] = {}
    for idx, tname in enumerate(trait_names):
        if (
            tname.startswith("blood_of_")
            and not tname.endswith("_secondary")
            and tname not in ("blood_of_the_winner", "blood_of_prophet")
        ):
            primary_idx[idx] = tname
    if not primary_idx:
        return {"counts": {}, "extinction_alerts": [], "crossovers": []}

    liv_s, liv_e = save._section_span("living", "dead_unprunable")
    if liv_s == -1:
        return {"counts": {}, "extinction_alerts": [], "crossovers": []}
    chunk = gs[liv_s:liv_e]

    counts: Dict[str, int] = {tname: 0 for tname in primary_idx.values()}
    crossovers_raw: List[Tuple[int, List[str]]] = []
    re_traits = re.compile(rb"\n\ttraits=\{\s*([^}]+)\}")
    re_cid = re.compile(rb"\n(\d+)=\{\r?\n")

    for m in re_traits.finditer(chunk):
        toks = m.group(1).split()
        matched: List[str] = []
        for tok in toks:
            if tok.isdigit():
                ti = int(tok)
                if ti in primary_idx:
                    tname = primary_idx[ti]
                    counts[tname] += 1
                    matched.append(tname)
        if len(matched) >= 2:
            lb_start = max(0, m.start() - 1500)
            c_matches = list(re_cid.finditer(chunk[lb_start : m.start()]))
            if c_matches:
                cid = int(c_matches[-1].group(1))
                crossovers_raw.append((cid, matched))

    # Keep notable crossovers (landed rulers first, cap at 8)
    crossovers_raw.sort(key=lambda item: (0 if item[0] in save.char_titles else 1, -len(item[1]), item[0]))
    crossovers_top = crossovers_raw[:8]
    if crossovers_top:
        save.fetch_characters([cid for cid, _ in crossovers_top])

    crossovers = [
        {
            "character_id": cid,
            "name": save.resolve_char_name(cid, with_house=True),
            "title": save.resolve_title_name(save.get_primary_title_id(cid)) if cid in save.char_titles else None,
            "bloodlines": bls,
        }
        for cid, bls in crossovers_top
    ]
    extinction_alerts = [
        {"trait": tname, "living_carriers": cnt}
        for tname, cnt in sorted(counts.items(), key=lambda kv: kv[1])
        if cnt < 5
    ]
    return {
        "counts": dict(sorted(counts.items(), key=lambda kv: -kv[1])),
        "extinction_alerts": extinction_alerts,
        "crossovers": crossovers,
    }


def _scan_player_artifacts(
    curr_save: CK3Save,
    player_cids: Set[int],
    cid_to_player: Dict[int, str],
    prev_date: Optional[Tuple[int, int, int]] = None,
) -> List[Dict[str, Any]]:
    """Extract famed/illustrious artifacts owned by players or stolen/claimed/conquered during the session."""
    s, e = curr_save._get_top_section("artifacts")
    if s == -1:
        return []
    sub = curr_save._gs.find(b"\n\tartifacts={", s, e)
    if sub == -1:
        return []
    # Bound artifacts={ ... } before house_claims / next sibling at tab-1
    sub_end = curr_save._gs.find(b"\n\t}\n", sub, e)
    if sub_end == -1:
        sub_end = e
    chunk = curr_save._gs[sub:sub_end]

    matches = list(re.finditer(rb"\n\t\t(\d+)=\{\r?\n", chunk))
    re_name = re.compile(rb'\t\t\tname="((?:[^"\\]|\\.)*)"')
    re_desc = re.compile(rb'\t\t\tdescription="((?:[^"\\]|\\.)*)"', re.S)
    re_type = re.compile(rb"\t\t\ttype=([^\s]+)")
    re_rarity = re.compile(rb"\t\t\trarity=([^\s]+)")
    re_owner = re.compile(rb"\t\t\towner=(\d+)")
    re_qual = re.compile(rb"\t\t\tquality=(\d+)")
    re_hist_entry = re.compile(
        rb"type=(taken_in_battle|taken_in_siege|conquest|stolen|won_in_duel|claimed_by_house|created)\s+date=([^\s\}]+)(.*?)\n\t\t\t\t\t\}",
        re.S,
    )

    found: List[Dict[str, Any]] = []
    extra_cids: Set[int] = set()

    for i, m in enumerate(matches):
        aid = int(m.group(1))
        bstart = m.end()
        bend = matches[i + 1].start() if i + 1 < len(matches) else len(chunk)
        blk = chunk[bstart:bend]

        mo = re_owner.search(blk)
        owner = int(mo.group(1)) if mo else None
        mr = re_rarity.search(blk)
        rarity = mr.group(1).decode("utf-8", errors="replace") if mr else "common"
        is_excalibur = b"excalibur_modifier" in blk

        owned_by_player = owner in player_cids
        keep_owned = owned_by_player and (rarity in ("illustrious", "famed") or is_excalibur)

        recent_events: List[Dict[str, Any]] = []
        if prev_date is not None:
            for hm in re_hist_entry.finditer(blk):
                htype = hm.group(1).decode("utf-8", errors="replace")
                hdate = parse_date(hm.group(2).decode("utf-8", errors="replace"))
                if not (prev_date < hdate <= curr_save.date):
                    continue
                hbody = hm.group(3)
                actor_m = re.search(rb"actor=(\d+)", hbody)
                recip_m = re.search(rb"recipient=(\d+)", hbody)
                actor_id = int(actor_m.group(1)) if actor_m else None
                recip_id = int(recip_m.group(1)) if recip_m else None
                if (actor_id in player_cids) or (recip_id in player_cids):
                    if rarity in ("illustrious", "famed", "masterwork") or is_excalibur or htype != "created":
                        recent_events.append(
                            {
                                "type": htype,
                                "date": format_date(hdate),
                                "actor_id": actor_id,
                                "recipient_id": recip_id,
                            }
                        )

        if not (keep_owned or recent_events):
            continue

        mn = re_name.search(blk)
        md = re_desc.search(blk)
        mt = re_type.search(blk)
        mq = re_qual.search(blk)
        name = mn.group(1).decode("utf-8", errors="replace") if mn else f"Artifact #{aid}"
        desc = clean_ck3_markup(md.group(1).decode("utf-8", errors="replace")) if md else ""
        if len(desc) > 220:
            desc = desc[:217].rstrip() + "..."

        if owner is not None:
            extra_cids.add(owner)
        for ev in recent_events:
            if ev["actor_id"]:
                extra_cids.add(ev["actor_id"])
            if ev["recipient_id"]:
                extra_cids.add(ev["recipient_id"])

        found.append(
            {
                "artifact_id": aid,
                "name": name,
                "type": mt.group(1).decode("utf-8", errors="replace") if mt else "",
                "rarity": rarity,
                "quality": int(mq.group(1)) if mq else 0,
                "owner_id": owner,
                "player": cid_to_player.get(owner) if owner is not None else None,
                "description": desc,
                "session_events": recent_events,
            }
        )

    if extra_cids:
        curr_save.fetch_characters(extra_cids)
    for item in found:
        item["owner_name"] = curr_save.resolve_char_name(item["owner_id"], with_house=True)
        for ev in item["session_events"]:
            ev["actor_name"] = curr_save.resolve_char_name(ev["actor_id"], with_house=True) if ev["actor_id"] else None
            ev["recipient_name"] = (
                curr_save.resolve_char_name(ev["recipient_id"], with_house=True) if ev["recipient_id"] else None
            )
            if not item["player"]:
                item["player"] = cid_to_player.get(ev["actor_id"]) or cid_to_player.get(ev["recipient_id"])

    rarity_rank = {"illustrious": 0, "famed": 1, "masterwork": 2, "common": 3}
    found.sort(
        key=lambda x: (
            0 if x["session_events"] else 1,
            rarity_rank.get(x["rarity"], 4),
            -x["quality"],
            x["name"],
        )
    )
    return found[:25]


def _scan_player_legends(curr_save: CK3Save, player_cids: Set[int], cid_to_player: Dict[int, str]) -> List[Dict[str, Any]]:
    """Extract Legends currently owned by active players."""
    s, e = curr_save._get_top_section("legends")
    if s == -1:
        return []
    chunk = curr_save._gs[s:e]
    matches = list(re.finditer(rb"\n\t\t(\d+)=\{\r?\n", chunk))
    re_owner = re.compile(rb"\t\t\towner=(\d+)")
    re_name = re.compile(rb'\t\t\tname="([^"]+)"')
    re_type = re.compile(rb"\t\t\ttype=([^\s]+)")
    re_qual = re.compile(rb"\t\t\tquality=([^\s]+)")
    out: List[Dict[str, Any]] = []
    for i, m in enumerate(matches):
        bstart = m.end()
        bend = matches[i + 1].start() if i + 1 < len(matches) else len(chunk)
        blk = chunk[bstart:bend]
        mo = re_owner.search(blk)
        if not mo:
            continue
        owner = int(mo.group(1))
        if owner not in player_cids:
            continue
        mn = re_name.search(blk)
        mt = re_type.search(blk)
        mq = re_qual.search(blk)
        out.append(
            {
                "legend_id": int(m.group(1)),
                "name": clean_ck3_markup(mn.group(1).decode("utf-8", errors="replace")) if mn else f"Legend #{m.group(1)}",
                "type": mt.group(1).decode("utf-8", errors="replace") if mt else "",
                "quality": mq.group(1).decode("utf-8", errors="replace") if mq else "",
                "owner_id": owner,
                "owner_name": curr_save.resolve_char_name(owner, with_house=True),
                "player": cid_to_player.get(owner),
            }
        )
    return out


def _scan_top_ai_threats(curr_save: CK3Save, active_player_cids: Set[int], top_n: int = 5) -> List[Dict[str, Any]]:
    """Find the top-N largest independent non-player realms by county count (Fallen Empire / Marauder watch)."""
    realm_counts: Dict[int, int] = defaultdict(int)
    for tr in curr_save.titles.values():
        if not tr.key.startswith("c_") or tr.holder is None:
            continue
        top = tr.holder
        seen = {top}
        while top in curr_save.char_liege and curr_save.char_liege[top] not in seen:
            top = curr_save.char_liege[top]
            seen.add(top)
        realm_counts[top] += 1

    ranked = [
        (cid, cnt)
        for cid, cnt in realm_counts.items()
        if cid not in active_player_cids and cnt >= 10
    ]
    ranked.sort(key=lambda x: -x[1])
    top_pairs = ranked[:top_n]
    curr_save.fetch_characters([cid for cid, _ in top_pairs])

    out: List[Dict[str, Any]] = []
    for cid, cnt in top_pairs:
        ch = curr_save.characters.get(cid)
        pt_id = curr_save.get_primary_title_id(cid)
        out.append(
            {
                "character_id": cid,
                "ruler_name": curr_save.resolve_char_name(cid, with_house=True, with_nickname=True),
                "realm": curr_save.resolve_title_name(pt_id),
                "tier": curr_save.titles[pt_id].tier if pt_id in curr_save.titles else "?",
                "counties": cnt,
                "military_strength": ch.strength if ch else 0,
                "gold": round(ch.gold, 1) if ch else 0.0,
                "government": ch.government if ch else "",
                "government_uk": GOVERNMENT_LABELS_UK.get(ch.government, humanize_key(ch.government)) if ch else "—",
            }
        )
    return out


def extract_vault_candidates(
    curr_save: CK3Save,
    prev_save: Optional[CK3Save] = None,
    players_diff: Optional[List[Dict[str, Any]]] = None,
    single_players: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """Extract Stellaris Memory Vault candidates from a CK3 save (or prev -> curr session diff)."""
    current_player_cids: Set[int] = set()
    session_player_cids: Set[int] = set()
    cid_to_player: Dict[int, str] = {}

    if players_diff is not None:
        curr_by_name = {pc.player_name: pc for pc in curr_save.played_characters}
        for pd in players_diff:
            pname = pd["player_name"]
            c = pd["current"]
            cid = c.get("character_id")
            if cid is not None:
                current_player_cids.add(cid)
                session_player_cids.add(cid)
                cid_to_player[cid] = pname
            pc = curr_by_name.get(pname)
            if pc:
                for leg in pc.legacy:
                    session_player_cids.add(leg.character_id)
                    cid_to_player.setdefault(leg.character_id, pname)
    elif single_players is not None:
        for c in single_players:
            cid = c.get("character_id")
            if cid is not None:
                current_player_cids.add(cid)
                session_player_cids.add(cid)
                cid_to_player[cid] = c["player_name"]

    # 1. Artifacts
    prev_date = prev_save.date if prev_save is not None else None
    artifacts = _scan_player_artifacts(curr_save, session_player_cids, cid_to_player, prev_date=prev_date)

    # 2. Special Buildings (new in diff mode; player-held in single mode)
    curr_sb = _scan_special_buildings(curr_save)
    prev_sb = _scan_special_buildings(prev_save) if prev_save is not None else {}
    special_buildings: List[Dict[str, Any]] = []
    for pid, btype in curr_sb.items():
        if prev_save is not None and prev_sb.get(pid) == btype:
            continue
        top_cid, pname_loc, holder_cid = _resolve_province_owner(curr_save, pid)
        owner_player = cid_to_player.get(top_cid) or cid_to_player.get(holder_cid)
        if prev_save is None and not owner_player:
            continue
        if top_cid is not None:
            curr_save.fetch_characters([top_cid])
        special_buildings.append(
            {
                "province_id": pid,
                "location": pname_loc,
                "building_type": btype,
                "building_label": curr_save.loc.get(f"building_{btype}") or curr_save.loc.get(btype) or humanize_key(btype),
                "player": owner_player,
                "realm": curr_save.resolve_title_name(curr_save.get_primary_title_id(top_cid)) if top_cid else "—",
                "new_in_session": prev_save is not None,
            }
        )
    special_buildings.sort(key=lambda x: (0 if x["player"] else 1, x["location"]))

    # 3. Bloodline health & crossovers
    bloodlines = _scan_bloodlines(curr_save)

    # 4. Notable nicknames & bizarre deaths
    nicknames: List[Dict[str, Any]] = []
    bizarre_deaths: List[Dict[str, Any]] = []
    curr_save.fetch_characters(session_player_cids)
    for cid in sorted(current_player_cids):
        ch = curr_save.characters.get(cid)
        if not ch:
            continue
        nick = curr_save.loc.resolve_nickname(ch.nickname_text, ch.nickname_key)
        if nick:
            nicknames.append(
                {
                    "player": cid_to_player.get(cid),
                    "character_id": cid,
                    "ruler_name": curr_save.resolve_char_name(cid, with_house=True, with_nickname=True),
                    "nickname": nick,
                }
            )
    for cid in sorted(session_player_cids):
        ch = curr_save.characters.get(cid)
        if not ch or ch.alive:
            continue
        if prev_date is not None and not (prev_date < ch.death_date <= curr_save.date):
            continue
        if ch.death_reason not in NATURAL_DEATH_REASONS:
            bizarre_deaths.append(
                {
                    "player": cid_to_player.get(cid),
                    "character_id": cid,
                    "ruler_name": curr_save.resolve_char_name(cid, with_house=True),
                    "date": format_date(ch.death_date),
                    "death_reason": ch.death_reason,
                    "death_reason_uk": DEATH_REASON_LABELS_UK.get(
                        ch.death_reason, humanize_key(ch.death_reason, ("death_",))
                    ),
                }
            )

    # 5. Player Legends
    legends = _scan_player_legends(curr_save, session_player_cids, cid_to_player)

    # 6. Top AI Threats (Fallen Empire / Marauder watch)
    top_ai_threats = _scan_top_ai_threats(curr_save, current_player_cids, top_n=5)

    return {
        "artifacts": artifacts,
        "special_buildings": special_buildings[:20],
        "bloodlines": bloodlines,
        "nicknames": nicknames,
        "bizarre_deaths": bizarre_deaths,
        "legends": legends,
        "top_ai_threats": top_ai_threats,
    }


def render_vault_candidates_markdown(vc: Dict[str, Any]) -> str:
    """Render Stellaris Memory Vault candidates as a compact Markdown section."""
    lines: List[str] = ["## 🌌 Кандидати до Stellaris Memory Vault", ""]

    # Artifacts
    arts = vc.get("artifacts") or []
    lines.append("### 🏺 Артефакти гравців (Famed / Illustrious або вкрадені/захоплені)")
    if arts:
        for a in arts[:12]:
            ev_str = ""
            if a.get("session_events"):
                ev_bits = [f"{e['date']} `{e['type']}`" for e in a["session_events"][:2]]
                ev_str = f" — *події сесії: {', '.join(ev_bits)}*"
            p_tag = f" [`{a['player']}`]" if a.get("player") else ""
            lines.append(
                f"- **{a['name']}** (`{a['rarity']}`, q={a['quality']}){p_tag} — власник: {a['owner_name']}{ev_str}"
            )
    else:
        lines.append("- *(Визначних артефактів гравців не знайдено)*")
    lines.append("")

    # Special buildings
    sbs = vc.get("special_buildings") or []
    if sbs:
        lines.append("### 🏛️ Особливі споруди / Святині")
        for sb in sbs[:10]:
            p_tag = f" [`{sb['player']}`]" if sb.get("player") else ""
            lines.append(f"- **{sb['building_label']}** (`{sb['building_type']}`) у {sb['location']} ({sb['realm']}){p_tag}")
        lines.append("")

    # Nicknames & bizarre deaths
    nicks = vc.get("nicknames") or []
    bdeaths = vc.get("bizarre_deaths") or []
    if nicks or bdeaths:
        lines.append("### 🎭 Прізвиська та нетипові смерті")
        for n in nicks:
            lines.append(f"- 👑 `{n['player']}`: **{n['ruler_name']}**")
        for bd in bdeaths:
            lines.append(f"- 💀 `{bd['date']}` `{bd['player']}`: **{bd['ruler_name']}** — {bd['death_reason_uk']} (`{bd['death_reason']}`)")
        lines.append("")

    # Legends
    legs = vc.get("legends") or []
    if legs:
        lines.append("### 📜 Активні Легенди гравців")
        for lg in legs:
            lines.append(f"- **{lg['name']}** (`{lg['quality']}` {lg['type']}) — {lg['owner_name']} [`{lg['player']}`]")
        lines.append("")

    # Bloodlines
    bl = vc.get("bloodlines") or {}
    bl_counts = bl.get("counts") or {}
    if bl_counts:
        lines.append("### 🩸 Стан родоводів (`blood_of_*`)")
        summary_bits = [f"`{k.replace('blood_of_', '')}`: {v}" for k, v in bl_counts.items()]
        lines.append("- Носії: " + " • ".join(summary_bits))
        for alert in bl.get("extinction_alerts") or []:
            lines.append(f"- ⚠️ **Загроза зникнення:** `{alert['trait']}` — лише **{alert['living_carriers']}** живих!")
        for cx in bl.get("crossovers") or []:
            t_str = f" ({cx['title']})" if cx.get("title") else ""
            lines.append(f"- 🧬 **Кросовер родоводів:** {cx['name']}{t_str} — {', '.join(cx['bloodlines'])}")
        lines.append("")

    # Top AI Threats
    ai = vc.get("top_ai_threats") or []
    if ai:
        lines.append("### 🐉 Топ AI-гіганти (кандидати у Fallen Empires / Marauders)")
        for t in ai:
            lines.append(
                f"- **{t['realm']}** ({t['counties']} гр., ~{t['military_strength']} військ, {t['gold']:.0f} з., {t['government_uk']}) — {t['ruler_name']}"
            )
        lines.append("")

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# CLI Entry Point
# ---------------------------------------------------------------------------


def main(argv: Optional[List[str]] = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(
        description="CK3 Multiplayer Save Parser & Session-Diff CLI Tool (Python 3 stdlib only)."
    )
    parser.add_argument(
        "saves",
        nargs="+",
        help="One `.ck3` save path for single-save inspection, or two paths (`<prev.ck3> <curr.ck3>`) for a session diff.",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=Path(__file__).resolve().parent / "output",
        help="Directory to write JSON and Markdown outputs (default: src/ck3-parser/output).",
    )
    parser.add_argument(
        "--loc-dir",
        type=Path,
        action="append",
        default=[],
        help="Optional extra CK3 localization directory (mod localization is auto-discovered relative to the save).",
    )
    parser.add_argument(
        "--include-inactive",
        action="store_true",
        help="Include players who were inactive/dropped before the session.",
    )
    parser.add_argument(
        "--include-medium-memories",
        action="store_true",
        help="Also include medium-signal memories (marriages, firstborn, rivalries, allied wars) in the timeline.",
    )
    parser.add_argument(
        "--vault-candidates",
        action="store_true",
        help="Extract Stellaris Memory Vault candidates (artifacts, special buildings, bloodlines, nicknames/deaths, top AI threats).",
    )
    args = parser.parse_args(argv)

    if len(args.saves) not in (1, 2):
        parser.error("Provide either 1 save file (inspect) or 2 save files (prev curr diff).")

    save_paths = [Path(s) for s in args.saves]
    for sp in save_paths:
        if not sp.is_file():
            print(f"Error: Save file not found: {sp}", file=sys.stderr)
            return 1

    t_total = time.perf_counter()
    loc = discover_loc_dirs(save_paths, args.loc_dir)
    args.out_dir.mkdir(parents=True, exist_ok=True)

    if len(save_paths) == 1:
        sv = CK3Save(save_paths[0], loc)
        payload, md = build_single_save_report(sv, include_inactive=args.include_inactive)
        vault_md = ""
        if args.vault_candidates:
            vc = extract_vault_candidates(sv, single_players=payload["players"])
            payload["vault_candidates"] = vc
            vault_md = render_vault_candidates_markdown(vc)
            md = md.rstrip() + "\n\n" + vault_md
        sv.release_raw()
        json_path = args.out_dir / "save_summary.json"
        md_path = args.out_dir / "save_report.md"
        json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        md_path.write_text(md, encoding="utf-8")
        if args.vault_candidates:
            vc_path = args.out_dir / "vault_candidates.md"
            vc_path.write_text(vault_md, encoding="utf-8")
            print(f"Wrote: {vc_path}")
        print(f"Parsed {save_paths[0].name} (date {format_date(sv.date)}) in {sv.parse_time_s:.2f}s")
        print(f"Localization entries loaded: {len(loc.entries)}")
        print(f"Wrote: {json_path}")
        print(f"Wrote: {md_path}")
    else:
        prev_sv = CK3Save(save_paths[0], loc)
        curr_sv = CK3Save(save_paths[1], loc)
        diff = compute_session_diff(
            prev_sv,
            curr_sv,
            include_inactive=args.include_inactive,
            include_medium_memories=args.include_medium_memories,
        )
        vault_md = ""
        if args.vault_candidates:
            vc = extract_vault_candidates(curr_sv, prev_save=prev_sv, players_diff=diff["players"])
            diff["vault_candidates"] = vc
            vault_md = render_vault_candidates_markdown(vc)
        prev_sv.release_raw()
        curr_sv.release_raw()
        md = render_diff_markdown(diff)
        if vault_md:
            md = md.rstrip() + "\n\n" + vault_md
        json_path = args.out_dir / "session_diff.json"
        md_path = args.out_dir / "session_report.md"
        json_path.write_text(json.dumps(diff, ensure_ascii=False, indent=2), encoding="utf-8")
        md_path.write_text(md, encoding="utf-8")
        if args.vault_candidates:
            vc_path = args.out_dir / "vault_candidates.md"
            vc_path.write_text(vault_md, encoding="utf-8")
            print(f"Wrote: {vc_path}")
        elapsed = time.perf_counter() - t_total
        print(
            f"Diffed {save_paths[0].name} ({diff['meta']['prev_date']}) -> "
            f"{save_paths[1].name} ({diff['meta']['curr_date']}) in {elapsed:.2f}s "
            f"(prev {prev_sv.parse_time_s:.2f}s, curr {curr_sv.parse_time_s:.2f}s)"
        )
        print(f"Localization entries loaded: {len(loc.entries)} | Active players: {len(diff['players'])} | Events: {len(diff['events'])}")
        print(f"Wrote: {json_path}")
        print(f"Wrote: {md_path}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
