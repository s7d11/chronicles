"""Configuration, MALI13 metadata, 20-page book blueprint, and canon for Edition No. 10.

Vol. I · Edition No. 10 (Closing Finale): The Great Bùlon Scriptorium.
Defines:
  - All 13 MALI13 languages with DNAFLA character inventories and immutable `sebeni` baselines.
  - The 20-page / 20-chapter 5-domain book blueprint per language (260 total pages; 1 page/chapter).
  - The versioned, SHA-256 hashed Story-Bible `[PROPER]` proper-noun whitelist.
  - Optional Edition No. 6 Forward Linguistic Grounding rulebook loader.
"""

from __future__ import annotations

import hashlib
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, FrozenSet, Optional, Sequence, Tuple

from beni.utils import config as _beni_cfg
from beni.utils.normalize import normalize_homoglyphs

# ---------------------------------------------------------------------------
# Repository & Campaign Constants
# ---------------------------------------------------------------------------

REPO_ROOT: Path = Path(__file__).resolve().parent.parent
SEBENI_ROOT_DEFAULT: Path = Path("/home/seb/sebenx/sebeni")
SITE_DATA_DIR: Path = REPO_ROOT / "site" / "data"

ED10_HF_REPO: str = "s7d11/chronicles-edition10-library"
ED6_HF_REPO: str = "s7d11/chronicles-vol1-ed6-rules"

PAGES_PER_BOOK: int = 20
CHAPTERS_PER_BOOK: int = 20
PAGES_PER_CHAPTER: int = 1
TOTAL_TARGET_PAGES: int = 260  # 13 languages * 20 pages (1 full page per chapter)
TARGET_WORDS_PER_PAGE: int = 180
TARGET_SENTENCES_PER_PAGE: int = 12
MIN_SENTENCES_PER_PAGE: int = 8

MAX_DEDUCED_RATIO: float = 0.10   # Strictly < 10% pattern-deduced coinage
MIN_ATTESTED_RATIO: float = 0.90  # >= 90% strictly attested DabaX lexicon
MAX_REPETITION_SIMILARITY: float = 0.55
CONTINUITY_WINDOW_K: int = 3

MALI13_LANGS: Tuple[str, ...] = (
    "bam",
    "bmq",
    "boz",
    "dtm",
    "ful",
    "kao",
    "mey",
    "mku",
    "myk",
    "ses",
    "snk",
    "spp",
    "taq",
)

# ---------------------------------------------------------------------------
# DNAFLA Orthography Character Inventories
# ---------------------------------------------------------------------------

_ASCII_LETTERS = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
_TONAL_LATIN = (
    "àáâãäèéêëìíîïòóôõöùúûüñç"
    "ÀÁÂÃÄÈÉÊËÌÍÎÏÒÓÔÕÖÙÚÛÜÑÇ"
    "āēīōūĀĒĪŌŪ"
)
# Combining diacritics that remain decomposed in NFC on extended Latin vowels (e.g. ɛ́, ɔ̀)
_COMBINING_TONE_MARKS = "\u0300\u0301\u0302\u0303\u0304\u0306\u030c\u0323"
_BASE_DNAFLA = _ASCII_LETTERS + _TONAL_LATIN + _COMBINING_TONE_MARKS + "'-ʼ"


def _dnafla_set(extra: str) -> FrozenSet[str]:
    return frozenset(_BASE_DNAFLA + extra)


_DNAFLA_MANDE = _dnafla_set("ɛɔɲŋƐƆƝŊ")
_DNAFLA_GUR_SENUFO = _dnafla_set("ɛɔɲŋɓɗƐƆƝŊƁƊ")
_DNAFLA_DOGON = _dnafla_set("ɛɔɲŋƐƆƝŊ")
_DNAFLA_FULFULDE = _dnafla_set("ɓɗƴŋɲɛɔƁƊƳŊƝƐƆ")
_DNAFLA_SONGHAY = _dnafla_set("ɛɔɲŋƐƆƝŊ")
_DNAFLA_HASSANIYA = _dnafla_set("ḥḍṭẓṣšžǧḏṯḫɣɤˁʕʔɛɔḤḌṬẒṢŠŽǦḎṮḪƔ")
_DNAFLA_TAMASHEQ = _dnafla_set("ăəɣḍḥṭẓṣšŋɲɛɔẹọĂƏƔḌḤṬẒṢŠŊƝƐƆẸỌ")


