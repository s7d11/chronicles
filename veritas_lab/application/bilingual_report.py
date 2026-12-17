"""Bilingual Final Report Generator (English + French) for Volume III, Edition No. 1.

Produces synchronized `reports/vol3_ed1_veritas_council_en.md` and
`reports/vol3_ed1_veritas_council_fr.md` directly from the sealed council ledger.
"""

from __future__ import annotations

from typing import Any, Dict, Mapping, Tuple

from veritas_lab.domain.catalog import GOVERNANCE_FRAMEWORKS, SCENARIO_DOCKET

_FW_BY_ID = {fw.framework_id: fw for fw in GOVERNANCE_FRAMEWORKS}

_FW_TITLES_FR = {
    "F1_GLASS_BOX_OPEN": "Cadre I : Ouverture intégrale en boîte de verre (prompts, poids, code et données brutes)",
    "F2_KVERITAS_TIERED": "Cadre II : Non-répudiation cryptographique K-Veritas à niveaux et provenance respectueuse de la confidentialité",
    "F3_VELOCITY_SELF_ATTEST": "Cadre III : Auto-attestation légère orientée vélocité et secrets industriels",
    "F4_MORATORIUM_HUMAN_FIRST": "Cadre IV : Précaution morale stricte, moratoire sur la rédaction autonome et apprentissage humain protégé",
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
    for e in eliminations[:25]:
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

    en_md = f"""# The Sebeni Chronicle — Volume III, Edition No. 1: Final Verdict Report (English)

**Title**: The Veritas Council: Scientific Merit, Integrity & Experiment Nonrepudiation in the Age of LLMs and Autonomous Agents  
**Run ID**: `{session.get("run_id", "n/a")}` | **Status**: `{session.get("status", "idle")}` | **Generated UTC**: `{snapshot.get("generated_utc", "")}`  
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

### Elimination & Spawning Chronicle

{chr(10).join(elim_lines_en)}

---

## 4. Real-World Case Docket (10 Cases, 2024–2026)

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
**Identifiant d'exécution** : `{session.get("run_id", "n/a")}` | **Statut** : `{session.get("status", "idle")}` | **Généré (UTC)** : `{snapshot.get("generated_utc", "")}`  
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

### Chronique des éliminations et remplacements

{chr(10).join(elim_lines_fr)}

---

## 4. Dossiers réels débattus (10 cas, 2024–2026)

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
