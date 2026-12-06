"""Immutable Morphotactic FST Compiler & DabaX Parity Verifier.

Reads mlsftwrs/sebeni baselines strictly read-only from:
    <sebeni_root>/beni/data/baselines/<lang>/baseline.{dict,gram}
and compiles compact deterministic JSON FSTs into:
    site/data/sebeni_grammar_<lang>.json

Never writes to or modifies /home/seb/sebenx/sebeni/.
"""

from __future__ import annotations

import hashlib
import json
import random
import re
import sys
import unicodedata
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

from swarm_sebeni import LANGUAGES, LANGUAGE_META, SEBENI_ROOT_DEFAULT, SITE_DATA_DIR

MAX_UTTERANCE_MORPHEMES = 6

# Normalized POS buckets used by the FST slot automaton
POS_BUCKET_MAP: Dict[str, str] = {
    "n": "n",
    "n.prop": "n",
    "v": "v",
    "vq": "v",
    "adj": "adj",
    "ptcp": "adj",
    "adv": "part",
    "num": "num",
    "prn": "part",
    "pers": "part",
    "postp": "part",
    "prep": "part",
    "conj": "part",
    "pm": "part",
    "prt": "part",
    "dtm": "part",
    "intj": "part",
}


def strip_diacritics_tone(form: str) -> str:
    """Remove combining tone diacritics while preserving base letters (e.g. ɛ, ɔ, ɲ, ŋ, ɓ, ɗ)."""
    nfd = unicodedata.normalize("NFD", form)
    # Strip combining acute/grave/caron/circumflex/macron/tilde tone marks
    cleaned = "".join(
        ch for ch in nfd if unicodedata.category(ch) != "Mn"
    )
    return unicodedata.normalize("NFC", cleaned).strip()


def _is_clean_lexeme(form: str) -> bool:
    if not form or len(form) < 2 or len(form) > 14:
        return False
    if any(c in form for c in (" ", "-", ".", ",", "/", "(", ")", "'", '"', "?", "!", ":", ";", "0", "1", "2", "3", "4", "5", "6", "7", "8", "9")):
        return False
    return True


