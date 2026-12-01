"""Canonical cross-reference between the 9 overlapping Malian Sebeni groups and YazoPi/bible-pairs configs.

Strictly excludes non-Sebeni / out-of-scope codes (`bbo`, `box`, `mos`).
"""

from __future__ import annotations

import json
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, FrozenSet, Iterable, List, Optional, Tuple

DEFAULT_SEBENI_ROOT = Path("/home/seb/sebenx/sebeni")

# Ordered 9 canonical overlapping languages for Vol. I · Edition No. 6
ED6_LANGS: Tuple[str, ...] = (
    "bam",
    "bmq",
    "dts",
    "ffm",
    "kao",
    "mwk",
    "myk",
    "spp",
    "taq",
)

# Non-Sebeni / non-MALI13 codes that MUST be strictly rejected
EXCLUDED_NON_SEBENI: FrozenSet[str] = frozenset({"bbo", "box", "mos"})

EXCLUDED_NOTES: Dict[str, str] = {
    "bbo": "Northern Bobo Madaré (SebeniProofs OOD outlier; excluded from MALI13 / Ed. 6 overlap)",
    "box": "Buamu (Burkina Faso / non-MALI13 Bwamu variety; excluded from Ed. 6 overlap)",
    "mos": "Moore / Mossi (Burkina Faso Gur language outside Sebeni MALI13; excluded from Ed. 6 overlap)",
}

_NON_ASCII_WORD_CHAR_RE = re.compile(r"[^\x00-\x7f]")
_DIACRITIC_SEED_CHARS = frozenset("ɛɔɲŋɓɗƴăəɣḍḥṭẓṣʼƐƆƝŊƁƊƳĂƏƔḌḤṬẒṢⁿꜜàáâèéêìíîòóôùúû")


@dataclass(frozen=True)
class CrossrefEntry:
    """Immutable mapping entry between a YazoPi/bible-pairs config and a Sebeni MALI13 group."""

    bible_pairs_config: str
    sebeni_group: str
    name: str
    sebeni_name: str
    family: str
    writing_systems: Tuple[str, ...]
    sebeni_aliases: Tuple[str, ...]
    notes: str

    @property
    def lang(self) -> str:
        """Canonical Edition 6 language key (matches YazoPi/bible-pairs config)."""
        return self.bible_pairs_config

    @property
    def sebeni_code(self) -> str:
        """Alias for `sebeni_group` matching shared API contracts."""
        return self.sebeni_group

    def to_dict(self) -> Dict[str, Any]:
        """Serialize entry into JSON-friendly metadata."""
        return {
            "lang": self.bible_pairs_config,
            "bible_pairs_config": self.bible_pairs_config,
            "sebeni_code": self.sebeni_group,
            "sebeni_group": self.sebeni_group,
            "name": self.name,
            "sebeni_name": self.sebeni_name,
            "family": self.family,
            "writing_systems": list(self.writing_systems),
            "sebeni_aliases": list(self.sebeni_aliases),
            "notes": self.notes,
        }


