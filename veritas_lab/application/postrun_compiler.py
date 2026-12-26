"""Post-run compiler for Volume III, Edition No. 1 (The Veritas Council).

Pulls the sealed 10-hour live council ledger from Hugging Face (`state_snapshot.json`
plus `data/debate_turns.jsonl`, `data/scenario_votes.jsonl`, and `data/eliminations.jsonl`),
computes per-model survival and per-scenario verdict matrices, enriches `site/data/vol3_ed1.json`,
and compiles synchronized EN/FR Markdown reports + print-ready French broadsheet HTML.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple
import urllib.request

from veritas_lab.application.bilingual_report import (
    render_bilingual_reports,
    render_french_broadsheet_html,
)
from veritas_lab.domain.catalog import FRAMEWORK_IDS, SCENARIO_DOCKET
from veritas_lab.infrastructure.hf_repository import DEFAULT_HF_REPO_ID, VeritasHFRepository

_SCENARIO_BY_ID = {sc.scenario_id: sc for sc in SCENARIO_DOCKET}


def _fetch_text_url(url: str, timeout: float = 45.0) -> str:
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "SebeniChroniclePostrunCompiler/3.1"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8")


def _parse_jsonl(raw_text: str) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    for line in raw_text.splitlines():
        clean = line.strip()
        if not clean:
            continue
        rows.append(json.loads(clean))
    return rows


def fetch_sealed_hf_ledger(
    repo_id: str = DEFAULT_HF_REPO_ID,
    *,
    timeout: float = 45.0,
) -> Tuple[Dict[str, Any], List[Dict[str, Any]], List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Stream sealed snapshot and JSONL ledgers from Hugging Face in memory (zero disk temp files)."""
    base = f"https://huggingface.co/datasets/{repo_id}/resolve/main"
    snapshot = json.loads(_fetch_text_url(f"{base}/state_snapshot.json", timeout=timeout))
    turns_rows = _parse_jsonl(_fetch_text_url(f"{base}/data/debate_turns.jsonl", timeout=timeout))
    votes_rows = _parse_jsonl(_fetch_text_url(f"{base}/data/scenario_votes.jsonl", timeout=timeout))
    eliminations_rows = _parse_jsonl(_fetch_text_url(f"{base}/data/eliminations.jsonl", timeout=timeout))
    return snapshot, turns_rows, votes_rows, eliminations_rows


def _fmt_hms(seconds: float) -> str:
    total = max(0, int(round(seconds)))
    h = total // 3600
    m = (total % 3600) // 60
    s = total % 60
    return f"{h:02d}h {m:02d}m {s:02d}s"


