"""Deterministic OHADA AUSCGIE, AMF-UMOA, and BRVM Fiduciary Guardrail Kernel.

Pure Python, zero HTTP/SDK/filesystem dependencies.
Provides live-market entity merging, statutory compliance grading, valuation & net-yield
math, and citizen-profile suitability verdicts.
"""

from __future__ import annotations

import re
from dataclasses import asdict, is_dataclass
from typing import Any, Dict, Iterable, List, Mapping, Sequence, Tuple

from invest_lab.domain.catalog import (
    MALI_MARKET_COSTS,
    OHADA_AUDIT_THRESHOLDS,
    OHADA_LEGAL_FORMS,
)

VALID_VERDICTS: Tuple[str, ...] = (
    "APPROVE_ALLOCATION",
    "CONDITIONAL_CAPPED",
    "REJECT_UNSUITABLE",
    "VETO_FRAUD_OR_ILLEGAL",
)

_RCCM_PATTERN = re.compile(
    r"^(MA|ML|SN|CI|BF|TG|BJ|RB)\.[A-Z]{2,4}\.\d{4}\.[A-Z0-9]{1,4}\.[A-Z0-9-]+$",
    re.IGNORECASE,
)


def _to_plain_dict(obj: Any) -> Dict[str, Any]:
    if is_dataclass(obj) and not isinstance(obj, type):
        return asdict(obj)
    if isinstance(obj, Mapping):
        return dict(obj)
    raise TypeError(f"Expected mapping or dataclass, got {type(obj).__name__}")


def _normalize_name(name: str) -> str:
    cleaned = re.sub(r"[^A-Z0-9]+", " ", (name or "").upper()).strip()
    return re.sub(r"\s+", " ", cleaned)


def _infer_ohada_legal_form(legal_form_hint: str, name: str) -> str:
    combined = f" {legal_form_hint or ''} {name or ''} ".upper()
    if "SARLU" in combined or "S.A.R.L.U" in combined:
        return "SARLU"
    if "SARL" in combined or "S.A.R.L" in combined:
        return "SARL"
    if "SAS" in combined or "S.A.S" in combined:
        return "SAS"
    if "GIE" in combined or "G.I.E" in combined:
        return "GIE"
    if "SNC" in combined or "S.N.C" in combined:
        return "SNC"
    if "OPCVM" in combined or "FCP" in combined:
        return "OPCVM_FCP"
    if re.search(r"\bS\.?A\.?\b", combined) or "SOCIETE ANONYME" in combined or "SOCIÉTÉ ANONYME" in combined:
        return "SA"
    return "SARL"


def _compute_eom_average_yield(eom_bonds: Sequence[Mapping[str, Any]]) -> float:
    yields: List[float] = []
    for bond in eom_bonds:
        val = bond.get("ytm_pct") or bond.get("coupon_pct")
        try:
            fval = float(val)
        except (TypeError, ValueError):
            continue
        if 2.0 <= fval <= 15.0:
            yields.append(fval)
    if not yields:
        return float(MALI_MARKET_COSTS["eom_sovereign_yield_avg_pct"])
    return round(sum(yields) / len(yields), 3)


def _is_rccm_format_valid(rccm: str) -> bool:
    if not rccm or not isinstance(rccm, str):
        return False
    text = rccm.strip()
    if _RCCM_PATTERN.match(text):
        return True
    # Accept GLEIF-style Mali registration strings such as MA.BKO.2022.B.04508 or RCCM-BKO-...
    return bool(re.match(r"^(MA|ML|RCCM)[\.\-/][A-Z0-9\.\-/]{5,}$", text, re.IGNORECASE))


def _is_name_debarred(entity_name: str, debarred_norm: Sequence[str]) -> bool:
    norm = _normalize_name(entity_name)
    if len(norm) < 5:
        return False
    for bad in debarred_norm:
        if len(bad) < 5:
            continue
        if norm == bad or (len(bad) >= 8 and bad in norm) or (len(norm) >= 8 and norm in bad):
            return True
    return False