@dataclass(frozen=True)
class LanguageSpec:
    """Immutable metadata and baseline paths for one MALI13 language."""

    code: str
    name: str
    native_name: str
    family: str
    subfamily: str
    typology: str
    dnafla_chars: FrozenSet[str]
    ed6_code: Optional[str]
    baseline_dir: Path
    gram_path: Path
    dict_path: Path


def _resolve_sebeni_baseline_dir(code: str) -> Path:
    """Resolve immutable packaged baseline directory from mlsftwrs/sebeni."""
    packaged = _beni_cfg.resolve_packaged_baseline_dir(code)
    if packaged is not None and Path(packaged).is_dir():
        return Path(packaged)
    fallback = SEBENI_ROOT_DEFAULT / "beni" / "data" / "baselines" / code
    return fallback


def _build_language_specs() -> Dict[str, LanguageSpec]:
    raw_specs = (
        ("bam", "Bambara", "Bamanankan", "Niger-Congo", "Mande",
         "Isolating / analytic TAM particles; Manding anchor", _DNAFLA_MANDE, "bam"),
        ("bmq", "Bomu", "Bwamu", "Niger-Congo", "Gur",
         "Gur noun-class suffixing and tonal agreement", _DNAFLA_GUR_SENUFO, "bmq"),
        ("boz", "Bozo", "Tiéyaxo Bozo", "Niger-Congo", "Mande",
         "Western Mande riverine lexicon & aspectual particles", _DNAFLA_MANDE, None),
        ("dtm", "Dogon", "Tomo Kan / Toro So", "Niger-Congo", "Dogon",
         "SOV clause chaining and honorific plural marking", _DNAFLA_DOGON, "dts"),
        ("ful", "Fulfulde", "Maasina Fulfulde", "Niger-Congo", "Atlantic",
         "Rich suffixal noun-class agreement (~20+ classes) & consonant mutation", _DNAFLA_FULFULDE, "ffm"),
        ("kao", "Khassonke", "Xaasongaxango", "Niger-Congo", "Mande",
         "West Mande aspectual particles and velar fricative phonology", _DNAFLA_MANDE, "kao"),
        ("mey", "Hassaniya Arabic", "Ḥassāniyya", "Afroasiatic", "Semitic",
         "Non-concatenative root-and-pattern templates & al- assimilation", _DNAFLA_HASSANIYA, None),
        ("mku", "Maninka", "Konyanka / Kita Maninkakan", "Niger-Congo", "Mande",
         "Manding lexical & possessive constructions with tonal harmony", _DNAFLA_MANDE, "mwk"),
        ("myk", "Mamara Senufo", "Minyanka", "Niger-Congo", "Senufo",
         "Senufo noun-class pronouns and serial verb constructions", _DNAFLA_GUR_SENUFO, "myk"),
        ("ses", "Koyraboro Senni", "Koyraboro Senni", "Songhay", "Eastern Songhay",
         "Agglutinative postpositional/suffixal; independent macro-phylum", _DNAFLA_SONGHAY, None),
        ("snk", "Soninke", "Sooninkanxanne", "Niger-Congo", "Mande",
         "Northwestern Mande gemination and nasal-assimilated compounding", _DNAFLA_MANDE, None),
        ("spp", "Supyire Senufo", "Supyire", "Niger-Congo", "Senufo",
         "Clause-final TAM and five-gender concord system", _DNAFLA_GUR_SENUFO, "spp"),
        ("taq", "Tamasheq", "Tămašăɣt", "Afroasiatic", "Berber",
         "Prefix-suffix verb templates and emphatic consonantal roots", _DNAFLA_TAMASHEQ, "taq"),
    )
    specs: Dict[str, LanguageSpec] = {}
    for code, name, native, fam, subfam, typo, chars, ed6 in raw_specs:
        bdir = _resolve_sebeni_baseline_dir(code)
        specs[code] = LanguageSpec(
            code=code,
            name=name,
            native_name=native,
            family=fam,
            subfamily=subfam,
            typology=typo,
            dnafla_chars=chars,
            ed6_code=ed6,
            baseline_dir=bdir,
            gram_path=bdir / "baseline.gram",
            dict_path=bdir / "baseline.dict",
        )
    return specs


LANGUAGE_SPECS: Dict[str, LanguageSpec] = _build_language_specs()