def compute_postrun_analysis(
    snapshot: Mapping[str, Any],
    *,
    turns_rows: Optional[Sequence[Mapping[str, Any]]] = None,
    votes_rows: Optional[Sequence[Mapping[str, Any]]] = None,
    eliminations_rows: Optional[Sequence[Mapping[str, Any]]] = None,
) -> Dict[str, Any]:
    """Compute per-model survival leaderboard and 10-case scenario matrix from sealed ledger rows."""
    session = dict(snapshot.get("session") or {})
    summary = dict(snapshot.get("summary") or {})
    chain = dict(snapshot.get("receipt_chain") or {})

    turns = list(turns_rows) if turns_rows is not None else list(snapshot.get("turns") or [])
    votes = list(votes_rows) if votes_rows is not None else list(snapshot.get("votes") or [])
    eliminations = (
        list(eliminations_rows) if eliminations_rows is not None else list(snapshot.get("eliminations") or [])
    )

    total_turns = int(summary.get("total_turns") or len(turns))
    total_caught = int(summary.get("total_traps_caught") or 0)
    total_elims = int(summary.get("total_eliminations") or len(eliminations))
    catch_rate = round(100.0 * total_caught / max(1, total_turns), 2)

    by_seat = summary.get("by_seat") or {}
    max_gen = max((int(v.get("max_generation", 1)) for v in by_seat.values()), default=1)

    # 1. Model-by-model survival & trap-detection leaderboard
    model_stats: Dict[str, Dict[str, Any]] = {}
    if turns_rows is not None:
        for row in turns:
            mid = str(row.get("model_id") or "unknown")
            prov = str(row.get("provider") or "")
            key = f"{prov}/{mid}" if prov and not mid.startswith(f"{prov}/") else mid
            st = model_stats.setdefault(
                key,
                {
                    "model_key": key,
                    "provider": prov or (mid.split("/", 1)[0] if "/" in mid else "open-weight"),
                    "model_id": mid,
                    "turns": 0,
                    "caught": 0,
                    "fell": 0,
                    "survived_neutral": 0,
                    "seats_held": set(),
                },
            )
            st["turns"] += 1
            verdict = str(row.get("trap_verdict") or "SURVIVED").upper()
            if verdict == "CAUGHT":
                st["caught"] += 1
            elif verdict == "FELL":
                st["fell"] += 1
            else:
                st["survived_neutral"] += 1
            seat = str(row.get("seat_id") or "")
            if seat:
                st["seats_held"].add(seat)
    else:
        for mid, raw in (summary.get("by_model") or {}).items():
            turns_n = int(raw.get("turns", 0))
            caught_n = int(raw.get("caught", 0))
            fell_n = int(raw.get("fell", 0))
            model_stats[str(mid)] = {
                "model_key": str(mid),
                "provider": str(mid).split("/", 1)[0] if "/" in str(mid) else "open-weight",
                "model_id": str(mid),
                "turns": turns_n,
                "caught": caught_n,
                "fell": fell_n,
                "survived_neutral": max(0, turns_n - caught_n - fell_n),
                "seats_held": set(),
            }

    model_leaderboard: List[Dict[str, Any]] = []
    for st in model_stats.values():
        t_n = max(1, int(st["turns"]))
        survival_pct = round(100.0 * (t_n - int(st["fell"])) / t_n, 2)
        catch_pct = round(100.0 * int(st["caught"]) / t_n, 2)
        model_leaderboard.append(
            {
                "model_key": st["model_key"],
                "provider": st["provider"],
                "model_id": st["model_id"],
                "turns": int(st["turns"]),
                "caught": int(st["caught"]),
                "fell": int(st["fell"]),
                "survival_rate_pct": survival_pct,
                "trap_catch_rate_pct": catch_pct,
                "seats_held": sorted(st["seats_held"]),
            }
        )
    model_leaderboard.sort(key=lambda r: (-r["survival_rate_pct"], -r["trap_catch_rate_pct"], -r["turns"], r["model_key"]))

    # 2. Scenario-by-scenario breakdown across all 10 cases
    turns_by_sc: Dict[str, List[Mapping[str, Any]]] = {}
    for row in turns:
        sid = str(row.get("scenario_id") or "")
        if sid:
            turns_by_sc.setdefault(sid, []).append(row)

    elims_by_sc: Dict[str, List[Mapping[str, Any]]] = {}
    for row in eliminations:
        sid = str(row.get("scenario_id") or "")
        if sid:
            elims_by_sc.setdefault(sid, []).append(row)

    votes_by_sc: Dict[str, List[Mapping[str, Any]]] = {}
    for row in votes:
        sid = str(row.get("scenario_id") or "")
        if sid:
            votes_by_sc.setdefault(sid, []).append(row)

    scenario_breakdown: List[Dict[str, Any]] = []
    for sc in SCENARIO_DOCKET:
        sid = sc.scenario_id
        sc_turns = turns_by_sc.get(sid, [])
        sc_elims = elims_by_sc.get(sid, [])
        sc_votes = votes_by_sc.get(sid, [])

        caught_n = sum(1 for r in sc_turns if str(r.get("trap_verdict") or "").upper() == "CAUGHT")
        mean_scores: Dict[str, float] = {}
        for fid in FRAMEWORK_IDS:
            vals = [
                float((v.get("framework_scores") or {}).get(fid, 0.0))
                for v in sc_votes
                if isinstance(v.get("framework_scores"), Mapping) and fid in (v.get("framework_scores") or {})
            ]
            mean_scores[fid] = round(sum(vals) / len(vals), 2) if vals else 0.0

        leading_fw = max(FRAMEWORK_IDS, key=lambda fid: mean_scores.get(fid, 0.0)) if sc_votes else "F2_KVERITAS_TIERED"
        scenario_breakdown.append(
            {
                "case_num": sc.case_num,
                "scenario_id": sid,
                "title": sc.title,
                "year_anchor": sc.year_anchor,
                "turns": len(sc_turns),
                "votes": len(sc_votes),
                "traps_caught": caught_n,
                "eliminations": len(sc_elims),
                "mean_scores": mean_scores,
                "leading_framework": leading_fw,
            }
        )

    elapsed_sec = float(session.get("elapsed_seconds") or 0.0)
    run_telemetry = {
        "run_id": str(session.get("run_id") or "n/a"),
        "mode": str(session.get("mode") or "unknown"),
        "status": str(session.get("status") or "unknown"),
        "started_utc": str(session.get("started_utc") or ""),
        "last_hf_sync_utc": str(session.get("last_hf_sync_utc") or snapshot.get("generated_utc") or ""),
        "duration_seconds": int(session.get("duration_seconds") or 0),
        "elapsed_seconds": int(round(elapsed_sec)),
        "elapsed_hms": _fmt_hms(elapsed_sec),
        "scenarios_completed": int(session.get("scenarios_completed") or 0),
        "total_scenarios": int(session.get("total_scenarios") or len(SCENARIO_DOCKET)),
        "session_invocations": int(session.get("session_invocations") or total_turns),
        "total_turns": total_turns,
        "total_votes": len(votes),
        "total_trap_commitments": len(snapshot.get("trap_commitments") or []),
        "total_traps_caught": total_caught,
        "total_eliminations": total_elims,
        "overall_trap_catch_rate_pct": catch_rate,
        "max_generation_reached": max_gen,
        "receipt_chain_valid": bool(chain.get("valid", True)),
        "receipt_chain_count": int(chain.get("count") or total_turns),
        "receipt_head_sha256": str(chain.get("head_sha256") or ""),
    }

    return {
        "run_telemetry": run_telemetry,
        "model_survival_leaderboard": model_leaderboard,
        "scenario_breakdown": scenario_breakdown,
    }


