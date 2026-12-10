"""Immutable domain types, typed errors, 14-source registry, 60-indicator catalog, and 5-model roster.

Zero external SDK, HTTP, or filesystem dependencies (strict inward dependency rule).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Tuple


class GovernanceDomainError(Exception):
    """Base typed domain error for Volume II, Edition No. 3."""


class VertexGeminiPolicyError(GovernanceDomainError):
    """Raised if any Vertex AI, Gemini model, or unpinned auto-router is requested."""


class NumericalDomainError(GovernanceDomainError):
    """Raised when domain numerical preconditions (e.g. positive goalposts or simplex weights) fail."""


def assert_no_vertex_gemini(provider: str, model_id: str) -> None:
    """Enforce Chronicle Vol. II zero-Vertex / zero-Gemini invariant (open-weight Gemma 4 allowed)."""
    prov = (provider or "").strip().lower()
    mid = (model_id or "").strip().lower()
    if "vertex" in prov or "vertex" in mid or "gemini" in prov or "gemini" in mid:
        raise VertexGeminiPolicyError(
            f"Forbidden provider/model ({provider!r}, {model_id!r}): Vertex AI and Gemini APIs are excluded."
        )
    if mid == "openrouter/free":
        raise VertexGeminiPolicyError(
            "Unpinned 'openrouter/free' auto-router is forbidden because it can route to Gemini."
        )


@dataclass(frozen=True)
class OfficialSourceSpec:
    source_id: str
    name: str
    category: str  # "mali_official" | "multilateral"
    homepage_url: str
    discovery_url: str
    protocol: str  # "wp_json" | "html_pdf" | "nada_json" | "wb_rest" | "dbnomics_rest" | "undp_csv"
    domain_focus: str


@dataclass(frozen=True)
class IndicatorSpec:
    code: str
    name: str
    pillar_id: str      # "P1_GOVERNANCE" | "P2_RESOURCES_GROWTH" | "P3_DEBT_SOVEREIGNTY" | "P4_LABOR_HUMAN_DEV"
    subdomain_id: str   # "D1" .. "D8"
    unit: str
    polarity: int       # +1 higher is better, -1 lower is better
    lower_goalpost: float
    upper_goalpost: float
    primary_source: str
    external_series_id: str
    baseline_2025: float


@dataclass(frozen=True)
class AnalystModelSpec:
    slot_id: str
    analyst_title: str
    provider: str       # "adaption" | "nvidia"
    model_id: str
    fallback_provider: str
    fallback_model_id: str
    math_model_key: str
    math_model_title: str


@dataclass(frozen=True)
class PolicyPathwaySpec:
    pathway_id: str
    title: str
    summary: str
    audit_intensity_boost: float     # delta a_t
    mining_capture_target: float     # sigma_sov target in [0.20, 0.35]
    domestic_tax_lift_pct_gdp: float # delta tau_dom (% GDP)
    formal_job_reinvestment_share: float


# ---------------------------------------------------------------------------
# 11 Live Official Malian Agencies + 3 Multilateral Open Data Sources (14 total)
# ---------------------------------------------------------------------------
OFFICIAL_SOURCES: Tuple[OfficialSourceSpec, ...] = (
    OfficialSourceSpec(
        "bvg_mali",
        "Bureau du Vérificateur Général (BVG Mali)",
        "mali_official",
        "https://www.bvg-mali.org/",
        "https://www.bvg-mali.org/wp-json/wp/v2/wpdmpro?per_page=40&_fields=id,date,slug,title,link",
        "wp_json",
        "Public financial & performance audits, detected irregularities, recoveries, judicial referrals",
    ),
    OfficialSourceSpec(
        "sgg_mali",
        "Secrétariat Général du Gouvernement / Journal Officiel (SGG Mali)",
        "mali_official",
        "https://sgg-mali.ml/fr/accueil.html",
        "https://sgg-mali.ml/fr/journal-officiel/le-journal-officiel.html",
        "html_pdf",
        "Laws, decrees, 2023 Mining Code & Local Content acts, mining permits, Council of Ministers communiqués",
    ),
    OfficialSourceSpec(
        "itie_mali",
        "ITIE Mali (Extractive Industries Transparency Initiative)",
        "mali_official",
        "https://itie.ml/",
        "https://itie.ml/wp-json/wp/v2/media?per_page=40&_fields=id,date,slug,title,mime_type,source_url",
        "wp_json",
        "Mine-by-mine gold/lithium output, reconciled DGI/DGD/DNGM revenues, commune transfers, national jobs",
    ),
    OfficialSourceSpec(
        "armds_mali",
        "Autorité de Régulation des Marchés Publics et des DSP (ARMDS)",
        "mali_official",
        "https://www.armds.ml/",
        "https://www.armds.ml/wp-json/wp/v2/media?per_page=40&_fields=id,date,slug,title,mime_type,source_url",
        "wp_json",
        "Public procurement bulletins, open-tender vs gré-à-gré ratios, CRD dispute decisions, vendor exclusions",
    ),
    OfficialSourceSpec(
        "oclei_mali",
        "Office Central de Lutte contre l'Enrichissement Illicite (OCLEI)",
        "mali_official",
        "https://www.oclei.ml/",
        "https://www.oclei.ml/wp-json/wp/v2/posts?per_page=30&_fields=id,date,slug,title,link",
        "wp_json",
        "Asset declarations, illicit-enrichment investigations, asset freezes, judicial transmissions",
    ),
    OfficialSourceSpec(
        "instat_mali",
        "Institut National de la Statistique (INSTAT Mali & NADA Catalog)",
        "mali_official",
        "https://www.instat-mali.org/fr",
        "https://microdata.instat.ml/index.php/api/catalog/search?ps=40",
        "nada_json",
        "RGPH5 2022 census (22.40M pop.), EMOP 2025 household poverty & employment, quarterly GDP, monthly CPI",
    ),
    OfficialSourceSpec(
        "dgb_budget_mali",
        "Direction Générale du Budget (DGB Open Budget Portal)",
        "mali_official",
        "https://budget.gouv.ml/",
        "https://budget.gouv.ml/?q=Bibliotheque",
        "html_pdf",
        "Lois de Finances (LFI/LFR), credit-opening decrees, ministry budget execution, Budget Citoyen",
    ),
    OfficialSourceSpec(
        "mef_dndp_mali",
        "Ministère de l'Économie et des Finances / DNDP Dette Publique",
        "mali_official",
        "https://finances.ml/",
        "https://finances.ml/dette-publique",
        "html_pdf",
        "Public debt bulletins (external & domestic UEMOA BAT/OAT securities), budget execution reports",
    ),
    OfficialSourceSpec(
        "bceao_uemoa",
        "Banque Centrale des États de l'Afrique de l'Ouest (BCEAO)",
        "mali_official",
        "https://www.bceao.int/fr",
        "https://www.bceao.int/index.php/fr/publications/annuaires",
        "html_pdf",
        "Mali TOFE fiscal operations, monetary aggregates, external reserves, regional UMOA bond yields",
    ),
    OfficialSourceSpec(
        "onef_mali",
        "Observatoire National de l'Emploi et de la Formation (ONEF Mali)",
        "mali_official",
        "https://onef.ml/",
        "https://onef.ml/wp-json/wp/v2/media?per_page=35&_fields=id,date,slug,title,mime_type,source_url",
        "wp_json",
        "Labor-market bulletins, graduate employment insertion, underemployment & skills mismatch analytics",
    ),
    OfficialSourceSpec(
        "anpe_menefp_mali",
        "Agence Nationale pour l'Emploi (ANPE) & MENEFP",
        "mali_official",
        "https://anpe-mali.org/",
        "https://anpe-mali.org/wp-json/wp/v2/media?per_page=35&_fields=id,date,slug,title,mime_type,source_url",
        "wp_json",
        "Formal job-offer flows, youth placement programs, HIMO labor-intensive employment series",
    ),
    OfficialSourceSpec(
        "world_bank_mli",
        "World Bank Open Data v2 (WGI 2026 GOV_WGI_*, WDI, IDS Debt & ILO Labor)",
        "multilateral",
        "https://data.worldbank.org/country/mali",
        "https://api.worldbank.org/v2/country/MLI/indicator/",
        "wb_rest",
        "6 WGI governance scores, external debt & debt service, ILO employment/NEET/informality, macro & social series",
    ),
    OfficialSourceSpec(
        "imf_weo_dbnomics",
        "IMF World Economic Outlook (via DBnomics Open REST Mirror)",
        "multilateral",
        "https://db.nomics.world/IMF/WEO:2025-04",
        "https://api.db.nomics.world/v22/series/IMF/WEO:2025-04/",
        "dbnomics_rest",
        "General government gross debt (% GDP), revenue, fiscal balance, nominal GDP (FCFA & USD), CPI (1980-2030)",
    ),
    OfficialSourceSpec(
        "undp_hdr25",
        "UNDP Human Development Report 2025 Time Series",
        "multilateral",
        "https://hdr.undp.org/",
        "https://hdr.undp.org/sites/default/files/2025_HDR/HDR25_Composite_indices_complete_time_series.csv",
        "undp_csv",
        "HDI (0.419), Inequality-adjusted HDI (0.281), GII (0.612), expected & mean schooling, GNI PPP (1990-2023)",
    ),
)

MACRO_PILLARS: Dict[str, str] = {
    "P1_GOVERNANCE": "Institutional Audit, Anti-Corruption & Rule of Law",
    "P2_RESOURCES_GROWTH": "Extractive Resources, Productive Energy & Macro Growth",
    "P3_DEBT_SOVEREIGNTY": "Live Sovereign Debt, Fiscal & Monetary Autonomy",
    "P4_LABOR_HUMAN_DEV": "Employment Quality, Youth Inclusion & Human Development",
}

SUBDOMAINS: Dict[str, Tuple[str, str]] = {
    "D1": ("P1_GOVERNANCE", "Audit, Anti-Corruption & Procurement Integrity"),
    "D2": ("P2_RESOURCES_GROWTH", "Mining Sovereignty, Energy & Industrial Value"),
    "D3": ("P2_RESOURCES_GROWTH", "Macroeconomic Growth, Trade & Investment"),
    "D4": ("P3_DEBT_SOVEREIGNTY", "Live Sovereign Debt & Rollover Sustainability"),
    "D5": ("P3_DEBT_SOVEREIGNTY", "Fiscal Mobilization & Monetary Autonomy"),
    "D6": ("P4_LABOR_HUMAN_DEV", "Employment, Unemployment, Youth NEET & Labor Quality"),
    "D7": ("P4_LABOR_HUMAN_DEV", "Human Development, Education & Health"),
    "D8": ("P4_LABOR_HUMAN_DEV", "Poverty Reduction, Food Security & Infrastructure"),
}

# ---------------------------------------------------------------------------
# Complete 60-Indicator Master Matrix (MSGDI-60)
# ---------------------------------------------------------------------------
MSGDI_60_CATALOG: Tuple[IndicatorSpec, ...] = (
    # --- D1: Audit, Anti-Corruption & Procurement Integrity (10) ---
    IndicatorSpec("WGI_CC", "Control of Corruption (WGI)", "P1_GOVERNANCE", "D1", "score [-2.5,2.5]", +1, -2.5, 1.5, "world_bank_mli", "GOV_WGI_CC.EST", -0.939),
    IndicatorSpec("WGI_GE", "Government Effectiveness (WGI)", "P1_GOVERNANCE", "D1", "score [-2.5,2.5]", +1, -2.5, 1.5, "world_bank_mli", "GOV_WGI_GE.EST", -1.369),
    IndicatorSpec("WGI_RL", "Rule of Law (WGI)", "P1_GOVERNANCE", "D1", "score [-2.5,2.5]", +1, -2.5, 1.5, "world_bank_mli", "GOV_WGI_RL.EST", -1.186),
    IndicatorSpec("WGI_RQ", "Regulatory Quality (WGI)", "P1_GOVERNANCE", "D1", "score [-2.5,2.5]", +1, -2.5, 1.5, "world_bank_mli", "GOV_WGI_RQ.EST", -0.808),
    IndicatorSpec("WGI_PV", "Political Stability & Absence of Violence", "P1_GOVERNANCE", "D1", "score [-2.5,2.5]", +1, -2.8, 1.0, "world_bank_mli", "GOV_WGI_PV.EST", -2.499),
    IndicatorSpec("WGI_VA", "Voice & Accountability (WGI)", "P1_GOVERNANCE", "D1", "score [-2.5,2.5]", +1, -2.5, 1.5, "world_bank_mli", "GOV_WGI_VA.EST", -1.252),
    IndicatorSpec("BVG_COVERAGE", "BVG Audited Budget Share", "P1_GOVERNANCE", "D1", "% state budget", +1, 2.0, 45.0, "bvg_mali", "BVG.AUDIT.COV", 18.4),
    IndicatorSpec("BVG_RECOVERY", "BVG Detected Irregularity Recovery Rate", "P1_GOVERNANCE", "D1", "% recovered", +1, 0.0, 65.0, "bvg_mali", "BVG.REC.RATE", 21.5),
    IndicatorSpec("BVG_REC_IMPL", "BVG Audit Recommendation Implementation", "P1_GOVERNANCE", "D1", "% implemented", +1, 10.0, 90.0, "bvg_mali", "BVG.IMPL.RATE", 48.0),
    IndicatorSpec("ARMDS_OPEN_TENDER", "ARMDS Open Competitive Procurement Share", "P1_GOVERNANCE", "D1", "% contract value", +1, 25.0, 95.0, "armds_mali", "ARMDS.OPEN.SHARE", 68.5),

    # --- D2: Mining Sovereignty, Energy & Industrial Value (8) ---
    IndicatorSpec("GOLD_IND_TONNES", "Industrial Gold Production", "P2_RESOURCES_GROWTH", "D2", "tonnes/yr", +1, 20.0, 85.0, "itie_mali", "ITIE.GOLD.T", 42.2),
    IndicatorSpec("LITHIUM_SPOD_KT", "Hard-Rock Lithium Concentrate (Goulamina+Bougouni)", "P2_RESOURCES_GROWTH", "D2", "kt/yr", +1, 0.0, 550.0, "itie_mali", "ITIE.LI.KT", 145.0),
    IndicatorSpec("RES_RENTS_GDP", "Total Natural Resource Rents", "P2_RESOURCES_GROWTH", "D2", "% GDP", +1, 2.0, 25.0, "world_bank_mli", "NY.GDP.TOTL.RT.ZS", 14.8),
    IndicatorSpec("MIN_RENTS_GDP", "Mineral Rents Share of GDP", "P2_RESOURCES_GROWTH", "D2", "% GDP", +1, 1.0, 22.0, "world_bank_mli", "NY.GDP.MINR.RT.ZS", 12.6),
    IndicatorSpec("MINING_SOV_CAPTURE", "Statutory & Effective Sovereign Mining Capture", "P2_RESOURCES_GROWTH", "D2", "% equity+royalty", +1, 12.0, 40.0, "sgg_mali", "SGG.LOI2023_040", 35.0),
    IndicatorSpec("ITIE_COMMUNE_XFER", "ITIE Subnational Mining Commune Transfers", "P2_RESOURCES_GROWTH", "D2", "bn FCFA", +1, 2.0, 45.0, "itie_mali", "ITIE.SUBNAT.FCFA", 19.4),
    IndicatorSpec("ELEC_ACCESS", "Electricity Access (% Population)", "P2_RESOURCES_GROWTH", "D2", "% pop", +1, 15.0, 90.0, "world_bank_mli", "EG.ELC.ACCS.ZS", 49.5),
    IndicatorSpec("IND_VA_GDP", "Industry (incl. Construction/Mining) Value Added", "P2_RESOURCES_GROWTH", "D2", "% GDP", +1, 10.0, 38.0, "world_bank_mli", "NV.IND.TOTL.ZS", 21.4),

    # --- D3: Macroeconomic Growth, Trade & Investment (7) ---
    IndicatorSpec("REAL_GDP_GROWTH", "Real GDP Growth Rate", "P2_RESOURCES_GROWTH", "D3", "%/yr", +1, -3.0, 8.0, "world_bank_mli", "NY.GDP.MKTP.KD.ZG", 4.4),
    IndicatorSpec("GDP_PCAP_CONST", "Real GDP per Capita (Constant 2015 USD)", "P2_RESOURCES_GROWTH", "D3", "2015 USD", +1, 600.0, 1500.0, "world_bank_mli", "NY.GDP.PCAP.KD", 933.8),
    IndicatorSpec("NOMINAL_GDP_USD", "Nominal GDP (Current USD Billions)", "P2_RESOURCES_GROWTH", "D3", "USD bn", +1, 10.0, 35.0, "imf_weo_dbnomics", "NGDPD.us_dollars", 23.2),
    IndicatorSpec("CPI_INFLATION", "Consumer Price Inflation (Annual %)", "P2_RESOURCES_GROWTH", "D3", "%/yr", -1, 0.5, 14.0, "imf_weo_dbnomics", "PCPIPCH.pcent_change", 2.8),
    IndicatorSpec("EXPORTS_GDP", "Exports of Goods & Services", "P2_RESOURCES_GROWTH", "D3", "% GDP", +1, 12.0, 40.0, "world_bank_mli", "NE.EXP.GNFS.ZS", 27.6),
    IndicatorSpec("FDI_NET_GDP", "Foreign Direct Investment Net Inflows", "P2_RESOURCES_GROWTH", "D3", "% GDP", +1, -1.0, 8.0, "world_bank_mli", "BX.KLT.DINV.WD.GD.ZS", 2.9),
    IndicatorSpec("REMITTANCES_GDP", "Personal Diaspora Remittances Received", "P2_RESOURCES_GROWTH", "D3", "% GDP", +1, 2.0, 12.0, "world_bank_mli", "BX.TRF.PWKR.DT.GD.ZS", 5.6),

    # --- D4: Live Sovereign Debt & Rollover Sustainability (10) ---
    IndicatorSpec("PUB_DEBT_GDP", "General Government Gross Debt (% GDP)", "P3_DEBT_SOVEREIGNTY", "D4", "% GDP", -1, 20.0, 75.0, "imf_weo_dbnomics", "GGXWDG_NGDP.pcent_gdp", 51.4),
    IndicatorSpec("PUB_DEBT_FCFA_BN", "Total Sovereign Debt Stock (FCFA Billions)", "P3_DEBT_SOVEREIGNTY", "D4", "bn FCFA", -1, 2500.0, 12000.0, "mef_dndp_mali", "DNDP.DEBT.TOT.FCFA", 7480.0),
    IndicatorSpec("EXT_DEBT_USD_BN", "External Debt Stock Total (Current USD Bn)", "P3_DEBT_SOVEREIGNTY", "D4", "USD bn", -1, 2.5, 12.0, "world_bank_mli", "DT.DOD.DECT.CD", 7.332),
    IndicatorSpec("EXT_DEBT_GNI", "External Debt Stocks (% of GNI)", "P3_DEBT_SOVEREIGNTY", "D4", "% GNI", -1, 15.0, 65.0, "world_bank_mli", "DT.DOD.DECT.GN.ZS", 25.1),
    IndicatorSpec("DOM_UMOA_DEBT_SHARE", "Domestic/Regional UEMOA BAT/OAT Debt Share", "P3_DEBT_SOVEREIGNTY", "D4", "% total debt", -1, 15.0, 65.0, "bceao_uemoa", "BCEAO.UMOA.SHARE", 41.8),
    IndicatorSpec("EXT_DEBT_SERVICE_USD_M", "Annual External Debt Service Paid", "P3_DEBT_SOVEREIGNTY", "D4", "USD mn/yr", -1, 100.0, 900.0, "world_bank_mli", "DT.TDS.DECT.CD", 440.85),
    IndicatorSpec("DEBT_SVC_EXPORTS", "External Debt Service (% of Exports)", "P3_DEBT_SOVEREIGNTY", "D4", "% exports", -1, 2.0, 20.0, "world_bank_mli", "DT.TDS.DECT.EX.ZS", 5.89),
    IndicatorSpec("DEBT_SVC_REVENUE", "Total Debt Interest & Principal Burden (% Gov Rev)", "P3_DEBT_SOVEREIGNTY", "D4", "% gov rev", -1, 5.0, 38.0, "mef_dndp_mali", "DNDP.SVC.REV", 19.6),
    IndicatorSpec("DEBT_PER_CAPITA_USD", "Total Public Debt per Citizen", "P3_DEBT_SOVEREIGNTY", "D4", "USD/person", -1, 150.0, 900.0, "mef_dndp_mali", "DNDP.DEBT.PCAP", 502.0),
    IndicatorSpec("UEMOA_HEADROOM", "Safety Margin Below 70% UEMOA Debt Ceiling", "P3_DEBT_SOVEREIGNTY", "D4", "pct pts", +1, 0.0, 45.0, "bceao_uemoa", "UEMOA.CEIL.MARGIN", 18.6),

    # --- D5: Fiscal Mobilization & Monetary Autonomy (6) ---
    IndicatorSpec("GOV_REV_GDP", "General Government Total Revenue", "P3_DEBT_SOVEREIGNTY", "D5", "% GDP", +1, 12.0, 30.0, "imf_weo_dbnomics", "GGR_NGDP.pcent_gdp", 20.8),
    IndicatorSpec("DOM_TAX_GDP", "Domestic Tax Revenue (% GDP vs 20% UEMOA Target)", "P3_DEBT_SOVEREIGNTY", "D5", "% GDP", +1, 8.0, 22.0, "dgb_budget_mali", "GC.TAX.TOTL.GD.ZS", 14.2),
    IndicatorSpec("FISCAL_BALANCE_GDP", "General Government Net Lending/Borrowing", "P3_DEBT_SOVEREIGNTY", "D5", "% GDP", +1, -8.0, 0.5, "imf_weo_dbnomics", "GGXCNL_NGDP.pcent_gdp", -3.4),
    IndicatorSpec("ODA_GNI", "Net Official Development Assistance Dependency", "P3_DEBT_SOVEREIGNTY", "D5", "% GNI", -1, 1.0, 16.0, "world_bank_mli", "DT.ODA.ODAT.GN.ZS", 5.42),
    IndicatorSpec("CURRENT_ACCOUNT_GDP", "Current Account Balance (% GDP)", "P3_DEBT_SOVEREIGNTY", "D5", "% GDP", +1, -12.0, 2.0, "imf_weo_dbnomics", "BCA_NGDPD", -4.7),
    IndicatorSpec("FISCAL_SOV_INDEX", "Fiscal Sovereignty Self-Financing Ratio (FSI)", "P3_DEBT_SOVEREIGNTY", "D5", "ratio [0,100]", +1, 40.0, 96.0, "dgb_budget_mali", "MSGDI.FSI.PCT", 73.8),

    # --- D6: Employment, Unemployment, Youth NEET & Labor Quality (10) ---
    IndicatorSpec("UEM_ILO_TOTAL", "Headline Unemployment Rate (ILO Strict)", "P4_LABOR_HUMAN_DEV", "D6", "% labor force", -1, 1.5, 18.0, "world_bank_mli", "SL.UEM.TOTL.ZS", 2.831),
    IndicatorSpec("UEM_YOUTH_15_24", "Youth Unemployment Rate (Ages 15-24)", "P4_LABOR_HUMAN_DEV", "D6", "% youth LF", -1, 2.0, 28.0, "world_bank_mli", "SL.UEM.1524.ZS", 3.877),
    IndicatorSpec("YOUTH_NEET_RATE", "Youth Not in Employment, Education or Training (NEET)", "P4_LABOR_HUMAN_DEV", "D6", "% youth", -1, 8.0, 48.0, "world_bank_mli", "SL.UEM.NEET.ZS", 30.122),
    IndicatorSpec("VULNERABLE_EMPL", "Vulnerable / Informal Subsistence Employment", "P4_LABOR_HUMAN_DEV", "D6", "% employed", -1, 25.0, 92.0, "world_bank_mli", "SL.EMP.VULN.ZS", 75.76),
    IndicatorSpec("WAGE_SALARIED_EMPL", "Formal Wage & Salaried Workers Share", "P4_LABOR_HUMAN_DEV", "D6", "% employed", +1, 8.0, 65.0, "world_bank_mli", "SL.EMP.WORK.ZS", 24.24),
    IndicatorSpec("LF_PARTICIPATION", "Labor Force Participation Rate (15+)", "P4_LABOR_HUMAN_DEV", "D6", "% pop 15+", +1, 48.0, 78.0, "world_bank_mli", "SL.TLF.CACT.ZS", 67.036),
    IndicatorSpec("EMPL_IND_SHARE", "Industrial & Extractive Sector Employment Share", "P4_LABOR_HUMAN_DEV", "D6", "% employed", +1, 4.0, 25.0, "world_bank_mli", "SL.IND.EMPL.ZS", 8.59),
    IndicatorSpec("EMPL_SRV_SHARE", "Services Sector Employment Share", "P4_LABOR_HUMAN_DEV", "D6", "% employed", +1, 15.0, 55.0, "world_bank_mli", "SL.SRV.EMPL.ZS", 28.396),
    IndicatorSpec("ONEF_ANPE_PLACEMENT", "ONEF/ANPE Formal Job Placement & Vocational Absorption", "P4_LABOR_HUMAN_DEV", "D6", "index [0,100]", +1, 15.0, 85.0, "onef_mali", "ONEF.ANPE.ABS", 41.2),
    IndicatorSpec("MINING_LOCAL_WORKFORCE", "National Share of Formal Mining Workforce (Loi 2023-041)", "P4_LABOR_HUMAN_DEV", "D6", "% mining jobs", +1, 70.0, 98.0, "itie_mali", "ITIE.NAT.WORKFORCE", 93.4),

    # --- D7: Human Development, Education & Health (5) ---
    IndicatorSpec("UNDP_HDI", "UNDP Human Development Index (HDI)", "P4_LABOR_HUMAN_DEV", "D7", "index [0,1]", +1, 0.25, 0.75, "undp_hdr25", "hdi", 0.419),
    IndicatorSpec("UNDP_IHDI", "Inequality-Adjusted HDI (IHDI)", "P4_LABOR_HUMAN_DEV", "D7", "index [0,1]", +1, 0.18, 0.65, "undp_hdr25", "ihdi", 0.281),
    IndicatorSpec("LIFE_EXPECTANCY", "Life Expectancy at Birth", "P4_LABOR_HUMAN_DEV", "D7", "years", +1, 50.0, 75.0, "world_bank_mli", "SP.DYN.LE00.IN", 60.675),
    IndicatorSpec("PRIMARY_ENROLL", "Primary School Gross Enrollment Ratio", "P4_LABOR_HUMAN_DEV", "D7", "% gross", +1, 45.0, 105.0, "world_bank_mli", "SE.PRM.ENRR", 72.8),
    IndicatorSpec("GENDER_INEQ_GII", "UNDP Gender Inequality Index (GII)", "P4_LABOR_HUMAN_DEV", "D7", "index [0,1]", -1, 0.25, 0.75, "undp_hdr25", "gii", 0.612),

    # --- D8: Poverty Reduction, Food Security & Infrastructure (4) ---
    IndicatorSpec("NATIONAL_POVERTY", "National Poverty Headcount (INSTAT EMOP)", "P4_LABOR_HUMAN_DEV", "D8", "% pop", -1, 15.0, 60.0, "instat_mali", "SI.POV.NAHC", 44.6),
    IndicatorSpec("FOOD_PROD_INDEX", "Food Production Index (2014-2016 = 100)", "P4_LABOR_HUMAN_DEV", "D8", "index", +1, 80.0, 145.0, "world_bank_mli", "AG.PRD.FOOD.XD", 118.5),
    IndicatorSpec("BASIC_WATER_ACCESS", "Basic Drinking Water Service Access", "P4_LABOR_HUMAN_DEV", "D8", "% pop", +1, 50.0, 98.0, "world_bank_mli", "SH.H2O.BASW.ZS", 83.2),
    IndicatorSpec("INTERNET_USERS", "Individuals Using the Internet", "P4_LABOR_HUMAN_DEV", "D8", "% pop", +1, 5.0, 75.0, "world_bank_mli", "IT.NET.USER.ZS", 34.5),
)

assert len(MSGDI_60_CATALOG) == 60, f"Expected 60 indicators, found {len(MSGDI_60_CATALOG)}"

# ---------------------------------------------------------------------------
# Locked 5-Analyst Model Roster + Delphi Chair (Strictly Zero Vertex/Gemini)
# ---------------------------------------------------------------------------
ANALYST_ROSTER: Tuple[AnalystModelSpec, ...] = (
    AnalystModelSpec(
        slot_id="analyst_1_kalman",
        analyst_title="Institutional State-Space Econometrician",
        provider="adaption",
        model_id="gemma-4-31b-it",
        fallback_provider="nvidia",
        fallback_model_id="nvidia/nemotron-3.5-lightning-30b-a3b",
        math_model_key="model_a_state_space",
        math_model_title="Model A: Kaufmann-Kraay-Durbin-Koopman Dynamic State-Space Latent Governance Filter",
    ),
    AnalystModelSpec(
        slot_id="analyst_2_hartwick",
        analyst_title="Extractive Sovereignty & Hartwick Resource Theorist",
        provider="nvidia",
        model_id="mistralai/mistral-large-4-1t-a52b",
        fallback_provider="adaption",
        fallback_model_id="deepseek-v4-flash",
        math_model_key="model_b_hartwick_mining",
        math_model_title="Model B: Sovereign Hartwick-Solow, 35% Mining Code Capture & Genuine Savings Model",
    ),
    AnalystModelSpec(
        slot_id="analyst_3_bvg_audit",
        analyst_title="BVG Public Audit & Deterrence Strategist",
        provider="adaption",
        model_id="qwen3.8-27b",
        fallback_provider="nvidia",
        fallback_model_id="nvidia/nemotron-3.5-lightning-30b-a3b",
        math_model_key="model_c_bvg_deterrence",
        math_model_title="Model C: Becker-Olken Audit Deterrence & BVG Fiscal Leakage Recovery Model",
    ),
    AnalystModelSpec(
        slot_id="analyst_4_dea_labor",
        analyst_title="Pareto Efficiency & Labor Absorption Analyst",
        provider="nvidia",
        model_id="nvidia/nemotron-3-ultra-550b-a55b",
        fallback_provider="adaption",
        fallback_model_id="gemma-4-31b-it",
        math_model_key="model_d_dea_labor",
        math_model_title="Model D: CCR-DEA Pareto Governance Frontier & Formal Youth/NEET Absorption Model",
    ),
    AnalystModelSpec(
        slot_id="analyst_5_debt_sovereignty",
        analyst_title="Sovereign Debt & Fiscal-Monetary Autonomy Specialist",
        provider="adaption",
        model_id="glm-5.3-flash",
        fallback_provider="nvidia",
        fallback_model_id="stepfun-ai/step-5-preview",
        math_model_key="model_e_bohn_debt",
        math_model_title="Model E: Bohn-Brautigam Sovereign Debt Dynamics, UEMOA Rollover & Aid-Crowd-Out Model",
    ),
)

DELPHI_CHAIR_SPEC = AnalystModelSpec(
    slot_id="delphi_chair_arbiter",
    analyst_title="Delphi Panel Chair & Condorcet Synthesis Arbiter",
    provider="nvidia",
    model_id="nvidia/nemotron-3.5-super-vl-120b-a12b",
    fallback_provider="nvidia",
    fallback_model_id="mistralai/mistral-large-4-1t-a52b",
    math_model_key="delphi_cooke_degroot_kemeny",
    math_model_title="Cooke-Weighted DeGroot-LogOP Delphi & Kemeny-Young Condorcet Aggregator",
)

for _spec in (*ANALYST_ROSTER, DELPHI_CHAIR_SPEC):
    assert_no_vertex_gemini(_spec.provider, _spec.model_id)
    assert_no_vertex_gemini(_spec.fallback_provider, _spec.fallback_model_id)

CANDIDATE_PATHWAYS: Tuple[PolicyPathwaySpec, ...] = (
    PolicyPathwaySpec(
        "P1_AUDIT_FIRST_SOVEREIGN_FUND",
        "Pathway I: BVG Enforcement Surge + Ring-Fenced Lithium/Gold Sovereign Capital & Youth Vocational Fund",
        "Expand BVG/ARMDS pre-disbursement audit coverage above the Becker-Olken deterrence threshold while channeling Loi 2023-040 35% mining revenues into solar/grid capacity (EDM-SA turnaround) and ONEF/ANPE agro-industrial apprenticeships.",
        audit_intensity_boost=0.22,
        mining_capture_target=0.35,
        domestic_tax_lift_pct_gdp=2.4,
        formal_job_reinvestment_share=0.38,
    ),
    PolicyPathwaySpec(
        "P2_EXTRACTIVE_MAX_FISCAL_PUSH",
        "Pathway II: Aggressive Extractive Fiscal Maximization Without Institutional Audit Reform",
        "Maximize immediate statutory mining royalties and UEMOA domestic BAT/OAT bond issuance without expanding BVG audit deterrence, judicial recovery, or EDM-SA energy governance.",
        audit_intensity_boost=0.02,
        mining_capture_target=0.35,
        domestic_tax_lift_pct_gdp=1.1,
        formal_job_reinvestment_share=0.14,
    ),
    PolicyPathwaySpec(
        "P3_CONCESSIONAL_AID_RELIANCE",
        "Pathway III: External Grant & Concessional Debt Reliance With Low Mining Capture",
        "Revert toward 2019-era lower extractive capture (20%) and higher external ODA dependency to cushion fiscal deficits while deferring domestic tax base broadening.",
        audit_intensity_boost=0.08,
        mining_capture_target=0.20,
        domestic_tax_lift_pct_gdp=0.3,
        formal_job_reinvestment_share=0.20,
    ),
    PolicyPathwaySpec(
        "P4_BALANCED_DEBT_STABILIZATION_PACT",
        "Pathway IV: Negotiated Mining Stability + Digital Tax Broadening & UEMOA Rollover Lengthening",
        "Pair negotiated 30-35% Loi 2023-040 mining conventions (restoring gold output toward 58t alongside Goulamina/Bougouni lithium) with DGI digital tax mobilization (+2.0% GDP), BVG follow-up enforcement, and retiring costly short-term BAT bills.",
        audit_intensity_boost=0.17,
        mining_capture_target=0.32,
        domestic_tax_lift_pct_gdp=2.1,
        formal_job_reinvestment_share=0.32,
    ),
)