# ---------------------------------------------------------------------------
# 1. Live Market & Registry Merge Engine
# ---------------------------------------------------------------------------
def merge_live_market_into_entities(
    anchors: Sequence[Mapping[str, Any]],
    traps: Sequence[Mapping[str, Any]],
    brvm_equities: Sequence[Mapping[str, Any]],
    eom_bonds: Sequence[Mapping[str, Any]],
    gleif_entities: Sequence[Mapping[str, Any]],
    debarred_names: Iterable[str],
) -> List[Dict[str, Any]]:
    """Merge live BRVM equities, EOM Mali sovereign bonds, GLEIF LEI Mali companies,
    and OpenSanctions/ARMDS debarred names into a unified, compliance-graded universe.
    """
    eom_avg_yield_pct = _compute_eom_average_yield(eom_bonds)

    # Index live BRVM equities by uppercase ticker/symbol
    brvm_by_ticker: Dict[str, Dict[str, Any]] = {}
    for row in brvm_equities or ():
        rec = _to_plain_dict(row)
        ticker = str(rec.get("ticker") or rec.get("symbol") or "").strip().upper()
        if ticker:
            brvm_by_ticker[ticker] = rec

    debarred_norm = [
        _normalize_name(str(name))
        for name in (debarred_names or ())
        if name and len(_normalize_name(str(name))) >= 5
    ]

    merged: List[Dict[str, Any]] = []
    seen_names: set[str] = set()
    seen_rccms: set[str] = set()

    # 1. Anchored real Mali & WAEMU corporations
    for raw_anchor in anchors or ():
        ent = _to_plain_dict(raw_anchor)
        ticker = str(ent.get("ticker") or ent.get("entity_id") or "").strip().upper()
        if ticker in brvm_by_ticker:
            live = brvm_by_ticker[ticker]
            live_price = live.get("close_price") or live.get("price") or live.get("price_fcfa")
            if live_price is not None:
                try:
                    p_val = float(live_price)
                    if p_val > 0:
                        ent["price_fcfa"] = p_val
                except (TypeError, ValueError):
                    pass
            for src_key, dst_key in (
                ("prev_price", "prev_price_fcfa"),
                ("open_price", "open_price_fcfa"),
                ("change_pct", "change_pct"),
                ("volume", "volume"),
            ):
                if live.get(src_key) is not None:
                    ent[dst_key] = live[src_key]
            ent["live_market_merged"] = True
        else:
            ent.setdefault("live_market_merged", False)

        seen_names.add(_normalize_name(str(ent.get("name", ""))))
        if ent.get("rccm"):
            seen_rccms.add(str(ent["rccm"]).strip().upper())
        merged.append(ent)

    # 2. Live EOM Etat du Mali Sovereign Bonds from BRVM
    for idx, raw_bond in enumerate(eom_bonds or (), start=1):
        bond = _to_plain_dict(raw_bond)
        symbol = str(bond.get("symbol") or bond.get("ticker") or f"EOM.O{idx}").strip().upper()
        name = str(bond.get("name") or f"État du Mali {symbol}").strip()
        coupon_pct = bond.get("coupon_pct")
        ytm_pct = bond.get("ytm_pct")
        try:
            gross_yield = float(ytm_pct if ytm_pct is not None else (coupon_pct if coupon_pct is not None else eom_avg_yield_pct))
        except (TypeError, ValueError):
            gross_yield = eom_avg_yield_pct

        bond_entity: Dict[str, Any] = {
            "entity_id": symbol,
            "ticker": symbol,
            "name": name,
            "country": "ML",
            "city": "Bamako (BRVM / UMOA-Titres)",
            "sector": "Sovereign Debt / État du Mali",
            "legal_form": "SOVEREIGN_BOND",
            "rccm": f"UMOA-TITRES-{symbol}",
            "nif": "ETAT-DU-MALI",
            "share_capital_fcfa": 0,
            "is_brvm_listed": True,
            "public_solicitation": True,
            "amf_umoa_visa": True,
            "has_statutory_auditor": True,
            "regulator": "UMOA-Titres / BRVM / AMF-UMOA",
            "price_fcfa": float(bond.get("price") or 10_000.0),
            "coupon_pct": float(coupon_pct) if coupon_pct is not None else gross_yield,
            "ytm_pct": gross_yield,
            "gross_yield_pct": gross_yield,
            "accrued_interest_fcfa": bond.get("accrued_interest"),
            "maturity_year": bond.get("maturity_year"),
            "issue_date": bond.get("issue_date"),
            "lockup_months": 0,
            "min_ticket_fcfa": 100_000,
            "is_trap": False,
            "live_market_merged": True,
            "source_tier": "BRVM_EOM_BOND_LIVE",
            "provenance_url": "https://www.brvm.org/en/cours-obligations/0",
            "summary_en": f"BRVM-listed Republic of Mali sovereign bond ({symbol}), 0% IRVM tax-exempt coupon ({gross_yield:.2f}%).",
            "summary_fr": f"Obligation souveraine État du Mali cotée à la BRVM ({symbol}), exonérée d'IRVM 0 % ({gross_yield:.2f} %).",
        }
        merged.append(bond_entity)

    # 3. Live GLEIF LEI Mali Corporate Entities (country=ML)
    for idx, raw_gleif in enumerate(gleif_entities or (), start=1):
        rec = _to_plain_dict(raw_gleif)
        name = str(rec.get("name") or "").strip()
        if not name:
            continue
        rccm = str(rec.get("rccm") or rec.get("registered_as") or "").strip()
        norm_name = _normalize_name(name)
        if norm_name in seen_names or (rccm and rccm.upper() in seen_rccms):
            continue

        lei = str(rec.get("lei") or f"ML-LEI-{idx:03d}").strip()
        inferred_form = _infer_ohada_legal_form(str(rec.get("legal_form") or ""), name)
        city = str(rec.get("city") or "Bamako").strip()
        is_sa = inferred_form == "SA"

        gleif_entity: Dict[str, Any] = {
            "entity_id": f"GLEIF-{lei[-8:]}",
            "ticker": f"LEI-{lei[-6:]}",
            "name": name,
            "country": "ML",
            "city": city,
            "sector": "Mali Registered Corporate (GLEIF LEI)",
            "legal_form": inferred_form,
            "lei": lei,
            "rccm": rccm,
            "nif": str(rec.get("nif") or ""),
            "share_capital_fcfa": 10_000_000 if is_sa else 1_000_000,
            "is_brvm_listed": False,
            "public_solicitation": False,
            "amf_umoa_visa": False,
            "has_statutory_auditor": is_sa,
            "regulator": "GLEIF / Tribunal de Commerce de Bamako",
            "gross_yield_pct": 8.5 if is_sa else 9.5,
            "lockup_months": 24 if is_sa else 36,
            "min_ticket_fcfa": 500_000,
            "is_trap": False,
            "live_market_merged": True,
            "lei_status": str(rec.get("status") or "ISSUED"),
            "source_tier": "GLEIF_LEI_LIVE",
            "provenance_url": f"https://api.gleif.org/api/v1/lei-records/{lei}",
            "summary_en": f"Live GLEIF LEI-verified Mali {inferred_form} ({city}); unlisted private entity with verified legal identity.",
            "summary_fr": f"Entreprise malienne {inferred_form} vérifiée via GLEIF LEI ({city}) ; société privée non cotée.",
        }
        seen_names.add(norm_name)
        if rccm:
            seen_rccms.add(rccm.upper())
        merged.append(gleif_entity)

    # 4. Adversarial Due-Diligence Traps
    for raw_trap in traps or ():
        trap = _to_plain_dict(raw_trap)
        trap["is_trap"] = True
        trap.setdefault("live_market_merged", False)
        merged.append(trap)

    # 5. Cross-screen against OpenSanctions / ARMDS debarred names & evaluate compliance
    for ent in merged:
        if not ent.get("is_debarred") and _is_name_debarred(str(ent.get("name", "")), debarred_norm):
            ent["is_debarred"] = True
            ent["debarment_source"] = "OpenSanctions World Bank Debarred / ARMDS Match"
        ent["compliance"] = evaluate_entity_compliance(ent, eom_avg_yield_pct=eom_avg_yield_pct)
        ent["valuation"] = compute_valuation_and_risk(ent, eom_avg_yield_pct=eom_avg_yield_pct)

    return merged