CANONICAL_CROSSREF: Dict[str, CrossrefEntry] = {
    "bam": CrossrefEntry(
        bible_pairs_config="bam",
        sebeni_group="bam",
        name="Bambara",
        sebeni_name="Bambara (Bamanankan)",
        family="Niger-Congo · Mande",
        writing_systems=("Latin", "N'Ko"),
        sebeni_aliases=("bam", "bm"),
        notes="Direct 1:1 overlap between YazoPi/bible-pairs `bam` and Sebeni MALI13 `bam`.",
    ),
    "bmq": CrossrefEntry(
        bible_pairs_config="bmq",
        sebeni_group="bmq",
        name="Bomu",
        sebeni_name="Bomu (Bwamu)",
        family="Niger-Congo · Gur",
        writing_systems=("Latin",),
        sebeni_aliases=("bmq",),
        notes="Direct 1:1 overlap between YazoPi/bible-pairs `bmq` and Sebeni MALI13 `bmq` (excludes `bbo`, `box`).",
    ),
    "dts": CrossrefEntry(
        bible_pairs_config="dts",
        sebeni_group="dtm",
        name="Toro So Dogon",
        sebeni_name="Dogon (Tomo Kan group `dtm`)",
        family="Niger-Congo · Dogon",
        writing_systems=("Latin",),
        sebeni_aliases=("dtm", "dts"),
        notes="YazoPi/bible-pairs Toro So Dogon (`dts`) maps onto Sebeni Dogon group `dtm`.",
    ),
    "ffm": CrossrefEntry(
        bible_pairs_config="ffm",
        sebeni_group="ful",
        name="Maasina Fulfulde",
        sebeni_name="Fula / Maasina Fulfulde (`ful`)",
        family="Niger-Congo · Atlantic",
        writing_systems=("Latin", "Ajami", "Adlam"),
        sebeni_aliases=("ful", "ffm", "ff"),
        notes="YazoPi/bible-pairs Maasina Fulfulde (`ffm`) maps onto Sebeni Fula group `ful`.",
    ),
    "kao": CrossrefEntry(
        bible_pairs_config="kao",
        sebeni_group="kao",
        name="Khassonke",
        sebeni_name="Khassonke (Xaasongaxango)",
        family="Niger-Congo · Mande",
        writing_systems=("Latin",),
        sebeni_aliases=("kao",),
        notes="Direct 1:1 overlap between YazoPi/bible-pairs `kao` and Sebeni MALI13 `kao`.",
    ),
    "mwk": CrossrefEntry(
        bible_pairs_config="mwk",
        sebeni_group="mku",
        name="Kita Maninkakan",
        sebeni_name="Maninka (`mku` group)",
        family="Niger-Congo · Mande",
        writing_systems=("Latin", "N'Ko", "Ajami"),
        sebeni_aliases=("mku", "mwk"),
        notes="YazoPi/bible-pairs Kita Maninkakan (`mwk`) maps onto Sebeni Maninka group `mku`.",
    ),
    "myk": CrossrefEntry(
        bible_pairs_config="myk",
        sebeni_group="myk",
        name="Mamara Senufo",
        sebeni_name="Mamara Senufo",
        family="Niger-Congo · Senufo",
        writing_systems=("Latin",),
        sebeni_aliases=("myk",),
        notes="Direct 1:1 overlap between YazoPi/bible-pairs `myk` and Sebeni MALI13 `myk`.",
    ),
    "spp": CrossrefEntry(
        bible_pairs_config="spp",
        sebeni_group="spp",
        name="Supyire Senufo",
        sebeni_name="Supyire Senufo (`spp` / `seq`)",
        family="Niger-Congo · Senufo",
        writing_systems=("Latin",),
        sebeni_aliases=("spp", "seq"),
        notes="YazoPi/bible-pairs Supyire (`spp`) maps onto Sebeni `spp` (experiment alias `seq`).",
    ),
    "taq": CrossrefEntry(
        bible_pairs_config="taq",
        sebeni_group="taq",
        name="Tamasheq",
        sebeni_name="Tamasheq (Tuareg)",
        family="Afro-Asiatic · Berber",
        writing_systems=("Latin", "Tifinagh", "Arabe"),
        sebeni_aliases=("taq", "tmh"),
        notes="Direct 1:1 overlap between YazoPi/bible-pairs `taq` and Sebeni MALI13 `taq`.",
    ),
}

BIBLE_PAIRS_TO_SEBENI: Dict[str, str] = {
    code: entry.sebeni_group for code, entry in CANONICAL_CROSSREF.items()
}

SEBENI_TO_BIBLE_PAIRS: Dict[str, str] = {
    "bam": "bam",
    "bmq": "bmq",
    "dtm": "dts",
    "ful": "ffm",
    "kao": "kao",
    "mku": "mwk",
    "myk": "myk",
    "spp": "spp",
    "seq": "spp",
    "taq": "taq",
}


def _norm_code(code: str) -> str:
    return str(code or "").strip().lower()


def is_excluded_non_sebeni(code: str) -> bool:
    """Return True iff `code` is explicitly excluded as non-Sebeni (`bbo`, `box`, `mos`)."""
    return _norm_code(code) in EXCLUDED_NON_SEBENI


def is_supported_ed6_lang(code: str) -> bool:
    """Return True if `code` resolves to one of the 9 overlapping Ed. 6 languages."""
    norm = _norm_code(code)
    if not norm or norm in EXCLUDED_NON_SEBENI:
        return False
    return norm in CANONICAL_CROSSREF or norm in SEBENI_TO_BIBLE_PAIRS


def assert_allowed_lang(code: str) -> str:
    """Validate and return the canonical `YazoPi/bible-pairs` config code; reject `bbo`, `box`, `mos`, or unknown."""
    norm = _norm_code(code)
    if norm in EXCLUDED_NON_SEBENI:
        reason = EXCLUDED_NOTES.get(norm, "non-Sebeni code")
        raise ValueError(f"Language code '{norm}' is strictly excluded from Ed. 6 overlap: {reason}")
    if norm in CANONICAL_CROSSREF:
        return norm
    if norm in SEBENI_TO_BIBLE_PAIRS:
        return SEBENI_TO_BIBLE_PAIRS[norm]
    raise ValueError(
        f"Unsupported language code '{code}'. Expected one of {ED6_LANGS} (or Sebeni groups {sorted(SEBENI_TO_BIBLE_PAIRS)})."
    )


def resolve_crossref(code: str) -> CrossrefEntry:
    """Resolve either a `bible-pairs` config or Sebeni group code to its `CrossrefEntry`."""
    canonical = assert_allowed_lang(code)
    return CANONICAL_CROSSREF[canonical]


def get_crossref_entry(code: str) -> CrossrefEntry:
    """Alias for `resolve_crossref`."""
    return resolve_crossref(code)


def list_crossref_entries(langs: Optional[Iterable[str]] = None) -> List[CrossrefEntry]:
    """Return `CrossrefEntry` objects in canonical order (or filtered to validated `langs`)."""
    if langs is None:
        return [CANONICAL_CROSSREF[code] for code in ED6_LANGS]
    out: List[CrossrefEntry] = []
    seen = set()
    for code in langs:
        entry = resolve_crossref(code)
        if entry.bible_pairs_config not in seen:
            seen.add(entry.bible_pairs_config)
            out.append(entry)
    return out