def get_language_spec(lang: str) -> LanguageSpec:
    """Return immutable LanguageSpec for a MALI13 language code."""
    key = lang.strip().lower()
    if key not in LANGUAGE_SPECS:
        raise ValueError(f"Unsupported MALI13 language code: {lang!r}")
    return LANGUAGE_SPECS[key]


# ---------------------------------------------------------------------------
# 20-Page / 20-Chapter Multi-Domain Book Blueprint (1 Full Page per Chapter)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class DomainPart:
    """One of the 5 thematic parts in each 20-page book."""

    part_num: int
    domain_id: str
    title: str
    ratio: float
    chapters: int
    pages: int
    start_chapter: int
    end_chapter: int
    start_page: int
    end_page: int
    editorial_focus: str


@dataclass(frozen=True)
class ChapterSpec:
    """Blueprint specification for one 1-page chapter inside a 20-page book."""

    chapter_num: int
    part_num: int
    domain_id: str
    title: str
    start_page: int
    end_page: int
    summary_beat: str
    target_words_per_page: int = TARGET_WORDS_PER_PAGE


DOMAIN_PARTS: Tuple[DomainPart, ...] = (
    DomainPart(
        part_num=1,
        domain_id="scifi",
        title="Part I — Sahelian Speculative Sci-Fi: The Iron Meridian of the Niger",
        ratio=0.40,
        chapters=8,
        pages=8,
        start_chapter=1,
        end_chapter=8,
        start_page=1,
        end_page=8,
        editorial_focus=(
            "Orbital solar reflectors over the Inner Niger Delta, ancient/future linguistic "
            "relays keyed to Mali's 13 grammars, dust-storm navigation, and polyglot archivists."
        ),
    ),
    DomainPart(
        part_num=2,
        domain_id="ecology",
        title="Part II — Ecology, Hydrology & Agronomic Engineering",
        ratio=0.15,
        chapters=3,
        pages=3,
        start_chapter=9,
        end_chapter=11,
        start_page=9,
        end_page=11,
        editorial_focus=(
            "Flood-recession farming along the Niger and Bani, solar micro-grids, "
            "soil restoration, and millet/sorghum drought resilience."
        ),
    ),
    DomainPart(
        part_num=3,
        domain_id="jurisprudence",
        title="Part III — Civic Jurisprudence & Oral Governance",
        ratio=0.15,
        chapters=3,
        pages=3,
        start_chapter=12,
        end_chapter=14,
        start_page=12,
        end_page=14,
        editorial_focus=(
            "Sanankuya mediation, transhumance and water-rights treaties, "
            "village council deliberation, and sovereign AI governance."
        ),
    ),
    DomainPart(
        part_num=4,
        domain_id="medicine",
        title="Part IV — Community Medicine & Public Health",
        ratio=0.15,
        chapters=3,
        pages=3,
        start_chapter=15,
        end_chapter=17,
        start_page=15,
        end_page=17,
        editorial_focus=(
            "Seasonal epidemiology, maternal and neonatal care, oral rehydration, "
            "heat resilience, and local Sahelian botanical pharmacology."
        ),
    ),
    DomainPart(
        part_num=5,
        domain_id="algorithms",
        title="Part V — Algorithmic Thinking & Applied Crafts",
        ratio=0.15,
        chapters=3,
        pages=3,
        start_chapter=18,
        end_chapter=20,
        start_page=18,
        end_page=20,
        editorial_focus=(
            "Weaving and bògòlan combinatorics, indigenous numeration systems, "
            "deterministic state machines, and computing fundamentals."
        ),
    ),
)

DOMAIN_BY_ID: Dict[str, DomainPart] = {part.domain_id: part for part in DOMAIN_PARTS}