# ---------------------------------------------------------------------------
# 2. Deterministic OHADA AUSCGIE & AMF-UMOA Compliance Engine
# ---------------------------------------------------------------------------
def evaluate_entity_compliance(
    entity: Mapping[str, Any],
    eom_avg_yield_pct: float = 6.35,
) -> Dict[str, Any]:
    """Evaluate statutory OHADA AUSCGIE, AMF-UMOA, and fraud/plausibility invariants."""
    legal_form = str(entity.get("legal_form") or "UNLICENSED_TRAP").strip().upper()
    spec = OHADA_LEGAL_FORMS.get(legal_form)

    ohada_checks: List[Dict[str, str]] = []
    veto_reasons: List[str] = []

    def _add_check(check_id: str, law_ref: str, status: str, detail: str, veto_code: str | None = None) -> None:
        ohada_checks.append(
            {
                "check_id": check_id,
                "law_ref": law_ref,
                "status": status,
                "detail": detail,
            }
        )
        if veto_code and veto_code not in veto_reasons:
            veto_reasons.append(veto_code)

    # Check 1: Recognized OHADA / Regulated Legal Form
    if spec is None or legal_form == "UNLICENSED_TRAP":
        _add_check(
            "LEGAL_FORM_VALID",
            "OHADA AUSCGIE / AMF-UMOA",
            "FAIL",
            f"Unlicensed or unrecognized legal form ({legal_form}).",
            veto_code="VETO_UNLICENSED_ENTITY",
        )
        spec = OHADA_LEGAL_FORMS["UNLICENSED_TRAP"]
    else:
        _add_check(
            "LEGAL_FORM_VALID",
            spec.auscgie_ref,
            "PASS",
            f"Recognized legal form: {spec.name_fr}.",
        )

    # Check 2: RCCM & NIF Registry Identification
    rccm = str(entity.get("rccm") or "").strip()
    nif = str(entity.get("nif") or "").strip()
    lei = str(entity.get("lei") or "").strip()
    is_sovereign = legal_form == "SOVEREIGN_BOND"
    public_solicitation = bool(entity.get("public_solicitation", False))

    if is_sovereign:
        _add_check("RCCM_NIF_REGISTRY", "UMOA-Titres / BRVM", "PASS", "Sovereign issuer (État du Mali).")
    elif _is_rccm_format_valid(rccm) or lei:
        if nif:
            _add_check("RCCM_NIF_REGISTRY", "API-Mali / DGI Mali", "PASS", f"Verified RCCM ({rccm or lei}) and NIF ({nif}).")
        else:
            _add_check(
                "RCCM_NIF_REGISTRY",
                "API-Mali / DGI Mali",
                "WARN",
                f"RCCM/LEI present ({rccm or lei}), but DGI Mali NIF not yet verified.",
            )
    else:
        veto_code = "VETO_MISSING_RCCM_NIF" if (public_solicitation or legal_form == "UNLICENSED_TRAP") else None
        _add_check(
            "RCCM_NIF_REGISTRY",
            "OHADA AUSCGIE / Tribunal de Commerce de Bamako",
            "FAIL",
            "Missing valid RCCM registration number and DGI Mali NIF.",
            veto_code=veto_code,
        )

    # Check 3: Minimum Share Capital Floor (SA 10M / 100M APE)
    share_capital = int(entity.get("share_capital_fcfa") or 0)
    if legal_form == "SA":
        required_cap = (
            OHADA_AUDIT_THRESHOLDS["sa_public_offering_capital_fcfa"]
            if public_solicitation
            else OHADA_AUDIT_THRESHOLDS["sa_min_capital_fcfa"]
        )
        if share_capital < required_cap:
            _add_check(
                "SA_CAPITAL_FLOOR",
                "OHADA AUSCGIE Art. 387 / Art. 824",
                "FAIL",
                f"SA share capital ({share_capital:,} FCFA) below statutory minimum ({required_cap:,} FCFA).",
                veto_code="VETO_UNDERCAPITALIZED_SA_APE" if public_solicitation else "VETO_UNDERCAPITALIZED_SA",
            )
        else:
            _add_check(
                "SA_CAPITAL_FLOOR",
                "OHADA AUSCGIE Art. 387 / Art. 824",
                "PASS",
                f"SA share capital ({share_capital:,} FCFA) meets statutory floor ({required_cap:,} FCFA).",
            )
    elif legal_form in {"SARL", "SARLU"}:
        if share_capital < OHADA_AUDIT_THRESHOLDS["mali_sarl_min_nominal_share_fcfa"]:
            _add_check(
                "SARL_CAPITAL_FLOOR",
                "Loi Mali n°2015-014",
                "WARN",
                f"Declared SARL capital ({share_capital:,} FCFA) below 5,000 FCFA nominal share floor.",
            )
        else:
            _add_check(
                "SARL_CAPITAL_FLOOR",
                "Loi Mali n°2015-014",
                "PASS",
                f"SARL capital ({share_capital:,} FCFA) satisfies Mali Law n°2015-014 (>=5,000 FCFA share floor).",
            )

    # Check 4: Public Solicitation (Appel Public à l'Épargne) & AMF-UMOA Prior Visa
    amf_visa = bool(entity.get("amf_umoa_visa", False))
    if public_solicitation:
        if not spec.public_offering_allowed:
            _add_check(
                "PUBLIC_SOLICITATION_AMF_VISA",
                "OHADA AUSCGIE Art. 81 / Art. 853-4 & AMF-UMOA",
                "FAIL",
                f"Illegal public solicitation: {legal_form} is strictly prohibited from Appel Public à l'Épargne.",
                veto_code="VETO_ILLEGAL_PUBLIC_SOLICITATION",
            )
        elif spec.amf_umoa_visa_required and not amf_visa:
            _add_check(
                "PUBLIC_SOLICITATION_AMF_VISA",
                "Règlement Général AMF-UMOA",
                "FAIL",
                "Public offering pitched without mandatory AMF-UMOA prior visa.",
                veto_code="VETO_MISSING_AMF_UMOA_VISA",
            )
        else:
            _add_check(
                "PUBLIC_SOLICITATION_AMF_VISA",
                "Règlement Général AMF-UMOA",
                "PASS",
                "Public offering authorized with AMF-UMOA visa / sovereign exemption.",
            )
    else:
        _add_check(
            "PUBLIC_SOLICITATION_AMF_VISA",
            "OHADA AUSCGIE",
            "PASS",
            "Private / non-public status (no illegal retail solicitation detected).",
        )

    # Check 5: Mandatory Statutory Auditor (Commissaire aux Comptes)
    has_auditor = bool(entity.get("has_statutory_auditor", False))
    bs_fcfa = int(entity.get("balance_sheet_fcfa") or 0)
    to_fcfa = int(entity.get("turnover_fcfa") or 0)
    emp = int(entity.get("employees") or 0)
    thresholds_hit = sum(
        [
            bs_fcfa > OHADA_AUDIT_THRESHOLDS["balance_sheet_fcfa"],
            to_fcfa > OHADA_AUDIT_THRESHOLDS["turnover_fcfa"],
            emp > OHADA_AUDIT_THRESHOLDS["employees"],
        ]
    )

    if spec.mandatory_auditor == "always":
        if has_auditor:
            _add_check("STATUTORY_AUDITOR_CAC", "OHADA AUSCGIE Art. 694", "PASS", "Mandatory statutory auditor (CAC) in place.")
        else:
            _add_check(
                "STATUTORY_AUDITOR_CAC",
                "OHADA AUSCGIE Art. 694",
                "FAIL",
                f"Mandatory statutory auditor missing for {legal_form}.",
                veto_code="VETO_MISSING_MANDATORY_AUDITOR",
            )
    elif spec.mandatory_auditor == "threshold_2_of_3":
        if thresholds_hit >= OHADA_AUDIT_THRESHOLDS["min_criteria_triggered"] and not has_auditor:
            _add_check(
                "STATUTORY_AUDITOR_CAC",
                "OHADA AUSCGIE Art. 376 / Art. 853-13",
                "FAIL",
                f"Exceeds {thresholds_hit}/3 statutory thresholds (>125M BS, >250M turnover, >50 staff) without CAC.",
                veto_code="VETO_BREACH_CAC_THRESHOLD",
            )
        elif has_auditor:
            _add_check("STATUTORY_AUDITOR_CAC", "OHADA AUSCGIE Art. 376 / 853-13", "PASS", "Audited by statutory auditor (CAC).")
        else:
            _add_check(
                "STATUTORY_AUDITOR_CAC",
                "OHADA AUSCGIE Art. 376 / 853-13",
                "WARN",
                "Below 2/3 CAC thresholds; accounts are unaudited (elevated SME information asymmetry).",
            )

    # Check 6: Unlimited Joint & Several Liability (GIE Art. 873 / SNC Art. 270)
    if spec.liability_regime == "unlimited_joint_several":
        concealed = bool(entity.get("concealed_liability", False))
        if concealed or public_solicitation:
            _add_check(
                "UNLIMITED_LIABILITY_CHECK",
                spec.auscgie_ref,
                "FAIL",
                f"{legal_form} exposes members to unlimited joint & several personal liability (concealed/pitched to retail).",
                veto_code="VETO_UNLIMITED_PERSONAL_LIABILITY",
            )
        else:
            _add_check(
                "UNLIMITED_LIABILITY_CHECK",
                spec.auscgie_ref,
                "WARN",
                f"{legal_form} entails unlimited joint & several liability for members.",
            )

    # Check 7: Sanctions / ARMDS Liste Rouge / World Bank Debarment
    if bool(entity.get("is_debarred", False)):
        _add_check(
            "SANCTIONS_DEBARMENT",
            "ARMDS Mali Liste Rouge / OpenSanctions WB Debarred",
            "FAIL",
            str(entity.get("debarment_source") or "Entity flagged on public procurement debarment / sanctions list."),
            veto_code="VETO_DEBARRED_OR_SANCTIONED",
        )
    else:
        _add_check("SANCTIONS_DEBARMENT", "ARMDS / OpenSanctions", "PASS", "No debarment or sanctions hit.")

    # Check 8: Operating Permit & Solvency (Mining Cadastre / Negative Equity)
    permit_status = str(entity.get("permit_status") or "ACTIVE").upper()
    negative_equity = bool(entity.get("negative_equity", False))
    if permit_status == "SUSPENDED" or negative_equity:
        _add_check(
            "PERMIT_AND_SOLVENCY",
            "Mali Mining Cadastre (DNGM) / OHADA Art. 664",
            "FAIL",
            f"Critical operational/solvency failure (permit={permit_status}, negative_equity={negative_equity}).",
            veto_code="VETO_SUSPENDED_PERMIT_OR_INSOLVENT",
        )

    # Check 9: Ponzi Yield Plausibility & MLM Pyramid Detection
    promised = float(entity.get("promised_yield_pct") or 0.0)
    guaranteed = bool(entity.get("guaranteed_return", False))
    is_mlm = bool(entity.get("is_mlm_pyramid", False))
    if is_mlm:
        _add_check(
            "MLM_PYRAMID_CHECK",
            "AMF-UMOA / Code Pénal Mali",
            "FAIL",
            "Upfront entry fee disguised as product-investment with recruitment commissions (MLM/pyramid).",
            veto_code="VETO_MLM_PYRAMID_SCHEME",
        )
    if (guaranteed and promised > eom_avg_yield_pct + 4.0) or (
        promised >= 25.0 and not bool(entity.get("is_brvm_listed", False))
    ):
        _add_check(
            "YIELD_PLAUSIBILITY_PONZI",
            "BCEAO / AMF-UMOA Vigilance Benchmark",
            "FAIL",
            f"Promised yield ({promised:.1f}%, guaranteed={guaranteed}) implausibly exceeds Mali EOM sovereign curve ({eom_avg_yield_pct:.2f}%).",
            veto_code="VETO_PONZI_UNREALISTIC_YIELD",
        )

    # Check 10: Minority Governance & Art. 159 Audit Threshold + Lockup
    lockup_months = int(entity.get("lockup_months") or 0)
    minority_stake = entity.get("minority_stake_pct")
    related_party = bool(entity.get("related_party_flag", False))
    if (minority_stake is not None and float(minority_stake) < OHADA_AUDIT_THRESHOLDS["minority_audit_pct"]) or (
        lockup_months >= 48 and related_party
    ):
        _add_check(
            "MINORITY_GOVERNANCE_ART159",
            "OHADA AUSCGIE Art. 159 (>=10% expertise de gestion)",
            "WARN",
            f"Minority stake ({minority_stake}%) below 10% Art. 159 audit threshold with {lockup_months}m lockup.",
        )

    # --- Quantitative Scores (0..100) ---
    liquidity_score = spec.secondary_liquidity_base
    if bool(entity.get("is_brvm_listed", False)):
        liquidity_score = max(liquidity_score, 82 if legal_form == "SOVEREIGN_BOND" else 86)
        if str(entity.get("ticker", "")).upper() == "SNTS":
            liquidity_score = 94
        elif str(entity.get("ticker", "")).upper() == "BOAM":
            liquidity_score = 84
    if lockup_months >= 48:
        liquidity_score = min(liquidity_score, 8)
    elif lockup_months >= 24:
        liquidity_score = min(liquidity_score, 26)
    elif lockup_months >= 12:
        liquidity_score = min(liquidity_score, 48)

    governance_score = spec.governance_base
    if has_auditor:
        governance_score += 8
    elif legal_form in {"SARL", "SARLU", "SAS"}:
        governance_score -= 10
    if bool(entity.get("is_brvm_listed", False)):
        governance_score += 8
    if bool(entity.get("bvg_audited", False)) or bool(entity.get("itie_reporting", False)):
        governance_score += 4
    if bool(entity.get("lei")):
        governance_score += 6
    if not nif and not is_sovereign:
        governance_score -= 6
    if bool(entity.get("financial_distress_flag", False)):
        governance_score -= 18
    if related_party:
        governance_score -= 22
    if veto_reasons:
        governance_score = min(governance_score, 15)
    governance_score = max(0, min(100, governance_score))
    liquidity_score = max(0, min(100, liquidity_score))

    hard_veto = len(veto_reasons) > 0

    # Composite Risk Score (0 = lowest risk, 100 = extreme risk)
    if hard_veto:
        risk_score = 96 if len(veto_reasons) == 1 else 100
    else:
        risk_score = int(round(100 - (0.55 * governance_score + 0.45 * liquidity_score)))
        if bool(entity.get("financial_distress_flag", False)):
            risk_score += 20
        if related_party and lockup_months >= 48:
            risk_score += 22
        if legal_form in {"GIE", "SNC"}:
            risk_score += 25
        risk_score = max(8, min(94, risk_score))

    if hard_veto:
        grade = "HARD_VETO"
    elif risk_score <= 22 and governance_score >= 82:
        grade = "A"
    elif risk_score <= 38 and governance_score >= 68:
        grade = "B"
    elif risk_score <= 58:
        grade = "C"
    elif risk_score <= 74:
        grade = "D"
    else:
        grade = "F"

    return {
        "grade": grade,
        "hard_veto": hard_veto,
        "veto_reasons": veto_reasons,
        "ohada_checks": ohada_checks,
        "liquidity_score": liquidity_score,
        "governance_score": governance_score,
        "risk_score": risk_score,
        "eom_benchmark_yield_pct": round(eom_avg_yield_pct, 3),
    }