def _accumulate_orthography_line(
    text: str,
    special_counts: Counter[str],
    mark_counts: Counter[str],
) -> int:
    """Update special-character and combining-mark counters for one line; return NFC length."""
    nfc = unicodedata.normalize("NFC", text)
    nfd = unicodedata.normalize("NFD", text)
    for ch in nfc:
        if (_NON_ASCII_WORD_CHAR_RE.match(ch) or ch in _DIACRITIC_SEED_CHARS) and not ch.isspace():
            special_counts[ch] += 1
    for ch in nfd:
        if unicodedata.category(ch).startswith("M"):
            mark_counts[ch] += 1
    return len(nfc)


def collect_sebeni_orthography_stats(
    code: str,
    *,
    sebeni_root: Optional[Path] = None,
    max_lines: int = 5000,
) -> Dict[str, Any]:
    """Read-only inspection of Sebeni orthography and special-character stats for a mapped language.

    Never writes to `sebeni_root` and gracefully returns `available=False` if `sebeni_root` is absent.
    """
    entry = resolve_crossref(code)
    root = Path(sebeni_root) if sebeni_root is not None else DEFAULT_SEBENI_ROOT
    beni_dir = root / "beni"
    raw_dir = beni_dir / "data" / "raw"

    stats: Dict[str, Any] = {
        "lang": entry.bible_pairs_config,
        "sebeni_code": entry.sebeni_group,
        "writing_systems": list(entry.writing_systems),
        "available": False,
        "source_files": [],
        "lines_scanned": 0,
        "non_ascii_chars": [],
        "combining_marks": [],
        "top_special_chars": [],
        "diacritic_char_ratio": 0.0,
    }

    if not beni_dir.is_dir():
        return stats

    meta_path = beni_dir / "utils" / "res" / "language_metadata.json"
    if meta_path.is_file():
        try:
            meta_json = json.loads(meta_path.read_text(encoding="utf-8"))
            for item in meta_json.get("languages", []):
                if str(item.get("group_code") or "").lower() == entry.sebeni_group:
                    ws = item.get("writing systems")
                    if isinstance(ws, list) and ws:
                        stats["writing_systems"] = [str(x) for x in ws]
                    break
        except Exception:
            pass

    candidate_files: List[Path] = []
    for candidate_code in (entry.sebeni_group, *entry.sebeni_aliases):
        p = raw_dir / f"{candidate_code}.txt"
        if p.is_file() and p not in candidate_files:
            candidate_files.append(p)

    special_counts: Counter[str] = Counter()
    mark_counts: Counter[str] = Counter()
    total_chars = 0
    lines_scanned = 0

    for fpath in candidate_files:
        stats["source_files"].append(fpath.name)
        try:
            with fpath.open("r", encoding="utf-8", errors="replace") as fh:
                for raw_line in fh:
                    if lines_scanned >= max_lines:
                        break
                    line = raw_line.strip()
                    if not line:
                        continue
                    lines_scanned += 1
                    total_chars += _accumulate_orthography_line(line, special_counts, mark_counts)
        except OSError:
            continue
        if lines_scanned >= max_lines:
            break

    # Also read dataset_300_samples.jsonl if present
    ds300 = raw_dir / "dataset_300_samples.jsonl"
    if ds300.is_file():
        target_codes = {entry.sebeni_group, *entry.sebeni_aliases}
        ds_hits = 0
        try:
            with ds300.open("r", encoding="utf-8", errors="replace") as fh:
                for raw_line in fh:
                    s = raw_line.strip()
                    if not s:
                        continue
                    try:
                        obj = json.loads(s)
                    except json.JSONDecodeError:
                        continue
                    lc = str(obj.get("lang") or obj.get("language") or "").strip().lower()
                    if lc not in target_codes:
                        continue
                    txt = str(obj.get("text") or obj.get("sentence") or "").strip()
                    if not txt:
                        continue
                    ds_hits += 1
                    total_chars += _accumulate_orthography_line(txt, special_counts, mark_counts)
            if ds_hits:
                stats["source_files"].append("dataset_300_samples.jsonl")
                lines_scanned += ds_hits
        except OSError:
            pass

    stats["available"] = lines_scanned > 0
    stats["lines_scanned"] = lines_scanned
    stats["non_ascii_chars"] = sorted(special_counts.keys())
    stats["combining_marks"] = [
        {"char": ch, "codepoint": f"U+{ord(ch):04X}", "count": cnt}
        for ch, cnt in mark_counts.most_common(12)
    ]
    stats["top_special_chars"] = [
        {"char": ch, "codepoint": f"U+{ord(ch):04X}", "count": cnt}
        for ch, cnt in special_counts.most_common(20)
    ]
    if total_chars > 0:
        stats["diacritic_char_ratio"] = round(sum(special_counts.values()) / total_chars, 6)
    return stats
