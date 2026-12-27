"""End-to-end builder wiring data loaders, synthesis, IJCAI-27 rendering, PDF compilation & site sync."""

from __future__ import annotations

from dataclasses import asdict
import json
from pathlib import Path
from typing import Any, Dict, Optional

from journal_compiler.domain.synthesis import synthesize_compendium
from journal_compiler.infrastructure.ijcai_kit import ensure_ijcai27_kit
from journal_compiler.infrastructure.latex_runner import LatexBuildResult, compile_ijcai_pdf
from journal_compiler.infrastructure.loaders import load_chronicle_sources
from journal_compiler.infrastructure.tex_renderer import render_generated_assets


def build_site_summary_json(
    metrics: Any,
    build_res: Optional[LatexBuildResult],
) -> Dict[str, Any]:
    """Build compact static JSON backing `site/supplements/ijcai-compendium.html`."""
    return {
        "schema_version": "ijcai27_compendium_v1",
        "generated_utc": metrics.generated_utc,
        "provenance_sha256": metrics.provenance_sha256,
        "format_kit": "IJCAI-27 Author's Kit (ijcai27.sty + named.bst)",
        "pdf_url": "chronicles_ijcai27_compendium.pdf",
        "pages": build_res.pages if build_res else 0,
        "page_size": build_res.page_size if build_res else "612 x 792 pts (letter)",
        "compile_ok": build_res.ok if build_res else None,
        "totals": {
            "total_publications": metrics.total_publications,
            "numbered_editions": metrics.numbered_editions,
            "companion_pages": metrics.companion_pages,
            "total_lean_theorems": metrics.total_lean_theorems,
            "total_lean_sorry": metrics.total_lean_sorry,
            "total_lean_axioms": metrics.total_lean_axioms,
        },
        "volumes": [asdict(v) for v in metrics.volume_rollups],
        "proof_suites": [asdict(p) for p in metrics.proof_suites],
        "highlights": {
            "vol1_ed10_pages": f"{metrics.ed10_pages}/{metrics.ed10_target_pages}",
            "vol1_ed10_words": metrics.ed10_words,
            "vol1_ed10_attested_pct": metrics.ed10_attested_pct,
            "vol2_ed3_msgdi": metrics.v2e3_msgdi_geo,
            "vol2_ed3_debt_usd_bn": metrics.v2e3_debt_usd_bn,
            "vol2_ed4_raroc_consensus_pct": metrics.v2e4_raroc_consensus_pct,
            "vol2_ed4_fraud_leak_pct": metrics.v2e4_fraud_leak_consensus_pct,
            "vol2_ed5_rationality_neuro": metrics.v2e5_rat_neuro,
            "vol2_ed5_rationality_single": metrics.v2e5_rat_single,
            "vol3_ed1_turns": metrics.v3e1_turns,
            "vol3_ed1_eliminations": metrics.v3e1_eliminations,
            "vol3_ed1_winner": metrics.v3e1_winner,
            "vol3_ed1_winner_score": metrics.v3e1_winner_score,
            "vol3_ed1_kendalls_w": metrics.v3e1_kendalls_w,
        },
    }


def build_compendium(
    repo_root: Path,
    *,
    paper_dir: Optional[Path] = None,
    compile_pdf: bool = True,
    sync_site: bool = True,
    allow_kit_download: bool = True,
) -> Dict[str, Any]:
    """Run the full automated IJCAI-27 compilation pipeline and return structured telemetry."""
    resolved_paper_dir = paper_dir or (repo_root / "reports" / "ijcai_compendium")
    raw_manifest, raw_data, proof_suites, prov_sha, gen_utc = load_chronicle_sources(repo_root)
    metrics = synthesize_compendium(
        raw_manifest=raw_manifest,
        raw_data=raw_data,
        proof_suites=proof_suites,
        provenance_sha256=prov_sha,
        generated_utc=gen_utc,
    )

    kit_status = ensure_ijcai27_kit(resolved_paper_dir, allow_download=allow_kit_download)
    written_files = render_generated_assets(metrics, resolved_paper_dir)

    build_res: Optional[LatexBuildResult] = None
    if compile_pdf and (resolved_paper_dir / "main.tex").is_file():
        publish_target = (repo_root / "site" / "supplements" / "chronicles_ijcai27_compendium.pdf") if sync_site else None
        build_res = compile_ijcai_pdf(resolved_paper_dir, publish_to=publish_target)

    if sync_site:
        site_json = repo_root / "site" / "data" / "ijcai_compendium.json"
        site_json.parent.mkdir(parents=True, exist_ok=True)
        payload = build_site_summary_json(metrics, build_res)
        if site_json.is_file():
            try:
                existing = json.loads(site_json.read_text(encoding="utf-8"))
                for key in ("papers", "papers_count", "papers_updated_utc", "papers_provenance_sha256", "complete_journal"):
                    if key in existing and key not in payload:
                        payload[key] = existing[key]
            except (OSError, json.JSONDecodeError):
                pass
        site_json.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    return {
        "provenance_sha256": prov_sha,
        "generated_utc": gen_utc,
        "numbered_editions": metrics.numbered_editions,
        "companion_pages": metrics.companion_pages,
        "total_lean_theorems": metrics.total_lean_theorems,
        "kit_status": kit_status,
        "generated_file_count": len(written_files),
        "pdf_compiled": bool(build_res and build_res.ok),
        "pdf_pages": build_res.pages if build_res else 0,
        "pdf_page_size": build_res.page_size if build_res else "",
        "undefined_refs": build_res.undefined_refs if build_res else [],
        "undefined_citations": build_res.undefined_citations if build_res else [],
        "pdf_path": str(build_res.pdf_path) if build_res else "",
        "log_tail": (build_res.log_tail if (build_res and not build_res.ok) else ""),
    }