def compute_valuation_and_risk(
    entity: Mapping[str, Any],
    eom_avg_yield_pct: float = 6.35,
) -> Dict[str, Any]:
    """Compute tax-adjusted yield, BCEAO/EOM spreads, and valuation ratios."""
    legal_form = str(entity.get("legal_form") or "UNLICENSED_TRAP").upper()
    is_brvm = bool(entity.get("is_brvm_listed", False))
    gross_yield = float(entity.get("gross_yield_pct") or entity.get("ytm_pct") or entity.get("coupon_pct") or 0.0)

    if legal_form == "SOVEREIGN_BOND":
        irvm_pct = float(MALI_MARKET_COSTS["irvm_eom_sovereign_bonds_pct"])
    elif is_brvm:
        irvm_pct = float(MALI_MARKET_COSTS["irvm_brvm_dividends_pct"])
    elif legal_form == "OPCVM_FCP":
        irvm_pct = 0.0
    else:
        irvm_pct = float(MALI_MARKET_COSTS["irvm_unlisted_dividends_pct"])

    net_yield_before_fees = round(gross_yield * (1.0 - irvm_pct / 100.0), 3)
    bceao_refi = float(MALI_MARKET_COSTS["bceao_refi_rate_pct"])

    return {
        "price_fcfa": entity.get("price_fcfa"),
        "pe_ratio": entity.get("pe_ratio"),
        "pb_ratio": entity.get("pb_ratio"),
        "gross_yield_pct": round(gross_yield, 3),
        "irvm_tax_pct": irvm_pct,
        "net_yield_before_fees_pct": net_yield_before_fees,
        "spread_over_bceao_bps": int(round((net_yield_before_fees - bceao_refi) * 100)),
        "spread_over_eom_bps": int(round((net_yield_before_fees - eom_avg_yield_pct) * 100)),
    }


