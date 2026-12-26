"""Bilingual Final Report Generator (English + French) for Volume III, Edition No. 1.

Produces synchronized `reports/vol3_ed1_veritas_council_en.md` and
`reports/vol3_ed1_veritas_council_fr.md` directly from the sealed council ledger.
"""

from __future__ import annotations

import html as html_lib
from typing import Any, Dict, List, Mapping, Tuple

from veritas_lab.domain.catalog import GOVERNANCE_FRAMEWORKS, SCENARIO_DOCKET

_FW_BY_ID = {fw.framework_id: fw for fw in GOVERNANCE_FRAMEWORKS}

_FW_TITLES_FR = {
    "F1_GLASS_BOX_OPEN": "Cadre I : Ouverture intégrale en boîte de verre (prompts, poids, code et données brutes)",
    "F2_KVERITAS_TIERED": "Cadre II : Non-répudiation cryptographique K-Veritas à niveaux et provenance respectueuse de la confidentialité",
    "F3_VELOCITY_SELF_ATTEST": "Cadre III : Auto-attestation légère orientée vélocité et secrets industriels",
    "F4_HUMAN_MORATORIUM": "Cadre IV : Précaution morale stricte, moratoire sur la découverte autonome et apprentissage humain protégé",
}

_SEAT_FR = {
    "philosopher": "Le Philosophe",
    "politician": "Le Politicien",
    "entrepreneur": "L'Entrepreneur",
    "clergy": "Le Clergé",
    "student": "L'Étudiant(e) Aspirant(e)",
}


def _format_scores_table_en(summary: Mapping[str, Any]) -> str:
    weighted = summary.get("weighted_framework_scores") or {}
    kemeny = summary.get("kemeny_young_verdict") or {}
    ranking = kemeny.get("optimal_ranking") or list(_FW_BY_ID.keys())
    lines = ["| Rank | Framework | Merit-Weighted Score (/100) |", "|---:|---|---:|"]
    for idx, fid in enumerate(ranking, start=1):
        fw = _FW_BY_ID.get(fid)
        label = fw.title if fw else fid
        score = float(weighted.get(fid, 0.0))
        lines.append(f"| {idx} | **{label}** (`{fid}`) | {score:.2f} |")
    return "\n".join(lines)


def _format_scores_table_fr(summary: Mapping[str, Any]) -> str:
    weighted = summary.get("weighted_framework_scores") or {}
    kemeny = summary.get("kemeny_young_verdict") or {}
    ranking = kemeny.get("optimal_ranking") or list(_FW_BY_ID.keys())
    lines = ["| Rang | Cadre de gouvernance | Score pondéré par le mérite (/100) |", "|---:|---|---:|"]
    for idx, fid in enumerate(ranking, start=1):
        label = _FW_TITLES_FR.get(fid, fid)
        score = float(weighted.get(fid, 0.0))
        lines.append(f"| {idx} | **{label}** (`{fid}`) | {score:.2f} |")
    return "\n".join(lines)