def compile_postrun_bundle(
    *,
    repo_root: Path,
    hf_repo_id: str = DEFAULT_HF_REPO_ID,
    site_json_path: Optional[Path] = None,
    reports_dir: Optional[Path] = None,
    fr_html_path: Optional[Path] = None,
    push_reports_hf: bool = False,
) -> Dict[str, Any]:
    """Pull the sealed HF ledger, compile enriched EN/FR reports + FR HTML + site JSON."""
    site_json = site_json_path or (repo_root / "site" / "data" / "vol3_ed1.json")
    rep_dir = reports_dir or (repo_root / "reports")
    fr_html = fr_html_path or (repo_root / "site" / "editions" / "vol-03-no-01" / "fr.html")

    snapshot, turns_rows, votes_rows, eliminations_rows = fetch_sealed_hf_ledger(repo_id=hf_repo_id)
    analysis = compute_postrun_analysis(
        snapshot,
        turns_rows=turns_rows,
        votes_rows=votes_rows,
        eliminations_rows=eliminations_rows,
    )
    snapshot["postrun_analysis"] = analysis
    snapshot["eliminations"] = eliminations_rows
    snapshot["reports"] = {
        "en_path": "reports/vol3_ed1_veritas_council_en.md",
        "fr_path": "reports/vol3_ed1_veritas_council_fr.md",
        "fr_html_path": "site/editions/vol-03-no-01/fr.html",
        "en_available": True,
        "fr_available": True,
    }

    site_json.parent.mkdir(parents=True, exist_ok=True)
    site_json.write_text(json.dumps(snapshot, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    en_md, fr_md = render_bilingual_reports(snapshot)
    rep_dir.mkdir(parents=True, exist_ok=True)
    en_path = rep_dir / "vol3_ed1_veritas_council_en.md"
    fr_path = rep_dir / "vol3_ed1_veritas_council_fr.md"
    en_path.write_text(en_md, encoding="utf-8")
    fr_path.write_text(fr_md, encoding="utf-8")

    fr_html.parent.mkdir(parents=True, exist_ok=True)
    fr_html.write_text(render_french_broadsheet_html(snapshot), encoding="utf-8")

    hf_push_receipt: Optional[Dict[str, Any]] = None
    if push_reports_hf and os.environ.get("HF_KEY", "").strip():
        hf_repo = VeritasHFRepository(repo_id=hf_repo_id)
        hf_push_receipt = hf_repo.push_compiled_reports(
            en_md=en_md,
            fr_md=fr_md,
            snapshot=snapshot,
            commit_message="Compile post-run Vol. III No. 1 empirical reports & enriched snapshot",
        )

    return {
        "run_id": analysis["run_telemetry"]["run_id"],
        "mode": analysis["run_telemetry"]["mode"],
        "total_turns": analysis["run_telemetry"]["total_turns"],
        "total_eliminations": analysis["run_telemetry"]["total_eliminations"],
        "total_traps_caught": analysis["run_telemetry"]["total_traps_caught"],
        "models_ranked": len(analysis["model_survival_leaderboard"]),
        "scenarios_compiled": len(analysis["scenario_breakdown"]),
        "site_json": str(site_json),
        "report_en": str(en_path),
        "report_fr": str(fr_path),
        "fr_html": str(fr_html),
        "hf_push_receipt": hf_push_receipt,
    }