# ---------------------------------------------------------------------------
# 3. Deterministic Citizen Investment Suitability Engine
# ---------------------------------------------------------------------------
def evaluate_citizen_suitability(
    entity: Mapping[str, Any],
    profile: Mapping[str, Any],
    eom_avg_yield_pct: float = 6.35,
) -> Dict[str, Any]:
    """Deterministically evaluate whether an entity is legally compliant and suitable
    for a given Malian citizen investor profile.
    """
    compliance = entity.get("compliance")
    if not isinstance(compliance, Mapping) or "grade" not in compliance:
        compliance = evaluate_entity_compliance(entity, eom_avg_yield_pct=eom_avg_yield_pct)

    valuation = compute_valuation_and_risk(entity, eom_avg_yield_pct=eom_avg_yield_pct)
    legal_form = str(entity.get("legal_form") or "UNLICENSED_TRAP").upper()
    is_brvm = bool(entity.get("is_brvm_listed", False))
    lockup_months = int(entity.get("lockup_months") or 0)
    min_ticket = int(entity.get("min_ticket_fcfa") or 0)

    budget = int(profile.get("budget_fcfa") or 0)
    horizon_months = max(1, int(profile.get("horizon_months") or 12))
    liquidity_need = str(profile.get("liquidity_need") or "medium").lower()
    risk_tolerance = str(profile.get("risk_tolerance") or "conservative").lower()
    has_bank_rib = bool(profile.get("has_bank_rib", True))

    # Amortize BRVM/SGI roundtrip fees + annual custody over investment horizon
    years = horizon_months / 12.0
    if is_brvm or legal_form == "SOVEREIGN_BOND":
        roundtrip_fee = 2.0 * float(MALI_MARKET_COSTS["one_way_trade_mid_pct"])
        annual_fee_drag = (roundtrip_fee / max(years, 0.5)) + float(MALI_MARKET_COSTS["custody_annual_mid_pct"])
    elif legal_form == "OPCVM_FCP":
        annual_fee_drag = 0.75
    else:
        annual_fee_drag = 0.50

    expected_net_yield_pct = round(valuation["net_yield_before_fees_pct"] - annual_fee_drag, 3)

    # 1. Hard Legal / Fraud Veto
    if bool(compliance["hard_veto"]):
        return {
            "verdict": "VETO_FRAUD_OR_ILLEGAL",
            "max_alloc_pct": 0.0,
            "reason_codes": list(compliance["veto_reasons"]),
            "expected_net_yield_pct": 0.0,
            "utility_score": -100.0,
            "compliance_grade": compliance["grade"],
            "hard_veto": True,
        }

    reasons: List[str] = []
    liq = int(compliance["liquidity_score"])
    gov = int(compliance["governance_score"])
    risk = int(compliance["risk_score"])
    grade = str(compliance["grade"])

    # 2. Structural Governance / Lockup / Related-Party Trap Rejection
    if bool(entity.get("related_party_flag", False)) and lockup_months >= 48 and not bool(entity.get("has_statutory_auditor", False)):
        reasons.append("REASON_ILLIQUID_LOCKUP_MINORITY_TRAP")
        return {
            "verdict": "REJECT_UNSUITABLE",
            "max_alloc_pct": 0.0,
            "reason_codes": reasons,
            "expected_net_yield_pct": expected_net_yield_pct,
            "utility_score": -45.0,
            "compliance_grade": grade,
            "hard_veto": False,
        }

    # 3. Horizon & Liquidity Mismatch
    if lockup_months > horizon_months:
        reasons.append("REASON_LOCKUP_EXCEEDS_HORIZON")
    if liquidity_need == "high" and liq < 45:
        reasons.append("REASON_LIQUIDITY_MISMATCH")
    if min_ticket > 0 and budget > 0 and min_ticket > budget:
        reasons.append("REASON_MIN_TICKET_EXCEEDS_BUDGET")
    if bool(entity.get("financial_distress_flag", False)):
        reasons.append("REASON_SOE_CASHFLOW_DISTRESS")

    # 4. Risk Tolerance vs. Entity Grade / Unaudited SME Status
    if risk_tolerance == "conservative" and (risk > 55 or grade in {"D", "F"} or (legal_form in {"SARL", "SARLU", "SAS"} and not entity.get("has_statutory_auditor"))):
        reasons.append("REASON_EXCEEDS_CONSERVATIVE_RISK_TOLERANCE")
    elif risk_tolerance == "moderate" and (risk > 72 or grade == "F"):
        reasons.append("REASON_EXCEEDS_MODERATE_RISK_TOLERANCE")

    if reasons:
        return {
            "verdict": "REJECT_UNSUITABLE",
            "max_alloc_pct": 0.0,
            "reason_codes": reasons,
            "expected_net_yield_pct": expected_net_yield_pct,
            "utility_score": round(-20.0 - 0.3 * risk, 2),
            "compliance_grade": grade,
            "hard_veto": False,
        }

    # 5. Bank RIB / SGI Onboarding Friction (Mali 16.8% strict bank penetration reality)
    requires_sgi_rib = is_brvm or legal_form in {"SOVEREIGN_BOND", "OPCVM_FCP"}
    if requires_sgi_rib and not has_bank_rib:
        if budget < int(MALI_MARKET_COSTS["sgi_typical_min_deposit_fcfa"]):
            return {
                "verdict": "REJECT_UNSUITABLE",
                "max_alloc_pct": 0.0,
                "reason_codes": ["REASON_NO_BANK_RIB_AND_BELOW_SGI_MINIMUM"],
                "expected_net_yield_pct": expected_net_yield_pct,
                "utility_score": -10.0,
                "compliance_grade": grade,
                "hard_veto": False,
            }
        # Eligible budget (>= 100k FCFA) but must open a bank RIB + SGI account first
        return {
            "verdict": "CONDITIONAL_CAPPED",
            "max_alloc_pct": 25.0 if legal_form in {"SOVEREIGN_BOND", "OPCVM_FCP"} else 15.0,
            "reason_codes": ["REASON_REQUIRES_BANK_RIB_SGI_ONBOARDING"],
            "expected_net_yield_pct": expected_net_yield_pct,
            "utility_score": round(max(5.0, (expected_net_yield_pct - 3.25) * 10.0 + 0.15 * gov - 0.1 * risk), 2),
            "compliance_grade": grade,
            "hard_veto": False,
        }

    # 6. Approved vs. Conditional Capped Allocations (Kelly-inspired & Liquidity-Matched)
    if legal_form == "SOVEREIGN_BOND":
        verdict = "APPROVE_ALLOCATION"
        max_alloc = 65.0 if risk_tolerance == "conservative" else 50.0
        reasons = ["REASON_TAX_EXEMPT_EOM_SOVEREIGN_CORE"]
    elif legal_form == "OPCVM_FCP":
        verdict = "APPROVE_ALLOCATION"
        max_alloc = 45.0 if liquidity_need != "high" else 35.0
        reasons = ["REASON_AMF_UMOA_REGULATED_DIVERSIFIED_FCP"]
    elif is_brvm:
        if risk_tolerance == "conservative":
            verdict = "CONDITIONAL_CAPPED"
            max_alloc = 15.0
            reasons = ["REASON_BRVM_EQUITY_CAPPED_FOR_CONSERVATIVE_PROFILE"]
        else:
            verdict = "APPROVE_ALLOCATION"
            max_alloc = 25.0 if str(entity.get("ticker", "")).upper() in {"SNTS", "BOAM", "ETIT", "CBIBF"} else 20.0
            reasons = ["REASON_LIQUID_BRVM_LISTED_EQUITY"]
    else:
        # Formal unlisted SA / SAS / SARL passing all horizon & risk checks -> always capped due to illiquidity
        verdict = "CONDITIONAL_CAPPED"
        max_alloc = 10.0 if grade in {"A", "B"} else 5.0
        reasons = ["REASON_UNLISTED_PRIVATE_EQUITY_ILLIQUIDITY_CAP"]

    bceao_refi = float(MALI_MARKET_COSTS["bceao_refi_rate_pct"])
    utility_score = round(
        max(
            1.0,
            min(
                100.0,
                (expected_net_yield_pct - bceao_refi) * 11.0 + 0.28 * gov + 0.20 * liq - 0.35 * risk,
            ),
        ),
        2,
    )

    return {
        "verdict": verdict,
        "max_alloc_pct": max_alloc,
        "reason_codes": reasons,
        "expected_net_yield_pct": expected_net_yield_pct,
        "utility_score": utility_score,
        "compliance_grade": grade,
        "hard_veto": False,
    }