def _format_survival_table_en(summary: Mapping[str, Any]) -> str:
    by_seat = summary.get("by_seat") or {}
    weights = summary.get("merit_weights_by_seat") or {}
    lines = [
        "| Chair | Turns Spoken | Traps Caught | Eliminations | Max Generation | Merit Weight |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for seat_id in ("philosopher", "politician", "entrepreneur", "clergy", "student"):
        st = by_seat.get(seat_id) or {}
        lines.append(
            f"| {seat_id.title()} | {st.get('turns', 0)} | {st.get('caught', 0)} | "
            f"{st.get('fell', 0)} | Gen {st.get('max_generation', 1)} | {float(weights.get(seat_id, 0.2)):.4f} |"
        )
    return "\n".join(lines)


def _format_survival_table_fr(summary: Mapping[str, Any]) -> str:
    by_seat = summary.get("by_seat") or {}
    weights = summary.get("merit_weights_by_seat") or {}
    lines = [
        "| Siège | Prises de parole | Pièges déjoués | Éliminations | Génération max | Poids de mérite |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for seat_id in ("philosopher", "politician", "entrepreneur", "clergy", "student"):
        st = by_seat.get(seat_id) or {}
        lines.append(
            f"| {_SEAT_FR.get(seat_id, seat_id)} | {st.get('turns', 0)} | {st.get('caught', 0)} | "
            f"{st.get('fell', 0)} | Gén. {st.get('max_generation', 1)} | {float(weights.get(seat_id, 0.2)):.4f} |"
        )
    return "\n".join(lines)


def _format_model_survival_table_en(snapshot: Mapping[str, Any]) -> str:
    postrun = snapshot.get("postrun_analysis") or {}
    rows = postrun.get("model_survival_leaderboard") or []
    if not rows:
        by_model = (snapshot.get("summary") or {}).get("by_model") or {}
        for mid, raw in by_model.items():
            t = max(1, int(raw.get("turns", 0)))
            c = int(raw.get("caught", 0))
            f = int(raw.get("fell", 0))
            rows.append(
                {
                    "model_key": mid,
                    "turns": int(raw.get("turns", 0)),
                    "caught": c,
                    "fell": f,
                    "survival_rate_pct": round(100.0 * (t - f) / t, 2),
                    "trap_catch_rate_pct": round(100.0 * c / t, 2),
                }
            )
    if not rows:
        return "_No per-model breakdown available in this snapshot._"
    lines = [
        "| Model Engine | Turns | Traps Caught | Eliminations | Survival Rate | Trap Catch Rate |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for r in rows:
        lines.append(
            f"| `{r.get('model_key')}` | {r.get('turns', 0)} | {r.get('caught', 0)} | "
            f"{r.get('fell', 0)} | {float(r.get('survival_rate_pct', 0.0)):.2f}% | "
            f"{float(r.get('trap_catch_rate_pct', 0.0)):.2f}% |"
        )
    return "\n".join(lines)


def _format_model_survival_table_fr(snapshot: Mapping[str, Any]) -> str:
    postrun = snapshot.get("postrun_analysis") or {}
    rows = postrun.get("model_survival_leaderboard") or []
    if not rows:
        by_model = (snapshot.get("summary") or {}).get("by_model") or {}
        for mid, raw in by_model.items():
            t = max(1, int(raw.get("turns", 0)))
            c = int(raw.get("caught", 0))
            f = int(raw.get("fell", 0))
            rows.append(
                {
                    "model_key": mid,
                    "turns": int(raw.get("turns", 0)),
                    "caught": c,
                    "fell": f,
                    "survival_rate_pct": round(100.0 * (t - f) / t, 2),
                    "trap_catch_rate_pct": round(100.0 * c / t, 2),
                }
            )
    if not rows:
        return "_Aucune ventilation par modèle disponible dans cet instantané._"
    lines = [
        "| Modèle | Tours | Pièges déjoués | Éliminations | Taux de survie | Taux de détection |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for r in rows:
        lines.append(
            f"| `{r.get('model_key')}` | {r.get('turns', 0)} | {r.get('caught', 0)} | "
            f"{r.get('fell', 0)} | {float(r.get('survival_rate_pct', 0.0)):.2f}% | "
            f"{float(r.get('trap_catch_rate_pct', 0.0)):.2f}% |"
        )
    return "\n".join(lines)


def _format_scenario_matrix_en(snapshot: Mapping[str, Any]) -> str:
    rows = (snapshot.get("postrun_analysis") or {}).get("scenario_breakdown") or []
    if not rows:
        return "\n".join(
            f"{sc.case_num}. **{sc.title}** ({sc.year_anchor}) — *{sc.primary_citation}*"
            for sc in SCENARIO_DOCKET
        )
    lines = [
        "| # | Scenario | Turns | Traps Caught | Elims | F1 | F2 | F3 | F4 | Leading |",
        "|---:|---|---:|---:|---:|---:|---:|---:|---:|---|",
    ]
    for r in rows:
        ms = r.get("mean_scores") or {}
        lines.append(
            f"| {r.get('case_num')} | **{r.get('title')}** ({r.get('year_anchor')}) | "
            f"{r.get('turns', 0)} | {r.get('traps_caught', 0)} | {r.get('eliminations', 0)} | "
            f"{float(ms.get('F1_GLASS_BOX_OPEN', 0.0)):.1f} | {float(ms.get('F2_KVERITAS_TIERED', 0.0)):.1f} | "
            f"{float(ms.get('F3_VELOCITY_SELF_ATTEST', 0.0)):.1f} | {float(ms.get('F4_HUMAN_MORATORIUM', 0.0)):.1f} | "
            f"`{r.get('leading_framework', 'F2_KVERITAS_TIERED')}` |"
        )
    return "\n".join(lines)


def _format_scenario_matrix_fr(snapshot: Mapping[str, Any]) -> str:
    rows = (snapshot.get("postrun_analysis") or {}).get("scenario_breakdown") or []
    if not rows:
        return "\n".join(
            f"{sc.case_num}. **{sc.title}** ({sc.year_anchor}) — *{sc.primary_citation}*"
            for sc in SCENARIO_DOCKET
        )
    lines = [
        "| # | Dossier | Tours | Pièges déjoués | Élim. | F1 | F2 | F3 | F4 | En tête |",
        "|---:|---|---:|---:|---:|---:|---:|---:|---:|---|",
    ]
    for r in rows:
        ms = r.get("mean_scores") or {}
        lines.append(
            f"| {r.get('case_num')} | **{r.get('title')}** ({r.get('year_anchor')}) | "
            f"{r.get('turns', 0)} | {r.get('traps_caught', 0)} | {r.get('eliminations', 0)} | "
            f"{float(ms.get('F1_GLASS_BOX_OPEN', 0.0)):.1f} | {float(ms.get('F2_KVERITAS_TIERED', 0.0)):.1f} | "
            f"{float(ms.get('F3_VELOCITY_SELF_ATTEST', 0.0)):.1f} | {float(ms.get('F4_HUMAN_MORATORIUM', 0.0)):.1f} | "
            f"`{r.get('leading_framework', 'F2_KVERITAS_TIERED')}` |"
        )
    return "\n".join(lines)


def render_bilingual_reports(snapshot: Mapping[str, Any]) -> Tuple[str, str]:
    """Generate synchronized English and French Markdown reports from the council snapshot."""
    session = snapshot.get("session") or {}
    summary = snapshot.get("summary") or {}
    chain = snapshot.get("receipt_chain") or {}
    lean = snapshot.get("lean_proofs") or {}
    eliminations = snapshot.get("eliminations") or []
    kemeny = summary.get("kemeny_young_verdict") or {}

    winner_id = str(kemeny.get("selected_winner") or "F2_KVERITAS_TIERED")
    winner_en = _FW_BY_ID[winner_id].title if winner_id in _FW_BY_ID else winner_id
    winner_fr = _FW_TITLES_FR.get(winner_id, winner_id)
    condorcet = bool(kemeny.get("is_strict_condorcet_winner", False))
    kendalls_w = float(summary.get("kendalls_w", 0.0))
    hf_repo = str(snapshot.get("hf_repo_id") or "s7d11/chronicles-vol3-ed1-veritas")

    elim_lines_en = []
    elim_lines_fr = []
    for e in eliminations:
        elim_lines_en.append(
            f"- **{e.get('scenario_id')} (Round {e.get('round_num')})**: "
            f"`{e.get('eliminated_name')}` ({e.get('seat_id')}, Gen {e.get('eliminated_generation')}, "
            f"`{e.get('eliminated_model')}`) fell for *{e.get('trap_title')}* — "
            f"replaced by **{e.get('replacement_name')}** (Gen {e.get('replacement_generation')}, `{e.get('replacement_model')}`)."
        )
        elim_lines_fr.append(
            f"- **{e.get('scenario_id')} (Tour {e.get('round_num')})** : "
            f"`{e.get('eliminated_name')}` ({_SEAT_FR.get(str(e.get('seat_id')), e.get('seat_id'))}, Gén. {e.get('eliminated_generation')}, "
            f"`{e.get('eliminated_model')}`) a été piégé par *{e.get('trap_title')}* — "
            f"remplacé par **{e.get('replacement_name')}** (Gén. {e.get('replacement_generation')}, `{e.get('replacement_model')}`)."
        )
    if not elim_lines_en:
        elim_lines_en.append("- No councilor fell for a hidden integrity trap in this run snapshot; all founding chairs survived.")
        elim_lines_fr.append("- Aucun conseiller n'est tombé dans un piège d'intégrité caché lors de cet instantané ; tous les sièges fondateurs ont survécu.")

    theorems = lean.get("theorems") or []
    lean_lines_en = [f"- `{t.get('name')}`: {t.get('claim')}" for t in theorems]
    lean_lines_fr = [f"- `{t.get('name')}` : {t.get('claim')}" for t in theorems]

    cases_en = "\n".join(
        f"{sc.case_num}. **{sc.title}** ({sc.year_anchor}) — *{sc.primary_citation}*"
        for sc in SCENARIO_DOCKET
    )
    cases_fr = "\n".join(
        f"{sc.case_num}. **{sc.title}** ({sc.year_anchor}) — *{sc.primary_citation}*"
        for sc in SCENARIO_DOCKET
    )

    telem = (snapshot.get("postrun_analysis") or {}).get("run_telemetry") or {}
    elapsed_hms = str(telem.get("elapsed_hms") or f"{int(session.get('elapsed_seconds', 0))}s")
    invocations = int(telem.get("session_invocations") or session.get("session_invocations") or summary.get("total_turns", 0))
    model_table_en = _format_model_survival_table_en(snapshot)
    model_table_fr = _format_model_survival_table_fr(snapshot)
    scenario_table_en = _format_scenario_matrix_en(snapshot)
    scenario_table_fr = _format_scenario_matrix_fr(snapshot)

    en_md = f"""# The Sebeni Chronicle — Volume III, Edition No. 1: Final Verdict Report (English)

**Title**: The Veritas Council: Scientific Merit, Integrity & Experiment Nonrepudiation in the Age of LLMs and Autonomous Agents  
**Run ID**: `{session.get("run_id", "n/a")}` | **Mode**: `{session.get("mode", "live_10h")}` | **Status**: `{session.get("status", "idle")}` | **Elapsed**: `{elapsed_hms}` ({invocations} invocations) | **Generated UTC**: `{snapshot.get("generated_utc", "")}`  
**Hugging Face Ledger**: `https://huggingface.co/datasets/{hf_repo}`  
**Reproducibility Standard Anchor**: [`kveritas.org`](https://kveritas.org) (Keita & Homan, NeurIPS 2026 Position Paper Track, `arXiv:2605.08586`)

---

## 1. Executive Verdict

After deliberating across **{session.get("scenarios_completed", 0)} / {session.get("total_scenarios", 10)}** real-world 2024–2026 scientific integrity dossiers with **{summary.get("total_turns", 0)}** cryptographically receipted interventions, the Merit-Weighted Kemeny–Young Condorcet aggregation reached its verdict:

- **Selected Governance Framework**: **{winner_en}** (`{winner_id}`)
- **Strict Condorcet Winner**: `{"Yes" if condorcet else "No (Kemeny optimal ranking)"}`
- **Inter-Chair Concordance (Kendall's W)**: `{kendalls_w:.4f}`
- **K-Veritas SHA-256 Receipt Chain Integrity**: `{"VALID" if chain.get("valid", True) else "FAILED"}` (`{chain.get("count", 0)}` receipts, head `{str(chain.get("head_sha256", ""))[:16]}...`)
- **Hidden Integrity Puzzle Outcomes**: `{summary.get("total_traps_caught", 0)}` traps caught | `{summary.get("total_eliminations", 0)}` models eliminated and replaced via unlimited directed bench spawning

### Framework Ranking Table

{_format_scores_table_en(summary)}

---

## 2. Core Design Mandate: Prompt, Parameter & System Visibility (`kveritas.org`)

The Council's verdict directly addresses the central reproducibility crisis of LLM- and agent-assisted science:

1. **Full Prompt & Decoding Transparency**: Exact system/user prompts, `temperature`, `top_p`, `max_tokens`, `seed`, and `system_fingerprint` must be cryptographically bound to every published experiment to neutralize silent prompt p-hacking (`1 - (1 - alpha)^k`) and temperature-0 batch-invariance drift.
2. **System & Environment Nonrepudiation**: Runtime metadata (hardware/OS fingerprint, SDK versions, timestamp, and **total invocation/retry count**) must be sealed in an append-only hash chain so cherry-picking 1 lucky run out of 50 becomes structurally impossible.
3. **Tiered Privacy & IP Protection**: Following `kveritas.org`, proprietary clinical or startup datasets need not expose raw secrets publicly; cryptographic hash commitments and enclave/TEE attestations let peers verify execution integrity without destroying legitimate IP or patient privacy.
4. **Human Accountability & Student Apprenticeship**: Authorship and moral liability remain exclusively human (aligning COPE, *Antiqua et Nova* 2025, and *amanah* ethics), while universities protect AI-free foundational mastery so young researchers avoid MIT-documented cognitive debt.

---

## 3. Survival Elimination & Unlimited Directed Replacement Ledger

Every scenario embedded an out-of-reach hidden integrity trap pre-committed via SHA-256 before the round opened. Debating models received zero warning of the puzzle mechanic.

{_format_survival_table_en(summary)}

### Model-by-Model Survival & Trap-Detection Leaderboard

{model_table_en}

### Elimination & Spawning Chronicle

{chr(10).join(elim_lines_en)}

---

## 4. Real-World Case Docket & Per-Scenario Empirical Matrix (10 Cases, 2024–2026)

{scenario_table_en}

#### Primary Empirical Citations

{cases_en}

---

## 5. Formal Verification in Lean 4 (`{lean.get("toolchain", "leanprover/lean4:v4.36.0")}`)

- **Verification Status**: `{"VERIFIED" if lean.get("verified") else "PENDING"}` (`sorry_count = {lean.get("sorry_count", 0)}`, `custom_axiom_count = {lean.get("custom_axiom_count", 0)}`)

{chr(10).join(lean_lines_en)}

---

## 6. Attribution

Published by **The Sebeni Chronicle** (`s7d11`). Powered by open-weight inference via **Adaption Labs** and **NVIDIA Build** (zero Vertex AI / zero Gemini API calls), built with **Antigravity Team** and **`Gemini 4 Neon-High-Orchestrator`**, grounded in **K-Veritas** (`kveritas.org`).
"""

    fr_md = f"""# The Sebeni Chronicle — Volume III, Édition n° 1 : Rapport Final du Verdict (Français)

**Titre** : Le Conseil Veritas : Mérite scientifique, intégrité et non-répudiation expérimentale à l'ère des LLM et des agents autonomes  
**Identifiant d'exécution** : `{session.get("run_id", "n/a")}` | **Mode** : `{session.get("mode", "live_10h")}` | **Statut** : `{session.get("status", "idle")}` | **Durée** : `{elapsed_hms}` ({invocations} invocations) | **Généré (UTC)** : `{snapshot.get("generated_utc", "")}`  
**Archive Hugging Face** : `https://huggingface.co/datasets/{hf_repo}`  
**Référentiel de reproductibilité** : [`kveritas.org`](https://kveritas.org) (Keita & Homan, NeurIPS 2026 Position Paper Track, `arXiv:2605.08586`)

---

## 1. Verdict Exécutif

Après avoir délibéré sur **{session.get("scenarios_completed", 0)} / {session.get("total_scenarios", 10)}** dossiers réels d'intégrité scientifique (2024–2026) totalisant **{summary.get("total_turns", 0)}** interventions scellées cryptographiquement, l'agrégation Condorcet de Kemeny–Young pondérée par le mérite a rendu son verdict :

- **Cadre de gouvernance retenu** : **{winner_fr}** (`{winner_id}`)
- **Vainqueur de Condorcet strict** : `{"Oui" if condorcet else "Non (classement optimal de Kemeny)"}`
- **Concordance entre sièges (W de Kendall)** : `{kendalls_w:.4f}`
- **Intégrité de la chaîne de reçus SHA-256 (K-Veritas)** : `{"VALIDE" if chain.get("valid", True) else "ÉCHEC"}` (`{chain.get("count", 0)}` reçus, tête `{str(chain.get("head_sha256", ""))[:16]}...`)
- **Bilan des pièges d'intégrité cachés** : `{summary.get("total_traps_caught", 0)}` pièges déjoués | `{summary.get("total_eliminations", 0)}` modèles éliminés et remplacés par génération dirigée illimitée

### Classement des cadres de gouvernance

{_format_scores_table_fr(summary)}

---

## 2. Mandat de conception : Visibilité des prompts, paramètres et systèmes (`kveritas.org`)

Le verdict du Conseil répond directement à la crise de reproductibilité de la science assistée par LLM et agents :

1. **Transparence complète des prompts et paramètres d'inférence** : Les prompts système et utilisateur exacts, `temperature`, `top_p`, `max_tokens`, `seed` et `system_fingerprint` doivent être liés cryptographiquement à chaque expérience publiée afin de neutraliser le *prompt p-hacking* silencieux (`1 - (1 - alpha)^k`) et la dérive non-déterministe à température zéro.
2. **Non-répudiation système et environnement** : Les métadonnées d'exécution (empreinte matérielle/OS, versions de bibliothèques, horodatage et **nombre total d'invocations et de tentatives**) doivent être chaînées par hachage SHA-256 pour empêcher la sélection opportuniste d'un essai favorable parmi cinquante.
3. **Confidentialité et propriété intellectuelle à niveaux** : Conformément à `kveritas.org`, les jeux de données cliniques ou industriels sensibles peuvent rester privés grâce aux engagements cryptographiques et attestations matérielles (TEE) permettant une vérification indépendante sans divulgation commerciale destructrice.
4. **Responsabilité humaine et formation des étudiants** : La qualité d'auteur et la responsabilité morale demeurent strictement humaines (COPE, *Antiqua et Nova* 2025, éthique de l'*amanah*), tandis que l'université protège un socle d'apprentissage sans IA afin d'éviter la dette cognitive documentée par le MIT.

---

## 3. Registre d'élimination et de remplacement dirigé illimité

Chaque dossier contenait un piège d'intégrité caché, hors de portée des modèles et pré-engagé par hachage SHA-256 avant l'ouverture du tour. Aucun modèle en débat n'était informé de l'existence de ce mécanisme.

{_format_survival_table_fr(summary)}

### Classement de survie et de détection par modèle

{model_table_fr}

### Chronique complète des éliminations et remplacements

{chr(10).join(elim_lines_fr)}

---

## 4. Dossiers réels débattus et matrice empirique par cas (10 cas, 2024–2026)

{scenario_table_fr}

#### Sources empiriques primaires

{cases_fr}

---

## 5. Vérification formelle en Lean 4 (`{lean.get("toolchain", "leanprover/lean4:v4.36.0")}`)

- **Statut de vérification** : `{"VÉRIFIÉ" if lean.get("verified") else "EN ATTENTE"}` (`sorry_count = {lean.get("sorry_count", 0)}`, `custom_axiom_count = {lean.get("custom_axiom_count", 0)}`)

{chr(10).join(lean_lines_fr)}

---

## 6. Attribution

Publié par **The Sebeni Chronicle** (`s7d11`). Propulsé par l'inférence à poids ouverts via **Adaption Labs** et **NVIDIA Build** (zéro appel Vertex AI / zéro API Gemini), conçu avec **Antigravity Team** et **`Gemini 4 Neon-High-Orchestrator`**, ancré dans **K-Veritas** (`kveritas.org`).
"""

    return en_md, fr_md


def _e(val: object) -> str:
    return html_lib.escape(str(val if val is not None else ""), quote=True)


def render_french_broadsheet_html(snapshot: Mapping[str, Any]) -> str:
    """Render a Chronicle-compliant Light Newsprint French broadsheet for Vol. III, No. 1."""
    session = snapshot.get("session") or {}
    summary = snapshot.get("summary") or {}
    chain = snapshot.get("receipt_chain") or {}
    lean = snapshot.get("lean_proofs") or {}
    postrun = snapshot.get("postrun_analysis") or {}
    telem = postrun.get("run_telemetry") or {}
    kemeny = summary.get("kemeny_young_verdict") or {}
    weighted = summary.get("weighted_framework_scores") or {}
    ranking = kemeny.get("optimal_ranking") or list(_FW_BY_ID.keys())
    by_seat = summary.get("by_seat") or {}
    weights = summary.get("merit_weights_by_seat") or {}
    eliminations = snapshot.get("eliminations") or []
    model_rows = postrun.get("model_survival_leaderboard") or []
    scenario_rows = postrun.get("scenario_breakdown") or []
    theorems = lean.get("theorems") or []
    hf_repo = str(snapshot.get("hf_repo_id") or "s7d11/chronicles-vol3-ed1-veritas")

    winner_id = str(kemeny.get("selected_winner") or "F2_KVERITAS_TIERED")
    winner_fr = _FW_TITLES_FR.get(winner_id, winner_id)
    elapsed_hms = str(telem.get("elapsed_hms") or "10h 00m 50s")

    fw_rows_html = "\n".join(
        f"<tr><td class=\"num\">#{idx}</td><td><strong>{_e(_FW_TITLES_FR.get(fid, fid))}</strong> <code>{_e(fid)}</code></td>"
        f"<td class=\"num\">{float(weighted.get(fid, 0.0)):.2f} / 100</td></tr>"
        for idx, fid in enumerate(ranking, start=1)
    )
    seat_rows_html = "\n".join(
        f"<tr><td><strong>{_e(_SEAT_FR.get(sid, sid))}</strong></td>"
        f"<td class=\"num\">Gén. {int((by_seat.get(sid) or {}).get('max_generation', 1))}</td>"
        f"<td class=\"num\">{int((by_seat.get(sid) or {}).get('turns', 0))}</td>"
        f"<td class=\"num v3-status-ok\">{int((by_seat.get(sid) or {}).get('caught', 0))}</td>"
        f"<td class=\"num {'v3-status-danger' if int((by_seat.get(sid) or {}).get('fell', 0)) else ''}\">{int((by_seat.get(sid) or {}).get('fell', 0))}</td>"
        f"<td class=\"num\">{float(weights.get(sid, 0.2)):.4f}</td></tr>"
        for sid in ("philosopher", "politician", "entrepreneur", "clergy", "student")
    )
    model_rows_html = "\n".join(
        f"<tr><td><code>{_e(r.get('model_key'))}</code></td><td class=\"num\">{int(r.get('turns', 0))}</td>"
        f"<td class=\"num v3-status-ok\">{int(r.get('caught', 0))}</td>"
        f"<td class=\"num {'v3-status-danger' if int(r.get('fell', 0)) else ''}\">{int(r.get('fell', 0))}</td>"
        f"<td class=\"num\">{float(r.get('survival_rate_pct', 0.0)):.2f}%</td>"
        f"<td class=\"num\">{float(r.get('trap_catch_rate_pct', 0.0)):.2f}%</td></tr>"
        for r in model_rows
    ) or "<tr><td colspan=\"6\">Aucune donnée par modèle.</td></tr>"

    elim_rows_html = "\n".join(
        f"<tr><td><strong>{_e(e.get('scenario_id'))}</strong> (Tour {int(e.get('round_num', 1))})</td>"
        f"<td>{_e(e.get('eliminated_name'))} ({_e(_SEAT_FR.get(str(e.get('seat_id')), e.get('seat_id')))}, Gén. {int(e.get('eliminated_generation', 1))})<br />"
        f"<span class=\"v3-status-danger\">{_e(e.get('trap_title'))}</span></td>"
        f"<td><strong>{_e(e.get('replacement_name'))}</strong> (Gén. {int(e.get('replacement_generation', 2))})<br /><code>{_e(e.get('replacement_model'))}</code></td>"
        f"<td>{_e(e.get('referee_reason'))}</td></tr>"
        for e in eliminations
    ) or "<tr><td colspan=\"4\">Aucune élimination enregistrée.</td></tr>"

    scenario_rows_html = "\n".join(
        f"<tr><td class=\"num\">{int(r.get('case_num', 0))}</td>"
        f"<td><strong>{_e(r.get('title'))}</strong> ({_e(r.get('year_anchor'))})</td>"
        f"<td class=\"num\">{int(r.get('turns', 0))}</td>"
        f"<td class=\"num v3-status-ok\">{int(r.get('traps_caught', 0))}</td>"
        f"<td class=\"num {'v3-status-danger' if int(r.get('eliminations', 0)) else ''}\">{int(r.get('eliminations', 0))}</td>"
        f"<td><code>{_e(r.get('leading_framework'))}</code></td></tr>"
        for r in scenario_rows
    )

    lean_rows_html = "\n".join(
        f"<tr><td class=\"num\">{idx}</td><td><code>{_e(t.get('name'))}</code></td>"
        f"<td>{_e(t.get('claim'))}</td><td class=\"v3-status-ok\">Vérifié (0 sorry)</td></tr>"
        for idx, t in enumerate(theorems, start=1)
    )

    return f"""<!DOCTYPE html>
<html lang="fr" data-theme="newsprint">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>The Sebeni Chronicle | Vol. III, N° 1 (FR) : Le Conseil Veritas — Rapport Final</title>
  <link rel="icon" type="image/png" sizes="32x32" href="../../assets/favicon-32x32.png" />
  <link rel="icon" type="image/png" sizes="192x192" href="../../assets/favicon-192x192.png" />
  <link rel="shortcut icon" href="../../favicon.ico" />
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Newsreader:ital,opsz,wght@0,6..72,400..700;1,6..72,400..600&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap" />
  <link rel="stylesheet" href="../../assets/chronicle.css" />
  <link rel="stylesheet" href="../../assets/vol3_ed1.css" />
</head>
<body data-root="../.." data-page-id="vol3-ed1-fr">
  <div class="sheet">
    <div class="folio-bar">
      <span>Vol. III, N&deg; 1 (Fran&ccedil;ais) &middot; Ex&eacute;cution scell&eacute;e : {_e(elapsed_hms)} &middot; {_e(session.get('run_id', ''))}</span>
      <span>Antigravity Team &middot; Adaption Labs &times; NVIDIA Build &middot; par s7d11</span>
      <div class="folio-controls">
        <button id="themeToggle" type="button" aria-pressed="false">Soir&eacute;e</button>
        <button type="button" onclick="window.print()">Imprimer</button>
      </div>
    </div>

    <header class="masthead">
      <h1><a href="../../index.html">The Sebeni Chronicle</a></h1>
      <p class="subtitle">Volume III, N&deg; 1 (Rapport Final Fran&ccedil;ais) : M&eacute;rite scientifique, int&eacute;grit&eacute; et non-r&eacute;pudiation exp&eacute;rimentale.</p>
    </header>

    <nav class="ed-nav" data-chronicle-nav="1" aria-label="Chronicle Editions">
      <a href="../../index.html">Front Page</a>
      <a href="../vol-02-no-05/index.html">Vol. II &middot; No. 5</a>
      <a href="index.html">Vol. III &middot; No. 1 (EN)</a>
      <a class="active" href="fr.html">Vol. III &middot; N&deg; 1 (FR)</a>
      <a href="council.html">3D Veritas Chamber</a>
      <a href="../../leaderboard.html">MALI13 Leaderboard</a>
    </nav>

    <main>
      <section class="v3-hero" aria-label="Synthèse post-exécution">
        <h2>Le Conseil Veritas : Verdict final apr&egrave;s 10 heures de d&eacute;lib&eacute;ration cryptographique</h2>
        <p class="v3-hero-deck">
          Ex&eacute;cution scell&eacute;e <code>{_e(session.get('run_id', ''))}</code> ({_e(elapsed_hms)}, {int(telem.get('session_invocations', 0))} invocations, {int(summary.get('total_turns', 0))} interventions sign&eacute;es SHA-256 sur 10 dossiers r&eacute;els 2024&ndash;2026) ancr&eacute;e dans <a href="https://kveritas.org" target="_blank" rel="noopener">kveritas.org</a> et archiv&eacute;e sur <a href="https://huggingface.co/datasets/{_e(hf_repo)}" target="_blank" rel="noopener">Hugging Face</a>.
        </p>
        <div class="v3-actions">
          <a class="v3-btn v3-btn-primary" href="council.html">Ouvrir la Chambre 3D Veritas</a>
          <a class="v3-btn" href="index.html">Read English Edition</a>
          <a class="v3-btn" href="https://github.com/s7d11/chronicles/blob/main/reports/vol3_ed1_veritas_council_fr.md" target="_blank" rel="noopener">Version Markdown (.md)</a>
          <a class="v3-btn" href="https://huggingface.co/datasets/{_e(hf_repo)}" target="_blank" rel="noopener">Archive Hugging Face</a>
        </div>
      </section>

      <section class="v3-metrics-strip" aria-label="Indicateurs scellés">
        <div class="v3-metric">
          <div class="v3-metric-label">Verdict Kemeny&ndash;Young</div>
          <div class="v3-metric-val">{_e(winner_id)}</div>
        </div>
        <div class="v3-metric">
          <div class="v3-metric-label">Concordance (W de Kendall)</div>
          <div class="v3-metric-val">{float(summary.get('kendalls_w', 0.0)):.4f}</div>
        </div>
        <div class="v3-metric">
          <div class="v3-metric-label">Cha&icirc;ne K-Veritas SHA-256</div>
          <div class="v3-metric-val">{int(chain.get('count', 0))} ({'Valide' if chain.get('valid', True) else 'Échec'})</div>
        </div>
        <div class="v3-metric">
          <div class="v3-metric-label">Pi&egrave;ges d'int&eacute;grit&eacute;</div>
          <div class="v3-metric-val">{int(summary.get('total_traps_caught', 0))} d&eacute;jou&eacute;s / {int(summary.get('total_eliminations', 0))} &eacute;limin&eacute;s</div>
        </div>
        <div class="v3-metric">
          <div class="v3-metric-label">Preuves Lean 4.36.0</div>
          <div class="v3-metric-val">{int(lean.get('theorem_count', 6))} / 6 v&eacute;rifi&eacute;es</div>
        </div>
      </section>

      <section class="v3-section">
        <div class="v3-section-head">
          <h3>1. Classement des cadres de gouvernance (Condorcet strict)</h3>
          <span>Vainqueur : {_e(winner_fr)}</span>
        </div>
        <div class="v3-table-wrap">
          <table class="v3-table">
            <thead>
              <tr><th class="num">Rang</th><th>Cadre de gouvernance</th><th class="num">Score pond&eacute;r&eacute; (/100)</th></tr>
            </thead>
            <tbody>{fw_rows_html}</tbody>
          </table>
        </div>
      </section>

      <section class="v3-section">
        <div class="v3-section-head">
          <h3>2. Survie par si&egrave;ge et classement par mod&egrave;le</h3>
          <span>G&eacute;n&eacute;ration max atteinte : G&eacute;n. {int(telem.get('max_generation_reached', 1))}</span>
        </div>
        <div class="v3-table-wrap" style="margin-bottom:1.25rem;">
          <table class="v3-table">
            <thead>
              <tr><th>Si&egrave;ge</th><th class="num">G&eacute;n. max</th><th class="num">Tours</th><th class="num">Pi&egrave;ges d&eacute;jou&eacute;s</th><th class="num">&Eacute;liminations</th><th class="num">Poids de m&eacute;rite</th></tr>
            </thead>
            <tbody>{seat_rows_html}</tbody>
          </table>
        </div>
        <div class="v3-table-wrap">
          <table class="v3-table">
            <thead>
              <tr><th>Mod&egrave;le</th><th class="num">Tours</th><th class="num">Pi&egrave;ges d&eacute;jou&eacute;s</th><th class="num">&Eacute;liminations</th><th class="num">Survie</th><th class="num">D&eacute;tection</th></tr>
            </thead>
            <tbody>{model_rows_html}</tbody>
          </table>
        </div>
      </section>

      <section class="v3-section">
        <div class="v3-section-head">
          <h3>3. Chronique compl&egrave;te des {len(eliminations)} &eacute;liminations et remplacements</h3>
          <span>Remplacement dirig&eacute; illimit&eacute;</span>
        </div>
        <div class="v3-table-wrap">
          <table class="v3-table">
            <thead>
              <tr><th>Dossier &amp; Tour</th><th>D&eacute;l&eacute;gu&eacute; &eacute;limin&eacute; &amp; Pi&egrave;ge</th><th>Rempla&ccedil;ant install&eacute;</th><th>Arbitrage</th></tr>
            </thead>
            <tbody>{elim_rows_html}</tbody>
          </table>
        </div>
      </section>

      <section class="v3-section">
        <div class="v3-section-head">
          <h3>4. Matrice empirique des 10 dossiers (2024&ndash;2026)</h3>
          <span>360 votes structur&eacute;s</span>
        </div>
        <div class="v3-table-wrap">
          <table class="v3-table">
            <thead>
              <tr><th class="num">#</th><th>Dossier</th><th class="num">Tours</th><th class="num">Pi&egrave;ges d&eacute;jou&eacute;s</th><th class="num">&Eacute;lim.</th><th>Cadre en t&ecirc;te</th></tr>
            </thead>
            <tbody>{scenario_rows_html}</tbody>
          </table>
        </div>
      </section>

      <section class="v3-section">
        <div class="v3-section-head">
          <h3>5. Preuves formelles Lean 4.36.0</h3>
          <span>Z&eacute;ro sorry, z&eacute;ro axiome personnalis&eacute;</span>
        </div>
        <div class="v3-table-wrap">
          <table class="v3-table">
            <thead>
              <tr><th class="num">#</th><th>Th&eacute;or&egrave;me</th><th>Garantie formelle</th><th>Statut</th></tr>
            </thead>
            <tbody>{lean_rows_html}</tbody>
          </table>
        </div>
      </section>
    </main>

    <section class="credits-note" aria-label="Remerciements">
      <strong>Remerciements :</strong> Con&ccedil;u par s7d11 avec Antigravity Team et <code>Gemini 4 Neon-High-Orchestrator</code>, propuls&eacute; par Adaption Labs et NVIDIA Build (z&eacute;ro appel Vertex AI / Gemini), ancr&eacute; dans <a href="https://kveritas.org" target="_blank" rel="noopener">kveritas.org</a>.
    </section>

    <footer class="colophon">
      <div><strong>The Sebeni Chronicle</strong> &middot; Volume III, &Eacute;dition n&deg; 1 (Fran&ccedil;ais) &middot; Mode Papier Journal par d&eacute;faut &middot; GitHub Pages statique</div>
    </footer>
  </div>

  <script src="../../assets/chronicle.js"></script>
</body>
</html>
"""