def _build_chapter_specs() -> Tuple[ChapterSpec, ...]:
    chapter_defs = (
        # Part I: Sahelian Speculative Sci-Fi (Chapters 1-8, Pages 1-80)
        (1, 1, "scifi", "The Mirrors Above Joliba",
         "First activation of the orbital solar reflectors over Mopti and the Inner Niger Delta."),
        (2, 1, "scifi", "The Brass Relay of Sankoré",
         "Archivists in Timbuktu decode a thirteen-grammar signal embedded in ancient star tables."),
        (3, 1, "scifi", "Harmattan Over Bandiagara",
         "Navigating a charged dust storm along the escarpment using acoustic and optical beacons."),
        (4, 1, "scifi", "The Meridian Loom",
         "Synchronizing linguistic keys across Bamako, Ségou, and Gao to stabilize the power grid."),
        (5, 1, "scifi", "Beneath the Great Bùlon",
         "A subterranean scriptorium preserves immutable root lexicons against solar-flare corruption."),
        (6, 1, "scifi", "Salt Caravans of Taoudenni",
         "Autonomous solar sleds cross the northern desert guided by Tamasheq and Hassaniya waypoints."),
        (7, 1, "scifi", "The River That Remembered",
         "Hydrological sensors along the Bani River avert a seasonal flood surge through polyglot alerts."),
        (8, 1, "scifi", "Convergence at the Iron Meridian",
         "All thirteen language keepers seal the orbital treaty above the sunlit delta."),
        # Part II: Ecology, Hydrology & Agronomic Engineering (Chapters 9-11, Pages 81-110)
        (9, 2, "ecology", "Flood-Recession Rhythms of the Inner Delta",
         "Measuring seasonal rise and fall of the Niger and Bani for rice and millet cultivation."),
        (10, 2, "ecology", "Soil Restoration and Drought-Resilient Grain",
         "Half-moon basins, composting, and sorghum/millet seed selection across arid zones."),
        (11, 2, "ecology", "Solar Micro-Grids and Community Irrigation",
         "Sizing community solar pumps, water storage tanks, and equitable maintenance schedules."),
        # Part III: Civic Jurisprudence & Oral Governance (Chapters 12-14, Pages 111-140)
        (12, 3, "jurisprudence", "Sanankuya and Restorative Mediation",
         "How joking-kinship covenants defuse disputes between farming and pastoral communities."),
        (13, 3, "jurisprudence", "Water-Rights Treaties and Shared Commons",
         "Drafting transparent seasonal accords for grazing corridors, fisheries, and wells."),
        (14, 3, "jurisprudence", "Council Accountability and Sovereign Digital Archives",
         "Governing community data, language models, and public registries under local consent."),
        # Part IV: Community Medicine & Public Health (Chapters 15-17, Pages 141-170)
        (15, 4, "medicine", "Seasonal Epidemiology and Early Prevention",
         "Recognizing malaria, meningitis, and heat-stress patterns across wet and dry seasons."),
        (16, 4, "medicine", "Maternal Care, Nutrition, and Hydration",
         "Community birth attendants, clean water protocols, and infant nutrition practices."),
        (17, 4, "medicine", "Sahelian Botanical Pharmacology and Safe Practice",
         "Documenting verified medicinal plants, dosage discipline, and clinic referral pathways."),
        # Part V: Algorithmic Thinking & Applied Crafts (Chapters 18-20, Pages 171-200)
        (18, 5, "algorithms", "Bògòlan Geometry and Loom Combinatorics",
         "Encoding symmetries, state transitions, and parity checks in mud-cloth and weaving patterns."),
        (19, 5, "algorithms", "Indigenous Numeration and Deterministic Logic",
         "Base systems, counting tallies, and finite-state verification in Malian oral mathematics."),
        (20, 5, "algorithms", "From Morphotactic Grammars to Sovereign Computing",
         "How deterministic FSTs and transparent algorithms preserve linguistic integrity at scale."),
    )
    specs = []
    for ch_num, part_num, dom_id, title, beat in chapter_defs:
        start_p = (ch_num - 1) * PAGES_PER_CHAPTER + 1
        end_p = ch_num * PAGES_PER_CHAPTER
        specs.append(
            ChapterSpec(
                chapter_num=ch_num,
                part_num=part_num,
                domain_id=dom_id,
                title=title,
                start_page=start_p,
                end_page=end_p,
                summary_beat=beat,
            )
        )
    return tuple(specs)


CHAPTER_SPECS: Tuple[ChapterSpec, ...] = _build_chapter_specs()


def get_chapter_for_page(page_num: int) -> ChapterSpec:
    """Return the ChapterSpec governing 1-based page number (1..20)."""
    if page_num < 1 or page_num > PAGES_PER_BOOK:
        raise ValueError(f"page_num must be in 1..{PAGES_PER_BOOK}, got {page_num}")
    idx = (page_num - 1) // PAGES_PER_CHAPTER
    return CHAPTER_SPECS[idx]