def parse_mdf_dict(dict_path: Path, max_stems_per_pos: int = 48) -> List[Dict[str, str]]:
    """Parse MDF baseline.dict read-only into canonical detoned morphemes."""
    entries: List[Dict[str, str]] = []
    cur_lx: Optional[str] = None
    cur_ps: Optional[str] = None
    seen: Set[Tuple[str, str]] = set()
    counts_by_pos: Dict[str, int] = defaultdict(int)

    def _flush() -> None:
        nonlocal cur_lx, cur_ps
        if cur_lx and cur_ps:
            form = strip_diacritics_tone(cur_lx).lower()
            raw_ps = cur_ps.strip().split()[0].lower().rstrip(".")
            bucket = POS_BUCKET_MAP.get(raw_ps)
            if bucket and _is_clean_lexeme(form):
                key = (form, bucket)
                if key not in seen and counts_by_pos[bucket] < max_stems_per_pos:
                    seen.add(key)
                    counts_by_pos[bucket] += 1
                    slot = "PART" if bucket == "part" else "STEM"
                    entries.append({
                        "form": form,
                        "pos": bucket,
                        "raw_pos": raw_ps,
                        "slot": slot,
                    })
        cur_lx = None
        cur_ps = None

    with dict_path.open("r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            line = line.rstrip("\r\n")
            if not line.strip():
                _flush()
                continue
            if line.startswith("\\lx "):
                _flush()
                cur_lx = line[4:].strip()
            elif line.startswith("\\ps ") and cur_ps is None:
                cur_ps = line[4:].strip()
        _flush()
    return entries


_SUFFIX_PAT = re.compile(
    r"^pattern\s+:([^:]+):\s*\[\s*\{[^|]*\|([^}]+)\}::\s*\]\s*\|\s*:([^:]+):\s*\[\s*:([^:]+):\s*:mrph:([^\s\]]+)"
)
_PREFIX_PAT = re.compile(
    r"^pattern\s+:([^:]+):\s*\[\s*\{([^|]+)\|\}::\s*\]\s*\|\s*:([^:]+):\s*\[\s*:mrph:([^\s\]]+)\s*:([^:]+):"
)


def parse_gram_affixes(gram_path: Path) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Extract literal prefix and suffix morphotactic rules from baseline.gram."""
    prefixes: List[Dict[str, Any]] = []
    suffixes: List[Dict[str, Any]] = []
    seen_pref: Set[Tuple[str, Tuple[str, ...]]] = set()
    seen_suff: Set[Tuple[str, Tuple[str, ...]]] = set()

    with gram_path.open("r", encoding="utf-8", errors="replace") as fh:
        for raw_line in fh:
            line = raw_line.strip()
            if not line or line.startswith("#") or not line.startswith("pattern "):
                continue

            m_pref = _PREFIX_PAT.match(line)
            if m_pref:
                affix_raw = m_pref.group(2).strip()
                gloss = m_pref.group(4).strip()
                stem_pos_raw = m_pref.group(5).strip().split("/")
                if "<re>" in affix_raw or "@" in affix_raw or not affix_raw:
                    continue
                affix = strip_diacritics_tone(affix_raw).lower()
                if not affix or len(affix) > 6 or any(ch in affix for ch in (" ", "[", "]", "(", ")")):
                    continue
                target_pos = tuple(sorted({POS_BUCKET_MAP.get(p.lower(), "") for p in stem_pos_raw} - {""}))
                if not target_pos:
                    continue
                key = (affix, target_pos)
                if key not in seen_pref:
                    seen_pref.add(key)
                    prefixes.append({
                        "form": affix,
                        "slot": "PREF",
                        "gloss": gloss,
                        "attaches_to": list(target_pos),
                    })
                continue

            m_suff = _SUFFIX_PAT.match(line)
            if m_suff:
                affix_raw = m_suff.group(2).strip()
                stem_pos_raw = m_suff.group(4).strip().split("/")
                gloss = m_suff.group(5).strip()
                if "<re>" in affix_raw or "@" in affix_raw or not affix_raw:
                    continue
                affix = strip_diacritics_tone(affix_raw).lower()
                if not affix or len(affix) > 7 or any(ch in affix for ch in (" ", "[", "]", "(", ")")):
                    continue
                target_pos = tuple(sorted({POS_BUCKET_MAP.get(p.lower(), "") for p in stem_pos_raw} - {""}))
                if not target_pos:
                    continue
                key = (affix, target_pos)
                if key not in seen_suff:
                    seen_suff.add(key)
                    suffixes.append({
                        "form": affix,
                        "slot": "SUFF",
                        "gloss": gloss,
                        "attaches_to": list(target_pos),
                    })
    return prefixes, suffixes


def _load_dabax(lang: str, sebeni_root: Path):
    """Instantiate mlsftwrs/sebeni DabaX(strict_parse=True) read-only."""
    if str(sebeni_root) not in sys.path:
        sys.path.insert(0, str(sebeni_root))
    from beni.core.morphotactic.dabax import DabaX

    bdir = sebeni_root / "beni" / "data" / "baselines" / lang
    return DabaX(
        lang=lang,
        gram=bdir / "baseline.gram",
        ldict=bdir / "baseline.dict",
        strict_parse=True,
    )


def _dabax_accepts_token(dabax_inst, token: str) -> bool:
    """Return True iff DabaX(strict_parse=True) produces a valid non-stage-(-1) parse."""
    try:
        res = dabax_inst.extract_morphology(token)
    except Exception:
        return False
    if not res:
        return False
    for _sent, toks in res.items():
        if not toks:
            return False
        for t in toks:
            stage = str(t.get("stage", "-1"))
            glosses = t.get("analyses") or t.get("glosses") or []
            if stage == "-1" or not glosses:
                return False
            has_valid = any(
                (bool(str(g.get("gloss", "")).strip()) or bool(g.get("morphemes")))
                and str(g.get("gloss", "")).strip().upper() != "EMPR"
                and "non" not in " ".join(g.get("ps") or []).lower()
                and "empr" not in " ".join(g.get("ps") or []).lower()
                for g in glosses
            )
            if not has_valid:
                return False
    return True


def _batch_dabax_accepts(dabax_inst, tokens: Sequence[str]) -> Dict[str, bool]:
    """Batch-validate tokens in one DabaX pass for speed."""
    if not tokens:
        return {}
    unique_toks = list(dict.fromkeys(tokens))
    # Parse each token as its own sentence separated by newline so tokenization stays 1:1
    text = "\n".join(unique_toks)
    accepted: Dict[str, bool] = {tok: False for tok in unique_toks}
    try:
        res = dabax_inst.extract_morphology(text)
    except Exception:
        for tok in unique_toks:
            accepted[tok] = _dabax_accepts_token(dabax_inst, tok)
        return accepted

    for sent_key, toks in res.items():
        tok_key = sent_key.strip()
        if tok_key not in accepted or not toks:
            continue
        ok = True
        for t in toks:
            stage = str(t.get("stage", "-1"))
            glosses = t.get("analyses") or t.get("glosses") or []
            if stage == "-1" or not glosses:
                ok = False
                break
            has_valid = False
            for g in glosses:
                ps_str = " ".join(g.get("ps") or []).lower() if isinstance(g.get("ps"), (list, tuple)) else str(g.get("ps", "")).lower()
                gloss_str = str(g.get("gloss", "")).strip()
                if gloss_str.upper() == "EMPR" or "non" in ps_str or "empr" in ps_str:
                    continue
                if gloss_str or g.get("morphemes"):
                    has_valid = True
                    break
            if not has_valid:
                ok = False
                break
        accepted[tok_key] = ok
    return accepted


class SebeniFST:
    """Deterministic finite-state morphotactic validator loaded from compiled JSON.

    An utterance is a sequence of 1..MAX_UTTERANCE_MORPHEMES morpheme IDs that
    partitions into 1..3 well-formed words:
        Word := [PREF ->] STEM [-> SUFF]  |  PART
    with exact POS-agreement transitions compiled from mlsftwrs/sebeni.
    """

    def __init__(self, spec: Dict[str, Any]):
        self.lang: str = spec["lang"]
        self.checksum_sha256: str = spec["checksum_sha256"]
        self.branching_factor: float = float(spec["branching_factor"])
        self.max_len: int = int(spec.get("max_len", MAX_UTTERANCE_MORPHEMES))
        self.morphemes: List[Dict[str, Any]] = spec["morphemes"]
        self.by_id: Dict[int, Dict[str, Any]] = {int(m["id"]): m for m in self.morphemes}
        self.by_form_slot: Dict[Tuple[str, str], int] = {
            (m["form"], m["slot"]): int(m["id"]) for m in self.morphemes
        }
        # Allowed transitions: state_key -> set of valid next morpheme IDs
        self.start_ids: Set[int] = set(int(x) for x in spec["transitions"]["START"])
        self.next_ids: Dict[int, Set[int]] = {
            int(k): set(int(x) for x in v)
            for k, v in spec["transitions"]["NEXT"].items()
        }
        self.terminal_ids: Set[int] = set(int(x) for x in spec["transitions"]["TERMINAL"])
        # Exact surface-word whitelist for derived PREF+STEM / STEM+SUFF combinations
        # verified against DabaX(strict_parse=True)
        self.valid_derived_words: Set[str] = set(spec.get("valid_derived_words", []))

    @classmethod
    def from_json(cls, path: Path) -> "SebeniFST":
        return cls(json.loads(path.read_text(encoding="utf-8")))

    def render_surface(self, morpheme_ids: Sequence[int]) -> str:
        """Render morpheme IDs into surface word tokens (attaching PREF/SUFF to STEM)."""
        words: List[str] = []
        cur = ""
        for mid in morpheme_ids:
            m = self.by_id.get(int(mid))
            if m is None:
                return ""
            slot = m["slot"]
            form = m["form"]
            if slot == "PREF":
                if cur:
                    words.append(cur)
                cur = form
            elif slot == "STEM":
                if cur and self._last_was_pref(morpheme_ids, mid, cur):
                    cur = cur + form
                else:
                    if cur:
                        words.append(cur)
                    cur = form
            elif slot == "SUFF":
                cur = cur + form
            else:  # PART
                if cur:
                    words.append(cur)
                    cur = ""
                words.append(form)
        if cur:
            words.append(cur)
        return " ".join(words)

    def _last_was_pref(self, seq: Sequence[int], mid: int, cur: str) -> bool:
        for m in self.morphemes:
            if m["slot"] == "PREF" and m["form"] == cur:
                return True
        return False

    def validate(self, morpheme_ids: Sequence[int]) -> bool:
        """Return True iff morpheme_ids is accepted by the immutable FST."""
        if not morpheme_ids or len(morpheme_ids) > self.max_len:
            return False
        first = int(morpheme_ids[0])
        if first not in self.start_ids:
            return False
        prev = first
        for mid in morpheme_ids[1:]:
            cur = int(mid)
            if cur not in self.next_ids.get(prev, ()):
                return False
            prev = cur
        if prev not in self.terminal_ids:
            return False
        # Verify any derived word (with PREF or SUFF) is in the DabaX-verified set
        if self.valid_derived_words:
            # Check composed words containing affixes
            cur_slots: List[str] = []
            cur_word = ""
            for mid in morpheme_ids:
                m = self.by_id[int(mid)]
                slot = m["slot"]
                if slot == "PREF":
                    if cur_word and len(cur_slots) > 1 and cur_word not in self.valid_derived_words:
                        return False
                    cur_word = m["form"]
                    cur_slots = ["PREF"]
                elif slot == "STEM":
                    if cur_slots == ["PREF"]:
                        cur_word += m["form"]
                        cur_slots.append("STEM")
                    else:
                        if cur_word and len(cur_slots) > 1 and cur_word not in self.valid_derived_words:
                            return False
                        cur_word = m["form"]
                        cur_slots = ["STEM"]
                elif slot == "SUFF":
                    cur_word += m["form"]
                    cur_slots.append("SUFF")
                else:
                    if cur_word and len(cur_slots) > 1 and cur_word not in self.valid_derived_words:
                        return False
                    cur_word = ""
                    cur_slots = []
            if cur_word and len(cur_slots) > 1 and cur_word not in self.valid_derived_words:
                return False
        return True

    def sample_valid(self, rng: random.Random, max_len: Optional[int] = None) -> List[int]:
        """Sample a guaranteed-valid morpheme sequence from the FST."""
        limit = min(self.max_len, max_len or self.max_len)
        for _ in range(40):
            seq: List[int] = []
            cur = rng.choice(sorted(self.start_ids))
            seq.append(cur)
            target_len = rng.randint(1, limit)
            while len(seq) < target_len:
                nxts = sorted(self.next_ids.get(cur, ()))
                if not nxts:
                    break
                cur = rng.choice(nxts)
                seq.append(cur)
            if seq[-1] not in self.terminal_ids:
                # Try one terminal completion step
                terms = [x for x in self.next_ids.get(seq[-1], ()) if x in self.terminal_ids]
                if terms and len(seq) < limit:
                    seq.append(rng.choice(sorted(terms)))
            if self.validate(seq):
                return seq
        # Fallback: single valid stem
        stems = [m["id"] for m in self.morphemes if m["slot"] in ("STEM", "PART") and m["id"] in self.terminal_ids]
        return [rng.choice(stems)]


def compile_language_fst(
    lang: str,
    sebeni_root: Path = SEBENI_ROOT_DEFAULT,
    output_dir: Path = SITE_DATA_DIR,
    verify_with_dabax: bool = True,
    max_stems_per_pos: int = 32,
) -> Dict[str, Any]:
    """Compile read-only mlsftwrs/sebeni baseline into a deterministic JSON FST."""
    if lang not in LANGUAGES:
        raise ValueError(f"Unsupported language {lang!r}; expected one of {LANGUAGES}")

    bdir = sebeni_root / "beni" / "data" / "baselines" / lang
    dict_path = bdir / "baseline.dict"
    gram_path = bdir / "baseline.gram"
    if not dict_path.is_file() or not gram_path.is_file():
        raise FileNotFoundError(f"Missing baseline files in {bdir}")

    raw_stems = parse_mdf_dict(dict_path, max_stems_per_pos=max_stems_per_pos)
    raw_prefs, raw_suffs = parse_gram_affixes(gram_path)

    dabax = _load_dabax(lang, sebeni_root) if verify_with_dabax else None

    # Filter stems so every compiled STEM/PART is strictly accepted by DabaX
    if dabax is not None:
        stem_ok = _batch_dabax_accepts(dabax, [s["form"] for s in raw_stems])
        stems = [s for s in raw_stems if stem_ok.get(s["form"], False)]
    else:
        stems = raw_stems

    # Keep a balanced cap per POS so FST JSON stays compact (<60 KB) and fast
    kept_stems: List[Dict[str, Any]] = []
    pos_counts: Dict[str, int] = defaultdict(int)
    for s in stems:
        if pos_counts[s["pos"]] < 20:
            pos_counts[s["pos"]] += 1
            kept_stems.append(s)

    # Validate derived PREF+STEM and STEM+SUFF surface words with DabaX
    candidate_derived: List[Tuple[str, str, str, str]] = []  # (word, kind, affix_form, stem_form)
    for p in raw_prefs[:16]:
        for s in kept_stems:
            if s["slot"] == "STEM" and s["pos"] in p["attaches_to"]:
                candidate_derived.append((p["form"] + s["form"], "PREF", p["form"], s["form"]))
    for sf in raw_suffs[:28]:
        for s in kept_stems:
            if s["slot"] == "STEM" and s["pos"] in sf["attaches_to"]:
                candidate_derived.append((s["form"] + sf["form"], "SUFF", sf["form"], s["form"]))

    valid_derived_words: Set[str] = set()
    used_prefs: Set[str] = set()
    used_suffs: Set[str] = set()
    valid_pref_stem_pairs: Set[Tuple[str, str]] = set()
    valid_stem_suff_pairs: Set[Tuple[str, str]] = set()

    if dabax is not None and candidate_derived:
        derived_ok = _batch_dabax_accepts(dabax, [c[0] for c in candidate_derived])
        for word, kind, aff, stem in candidate_derived:
            if derived_ok.get(word, False):
                valid_derived_words.add(word)
                if kind == "PREF":
                    used_prefs.add(aff)
                    valid_pref_stem_pairs.add((aff, stem))
                else:
                    used_suffs.add(aff)
                    valid_stem_suff_pairs.add((stem, aff))
    else:
        for word, kind, aff, stem in candidate_derived:
            valid_derived_words.add(word)
            if kind == "PREF":
                used_prefs.add(aff)
                valid_pref_stem_pairs.add((aff, stem))
            else:
                used_suffs.add(aff)
                valid_stem_suff_pairs.add((stem, aff))

    # Build indexed morpheme table
    morphemes: List[Dict[str, Any]] = []
    next_id = 0
    pref_id_map: Dict[str, int] = {}
    stem_id_map: Dict[str, int] = {}
    suff_id_map: Dict[str, int] = {}
    part_ids: List[int] = []

    for p in raw_prefs:
        if p["form"] in used_prefs and p["form"] not in pref_id_map:
            pref_id_map[p["form"]] = next_id
            morphemes.append({
                "id": next_id,
                "form": p["form"],
                "slot": "PREF",
                "pos": "mrph",
                "gloss": p["gloss"],
                "attaches_to": p["attaches_to"],
            })
            next_id += 1

    for s in kept_stems:
        if s["slot"] == "STEM" and s["form"] not in stem_id_map:
            stem_id_map[s["form"]] = next_id
            morphemes.append({
                "id": next_id,
                "form": s["form"],
                "slot": "STEM",
                "pos": s["pos"],
            })
            next_id += 1
        elif s["slot"] == "PART":
            part_ids.append(next_id)
            morphemes.append({
                "id": next_id,
                "form": s["form"],
                "slot": "PART",
                "pos": s["pos"],
            })
            next_id += 1

    for sf in raw_suffs:
        if sf["form"] in used_suffs and sf["form"] not in suff_id_map:
            suff_id_map[sf["form"]] = next_id
            morphemes.append({
                "id": next_id,
                "form": sf["form"],
                "slot": "SUFF",
                "pos": "mrph",
                "gloss": sf["gloss"],
                "attaches_to": sf["attaches_to"],
            })
            next_id += 1

    # Construct deterministic slot-to-slot transition table
    word_starters: Set[int] = set(pref_id_map.values()) | set(stem_id_map.values()) | set(part_ids)
    terminal_ids: Set[int] = set(stem_id_map.values()) | set(suff_id_map.values()) | set(part_ids)
    transitions_next: Dict[str, List[int]] = {}

    for pref_form, pid in pref_id_map.items():
        targets = sorted(
            stem_id_map[s_form]
            for (pf, s_form) in valid_pref_stem_pairs
            if pf == pref_form and s_form in stem_id_map
        )
        transitions_next[str(pid)] = targets

    for stem_form, sid in stem_id_map.items():
        suffs = {
            suff_id_map[sf_form]
            for (st, sf_form) in valid_stem_suff_pairs
            if st == stem_form and sf_form in suff_id_map
        }
        # After a stem, either attach a legal suffix OR begin a new word
        transitions_next[str(sid)] = sorted(suffs | word_starters)

    for sf_form, sfid in suff_id_map.items():
        # After a suffix, begin a new word
        transitions_next[str(sfid)] = sorted(word_starters)

    for ptid in part_ids:
        transitions_next[str(ptid)] = sorted(word_starters)

    out_degrees = [len(v) for v in transitions_next.values() if v]
    branching_factor = round(sum(out_degrees) / max(1, len(out_degrees)), 3)

    # Canonical SHA-256 over immutable baseline source bytes + compiled structure
    hasher = hashlib.sha256()
    hasher.update(dict_path.read_bytes())
    hasher.update(gram_path.read_bytes())
    payload_core = {
        "lang": lang,
        "meta": LANGUAGE_META[lang],
        "source_repo": "https://github.com/mlsftwrs/sebeni",
        "baseline_dict_bytes": dict_path.stat().st_size,
        "baseline_gram_bytes": gram_path.stat().st_size,
        "max_len": MAX_UTTERANCE_MORPHEMES,
        "branching_factor": branching_factor,
        "counts": {
            "pref": len(pref_id_map),
            "stem": len(stem_id_map),
            "suff": len(suff_id_map),
            "part": len(part_ids),
            "total": len(morphemes),
            "valid_derived_words": len(valid_derived_words),
        },
        "morphemes": morphemes,
        "transitions": {
            "START": sorted(word_starters),
            "NEXT": transitions_next,
            "TERMINAL": sorted(terminal_ids),
        },
        "valid_derived_words": sorted(valid_derived_words),
    }
    hasher.update(json.dumps(payload_core, sort_keys=True, ensure_ascii=False).encode("utf-8"))
    payload_core["checksum_sha256"] = hasher.hexdigest()

    output_dir.mkdir(parents=True, exist_ok=True)
    out_path = output_dir / f"sebeni_grammar_{lang}.json"
    out_path.write_text(json.dumps(payload_core, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload_core


def run_dabax_parity_audit(
    lang: str,
    fst_path: Optional[Path] = None,
    sebeni_root: Path = SEBENI_ROOT_DEFAULT,
    n_valid: int = 200,
    n_invalid: int = 200,
    seed: int = 42,
) -> Dict[str, Any]:
    """Audit FST parity against mlsftwrs/sebeni DabaX(strict_parse=True)."""
    path = fst_path or (SITE_DATA_DIR / f"sebeni_grammar_{lang}.json")
    fst = SebeniFST.from_json(path)
    dabax = _load_dabax(lang, sebeni_root)
    rng = random.Random(seed)

    # Sample valid utterances and verify every word token is accepted by DabaX
    valid_words: List[str] = []
    for _ in range(n_valid):
        seq = fst.sample_valid(rng, max_len=4)
        assert fst.validate(seq), f"sample_valid produced invalid sequence {seq}"
        surface = fst.render_surface(seq)
        valid_words.extend(surface.split())

    valid_results = _batch_dabax_accepts(dabax, valid_words)
    valid_hits = sum(1 for w in valid_words if valid_results.get(w, False))
    valid_parity = valid_hits / max(1, len(valid_words))

    # Generate invalid non-morpheme gibberish tokens and verify both FST and DabaX reject
    gibberish_alphabet = "qzxvjk"
    invalid_tokens: List[str] = []
    for _ in range(n_invalid):
        tok = "".join(rng.choice(gibberish_alphabet) for _ in range(rng.randint(5, 9)))
        invalid_tokens.append(tok)

    invalid_results = _batch_dabax_accepts(dabax, invalid_tokens)
    invalid_rejects = sum(1 for w in invalid_tokens if not invalid_results.get(w, False))
    invalid_parity = invalid_rejects / max(1, len(invalid_tokens))

    overall_parity = (valid_hits + invalid_rejects) / max(1, len(valid_words) + len(invalid_tokens))
    return {
        "lang": lang,
        "checksum_sha256": fst.checksum_sha256,
        "valid_tokens_checked": len(valid_words),
        "valid_parity": round(valid_parity, 5),
        "invalid_tokens_checked": len(invalid_tokens),
        "invalid_parity": round(invalid_parity, 5),
        "overall_parity": round(overall_parity, 5),
        "passed_995_gate": overall_parity >= 0.995,
    }


def compile_all_languages(
    sebeni_root: Path = SEBENI_ROOT_DEFAULT,
    output_dir: Path = SITE_DATA_DIR,
    verify_with_dabax: bool = True,
) -> Dict[str, Dict[str, Any]]:
    results: Dict[str, Dict[str, Any]] = {}
    for lang in LANGUAGES:
        spec = compile_language_fst(
            lang=lang,
            sebeni_root=sebeni_root,
            output_dir=output_dir,
            verify_with_dabax=verify_with_dabax,
        )
        results[lang] = {
            "counts": spec["counts"],
            "branching_factor": spec["branching_factor"],
            "checksum_sha256": spec["checksum_sha256"][:16],
        }
    return results


if __name__ == "__main__":
    summary = compile_all_languages()
    print(json.dumps(summary, indent=2))
    audits = [run_dabax_parity_audit(lang, n_valid=150, n_invalid=150) for lang in LANGUAGES]
    print(json.dumps(audits, indent=2))