def get_domain_for_page(page_num: int) -> DomainPart:
    """Return the DomainPart governing 1-based page number (1..20)."""
    ch = get_chapter_for_page(page_num)
    return DOMAIN_BY_ID[ch.domain_id]


# ---------------------------------------------------------------------------
# Locked Story-Bible [PROPER] Proper-Noun Whitelist (Versioned + SHA-256)
# ---------------------------------------------------------------------------

PROPER_NOUN_WHITELIST_VERSION: str = "1.0.0"

CANONICAL_PROPER_NOUNS: Tuple[str, ...] = (
    # Cities, regions & landmarks of Mali and the Sahel
    "Bamako", "Timbuktu", "Tombouctou", "Djenne", "Jenne", "Djenné",
    "Segou", "Ségou", "Mopti", "Gao", "Kidal", "Kayes", "Sikasso",
    "Koulikoro", "Bandiagara", "Hombori", "Taoudenni", "Niarela", "Niaréla",
    "Sankore", "Sankoré", "Kangaba", "Kita", "Nioro", "Koutiala", "San",
    "Joliba", "Niger", "Bani", "Mali", "Sahel", "Sahara", "Macina", "Maasina",
    "Mande", "Mandé", "Wassoulou", "Bélédougou", "Beledougou", "Azawad",
    # Scriptorium & Story-Bible vessels, artifacts, institutions
    "Bulon", "Bùlon", "Sebeni", "Sɛbɛni", "DabaX", "Meridian", "Helios",
    "Karato", "Sanankuya", "Bogolan", "Bògòlan", "Kora", "Balafon",
    # Recurring Story-Bible characters across all 13 books
    "Nsan", "Amadou", "Aminata", "Oumar", "Fatoumata", "Moussa", "Aissata",
    "Sekou", "Sékou", "Mariam", "Kadiatou", "Modibo", "Binta", "Sidi",
    "Lalla", "Alhaji", "Ibrahim", "Salimata", "Bakary", "Rokia", "Tidiani",
    "Awa", "Fanta", "Sundiata", "Mansa", "Askia", "Zahara", "Nuru", "Kala",
    # Language & ethnic autonyms referenced in cross-cultural chapters
    "Bamanankan", "Fulfulde", "Hassaniya", "Tamasheq", "Songhay", "Soninke",
    "Senufo", "Supyire", "Mamara", "Dogon", "Bozo", "Bomu", "Khassonke",
    "Maninka", "DNAFLA", "MALI13",
)


def _normalize_proper_key(token: str) -> str:
    return unicodedata.normalize("NFC", normalize_homoglyphs(token)).strip().lower()


STORY_BIBLE_PROPER_NOUNS: FrozenSet[str] = frozenset(
    _normalize_proper_key(name) for name in CANONICAL_PROPER_NOUNS
)


def _compute_whitelist_sha256() -> str:
    payload = PROPER_NOUN_WHITELIST_VERSION + "\n" + "\n".join(sorted(STORY_BIBLE_PROPER_NOUNS))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


PROPER_NOUN_WHITELIST_SHA256: str = _compute_whitelist_sha256()


def is_whitelisted_proper_noun(token: str) -> bool:
    """Return True if token matches the locked Story-Bible [PROPER] whitelist."""
    key = _normalize_proper_key(token)
    if not key:
        return False
    if key in STORY_BIBLE_PROPER_NOUNS:
        return True
    # Also accept hyphenated proper compounds whose parts are all whitelisted
    if "-" in key:
        parts = [p for p in key.split("-") if p]
        if len(parts) >= 2 and all(p in STORY_BIBLE_PROPER_NOUNS for p in parts):
            return True
    return False


# ---------------------------------------------------------------------------
# Edition No. 6 Forward Linguistic Grounding Rulebook Loader (Gracefully Optional)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class GroundingRulebook:
    """Edition No. 6 grammatical grounding rulebook for prompt conditioning."""

    lang: str
    ed6_code: Optional[str]
    available: bool
    source: str
    rules_summary: str
    rules_markdown: str


# Compact, verified typological summaries distilled from Edition No. 6 (9 overlapping languages)
_BUILTIN_ED6_SUMMARIES: Dict[str, str] = {
    "bam": (
        "Bambara (bam): SOV order with obligatory TAM markers (bɛ/tɛ/ye/ka/bɛna). "
        "Use DNAFLA NFC characters (ɛ, ɔ, ɲ, ŋ), postpositions (la/na, kɔnɔ, kan), "
        "and plural suffix -w on nouns. Keep clauses concise and morphologically attested."
    ),
    "bmq": (
        "Bomu (bmq): Gur noun-class suffixing and tonal agreement; preserve DNAFLA NFC "
        "vowels and implosives (ɛ, ɔ, ɓ, ɗ). Maintain consistent class concord between head noun and modifier."
    ),
    "dtm": (
        "Dogon (dtm / dts): Strict SOV clause chaining with postpositions and final verb "
        "inflection; preserve DNAFLA NFC (ɛ, ɔ, ŋ) and honorific/plural agreement."
    ),
    "ful": (
        "Maasina Fulfulde (ful / ffm): Preserve noun-class suffixes (~20+ classes) and "
        "initial consonant alternation; use DNAFLA NFC implosives and palatals (ɓ, ɗ, ƴ, ŋ, ɲ)."
    ),
    "kao": (
        "Khassonke (kao): West Mande SOV with characteristic velar fricative x and "
        "aspectual particles; preserve DNAFLA NFC (ɛ, ɔ, ɲ, ŋ)."
    ),
    "mku": (
        "Maninka (mku / mwk): Manding SOV with Kita/Konyanka lexical and possessive "
        "constructions; preserve DNAFLA NFC (ɛ, ɔ, ɲ, ŋ) and avoid drifting into Bambara forms."
    ),
    "myk": (
        "Mamara Senufo (myk): Senufo noun-class pronouns and serial verb constructions; "
        "preserve DNAFLA NFC (ɛ, ɔ, ɲ, ŋ) and gender concord."
    ),
    "spp": (
        "Supyire Senufo (spp): Five-gender concord system and clause-final TAM particles; "
        "preserve DNAFLA NFC (ɛ, ɔ, ɲ, ŋ) and avoid drifting into Mamara forms."
    ),
    "taq": (
        "Tamasheq (taq): Prefix-suffix Berber verb templates and emphatic consonants "
        "(ă, ə, ɣ, ḍ, ḥ, ṭ, ẓ); maintain VSO/SVO agreement and DNAFLA NFC diacritics."
    ),
}


def load_ed6_rulebook(
    lang: str,
    rulebooks_dir: Optional[Path] = None,
) -> GroundingRulebook:
    """Load Edition No. 6 grounding rulebook for `lang` if available.

    Gracefully returns `available=False` for languages without an Ed. 6 rulebook
    (`boz`, `mey`, `ses`, `snk`), and never performs surprise network I/O.
    """
    spec = get_language_spec(lang)
    if spec.ed6_code is None:
        return GroundingRulebook(
            lang=spec.code,
            ed6_code=None,
            available=False,
            source="none",
            rules_summary=(
                f"{spec.name} ({spec.code}): {spec.typology}. "
                "No Edition No. 6 rulebook; rely strictly on immutable sebeni baseline lexicon."
            ),
            rules_markdown="",
        )

    search_dirs: Sequence[Path] = (
        [rulebooks_dir] if rulebooks_dir is not None else []
    ) + [
        SITE_DATA_DIR / "ed6_rules",
        REPO_ROOT / "data" / "ed6_rules",
    ]
    for directory in search_dirs:
        if not directory.is_dir():
            continue
        for candidate in (
            directory / f"{spec.ed6_code}.md",
            directory / f"{spec.ed6_code}_rules.md",
            directory / f"{spec.code}.md",
        ):
            if candidate.is_file():
                md = candidate.read_text(encoding="utf-8").strip()
                summary = _BUILTIN_ED6_SUMMARIES.get(spec.code, md[:320])
                return GroundingRulebook(
                    lang=spec.code,
                    ed6_code=spec.ed6_code,
                    available=True,
                    source=str(candidate),
                    rules_summary=summary,
                    rules_markdown=md,
                )

    summary = _BUILTIN_ED6_SUMMARIES.get(spec.code, "")
    return GroundingRulebook(
        lang=spec.code,
        ed6_code=spec.ed6_code,
        available=bool(summary),
        source=f"builtin:ed6:{spec.ed6_code}" if summary else "none",
        rules_summary=summary,
        rules_markdown=summary,
    )
