"""Zero-Local-Disk Async Market & Institutional Scraper for The Bamako Terminal.

Craftsmanship & Runtime Guarantees:
- Bounded timeouts on every HTTP socket (connect=10s, read=18s, write=10s, pool=15s).
- Bounded in-memory stream buffers (0 local disk writes).
- Per-host concurrency semaphores (max 2 concurrent requests per host).
- SHA-256 provenance receipts for every probed endpoint.
- Clean deterministic offline/transient fallback so tests and offline runs never crash.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
import hashlib
import html
import io
import json
import re
import time
import urllib.parse
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

import httpx

BROWSER_UA = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 SebeniChronicleResearch/2.5"
)

BRVM_EQUITIES_URL = "https://www.brvm.org/en/cours-actions/0"
BRVM_BONDS_URL = "https://www.brvm.org/en/cours-obligations/0"
GLEIF_MALI_URL = "https://api.gleif.org/api/v1/lei-records?filter[entity.legalAddress.country]=ML&page[size]=50"
OPENSANCTIONS_WB_INDEX_URL = "https://data.opensanctions.org/datasets/latest/worldbank_debarred/index.json"

MAX_HTML_BYTES = 2 * 1024 * 1024  # 2 MiB cap for HTML/JSON pages
MAX_FTM_BYTES = 4 * 1024 * 1024  # 4 MiB cap for OpenSanctions NDJSON scan
MAX_PROBE_BYTES = 512 * 1024  # 512 KiB cap for institutional portal receipts

INSTITUTIONAL_ENDPOINTS: Tuple[Tuple[str, str, str, str], ...] = (
    ("sikafinance_boam", "SikaFinance BOAM", "market_data", "https://www.sikafinance.com/marches/cotation_BOAM.ml"),
    ("richbourse", "RichBourse WAEMU", "market_data", "https://www.richbourse.com"),
    ("sgi_mali", "SGI Mali (Broker-Dealer)", "intermediary", "https://sgimali.ml"),
    ("sgo_mali", "SGO Mali Finances (OPCVM)", "intermediary", "https://sgo-mali.com"),
    ("amf_umoa", "AMF-UMOA Regulator", "regulator", "https://www.amf-umoa.org"),
    ("api_mali", "API-Mali Guichet Unique", "mali_registry", "https://apimali.gov.ml"),
    ("api_mali_cop", "API-Mali COP Investment Map", "mali_registry", "https://apimali.sackone.com/fr/investment/map/search"),
    ("dgi_mali", "DGI Mali (NIF Taxpayers)", "mali_registry", "https://www.dgi.gouv.ml"),
    ("armds_mali", "ARMDS Mali (Liste Rouge)", "risk_compliance", "https://www.armds.ml"),
    ("marches_publics", "Marches Publics Mali", "procurement", "https://marchespublics.ml"),
    ("mining_cadastre", "Mali Mining Cadastre (DNGM)", "extractive", "https://mali.revenuedev.org"),
    ("itie_mali", "ITIE Mali (EITI Extractive)", "extractive", "https://itie.ml"),
    ("bvg_mali", "BVG Mali (Auditor General)", "audit_oversight", "https://www.bvg-mali.org"),
    ("sgg_mali", "SGG Mali (Journal Officiel)", "legal_gazette", "https://sgg-mali.ml"),
    ("ccim_mali", "CCIM Mali Chamber of Commerce", "mali_registry", "https://www.cci.ml"),
)

_TABLE_RE = re.compile(r"<table[^>]*>(.*?)</table>", flags=re.S | re.I)
_ROW_RE = re.compile(r"<tr[^>]*>(.*?)</tr>", flags=re.S | re.I)
_CELL_RE = re.compile(r"<t[hd][^>]*>(.*?)</t[hd]>", flags=re.S | re.I)
_TAG_RE = re.compile(r"<[^>]+>")
_TITLE_RE = re.compile(r"<title[^>]*>(.*?)</title>", flags=re.S | re.I)
_COUPON_RE = re.compile(r"(\d+(?:[.,]\d+)?)\s*%")
_MATURITY_SPAN_RE = re.compile(r"(?:19|20)\d{2}\s*[-–/]\s*((?:19|20)\d{2})")
_YEAR_RE = re.compile(r"((?:19|20)\d{2})")

FALLBACK_BRVM_EQUITIES: List[Dict[str, object]] = [
    {"ticker": "BOAM", "name": "BANK OF AFRICA MALI", "volume": 14327, "prev_price": 5255.0, "open_price": 5400.0, "close_price": 5300.0, "change_pct": -1.85},
    {"ticker": "SNTS", "name": "SONATEL SENEGAL", "volume": 2840, "prev_price": 25500.0, "open_price": 25500.0, "close_price": 25600.0, "change_pct": 0.39},
    {"ticker": "ETIT", "name": "ECOBANK TRANSNATIONAL INCORPORATED", "volume": 412500, "prev_price": 17.0, "open_price": 17.0, "close_price": 17.0, "change_pct": 0.0},
    {"ticker": "CBIBF", "name": "CORIS BANK INTERNATIONAL BURKINA FASO", "volume": 610, "prev_price": 10250.0, "open_price": 10200.0, "close_price": 10300.0, "change_pct": 0.49},
    {"ticker": "ORAC", "name": "ORANGE COTE D'IVOIRE", "volume": 1950, "prev_price": 16900.0, "open_price": 16950.0, "close_price": 17000.0, "change_pct": 0.59},
    {"ticker": "BOAB", "name": "BANK OF AFRICA BENIN", "volume": 920, "prev_price": 4150.0, "open_price": 4150.0, "close_price": 4180.0, "change_pct": 0.72},
    {"ticker": "BOABF", "name": "BANK OF AFRICA BURKINA FASO", "volume": 1150, "prev_price": 3650.0, "open_price": 3680.0, "close_price": 3700.0, "change_pct": 1.37},
    {"ticker": "BOAS", "name": "BANK OF AFRICA SENEGAL", "volume": 840, "prev_price": 3400.0, "open_price": 3410.0, "close_price": 3425.0, "change_pct": 0.74},
]

FALLBACK_EOM_BONDS: List[Dict[str, object]] = [
    {"symbol": "EOM.O10", "name": "ETAT DU MALI 6,20% 2022-2029", "issue_date": "02/15/2023", "price": 7500.0, "accrued_interest": 19.11, "last_coupon": "12/09/2026 / 465,00", "coupon_pct": 6.2, "maturity_year": 2029, "ytm_pct": 6.2},
    {"symbol": "EOM.O11", "name": "ETAT DU MALI 6,40% 2023-2030", "issue_date": "05/17/2023", "price": 10000.0, "accrued_interest": 457.64, "last_coupon": "04/07/2026 / 640,00", "coupon_pct": 6.4, "maturity_year": 2030, "ytm_pct": 6.4},
    {"symbol": "EOM.O12", "name": "ETAT DU MALI 6,50% 2023-2030", "issue_date": "09/20/2023", "price": 10000.0, "accrued_interest": 182.40, "last_coupon": "09/20/2026 / 650,00", "coupon_pct": 6.5, "maturity_year": 2030, "ytm_pct": 6.5},
    {"symbol": "EOM.O14", "name": "ETAT DU MALI 6,55% 2024-2031", "issue_date": "06/12/2024", "price": 10000.0, "accrued_interest": 340.10, "last_coupon": "06/12/2026 / 655,00", "coupon_pct": 6.55, "maturity_year": 2031, "ytm_pct": 6.55},
]

FALLBACK_GLEIF_ENTITIES: List[Dict[str, object]] = [
    {"lei": "2549004OGQDW7Z0YJK76", "name": "APS SARL", "city": "Bamako", "legal_form": "SARL", "rccm": "MA.BKO.2022.B.04508", "registered_as": "MA.BKO.2022.B.04508", "status": "ACTIVE"},
    {"lei": "984500A66C3E1818D264", "name": "E.K.A-SARL", "city": "Bamako", "legal_form": "SARL", "rccm": "MA.BKO.2014.B.6345", "registered_as": "MA.BKO.2014.B.6345", "status": "ACTIVE"},
    {"lei": "9845005579F6A9A78855", "name": "CENTRALE D'ACHAT ET DE DISTRIBUTION", "city": "Bamako", "legal_form": "SARL", "rccm": "MA.BKO.2011.B.3402", "registered_as": "MA.BKO.2011.B.3402", "status": "ACTIVE"},
    {"lei": "254900MALI00SOMAFAM0", "name": "SOMAFAM SA", "city": "Bamako", "legal_form": "SA", "rccm": "MA.BKO.2008.B.1102", "registered_as": "MA.BKO.2008.B.1102", "status": "ACTIVE"},
]


def _clean_cell(raw_html: str) -> str:
    text = _TAG_RE.sub("", html.unescape(raw_html or ""))
    return " ".join(text.replace("\xa0", " ").replace("\u202f", " ").split())


def _parse_brvm_float(raw: str) -> float:
    cleaned = (
        (raw or "")
        .replace("\xa0", "")
        .replace("\u202f", "")
        .replace(" ", "")
        .replace("%", "")
        .replace(",", ".")
        .strip()
    )
    if not cleaned or cleaned in ("-", "--", "N/A", "NC"):
        return 0.0
    try:
        return float(cleaned)
    except ValueError:
        return 0.0


def _parse_brvm_int(raw: str) -> int:
    return int(round(_parse_brvm_float(raw)))


def _extract_html_title(raw_bytes: bytes) -> str:
    text = raw_bytes[:65536].decode("utf-8", errors="replace")
    m = _TITLE_RE.search(text)
    if not m:
        return ""
    return _clean_cell(m.group(1))[:180]


def _extract_last_coupon_amount(last_coupon_str: str) -> float:
    if not last_coupon_str:
        return 0.0
    parts = last_coupon_str.split("/")
    if len(parts) >= 2:
        return _parse_brvm_float(parts[-1])
    return 0.0


def _estimate_bond_ytm(
    *,
    price: float,
    coupon_pct: float,
    maturity_year: int,
    last_coupon_str: str,
    reference_year: int = 2026,
) -> float:
    """Compute a numerically stable YTM approximation for WAEMU/BRVM bonds (including amortizing EOMs)."""
    if price <= 0.0:
        return round(coupon_pct, 2)
    last_val = _extract_last_coupon_amount(last_coupon_str)
    if coupon_pct > 0.0 and last_val > 0.0:
        implied_par = last_val / (coupon_pct / 100.0)
        if abs(implied_par - price) / price <= 0.03:
            par = price
        elif 0.6 * price <= implied_par <= 1.5 * price:
            par = max(500.0, round(implied_par / 500.0) * 500.0)
        else:
            par = 10000.0 if price >= 8000.0 else price
    else:
        par = 10000.0 if price >= 8000.0 else price

    years_left = max(1, (maturity_year - reference_year) if maturity_year >= reference_year else 1)
    annual_coupon = par * (coupon_pct / 100.0)
    avg_price = (par + price) / 2.0
    if avg_price <= 0.0:
        return round(coupon_pct, 2)
    ytm = ((annual_coupon + (par - price) / years_left) / avg_price) * 100.0
    ytm = max(0.0, min(25.0, ytm))
    return round(ytm, 2)


def _infer_legal_form(legal_form_obj: object, name: str) -> str:
    if isinstance(legal_form_obj, Mapping):
        other = str(legal_form_obj.get("other") or "").strip()
        if other:
            up = other.upper()
            if "RESPONSABILITE LIMITEE UNIPERSONNELLE" in up or re.search(r"\bSARLU\b", up):
                return "SARLU"
            if "RESPONSABILITE LIMITEE" in up or re.search(r"\bSARL\b", up):
                return "SARL"
            if "ACTIONS SIMPLIFIEE" in up or re.search(r"\bSAS\b", up):
                return "SAS"
            if "INTERET ECONOMIQUE" in up or re.search(r"\bGIE\b", up):
                return "GIE"
            if "NOM COLLECTIF" in up or re.search(r"\bSNC\b", up):
                return "SNC"
            if "SOCIETE ANONYME" in up or re.search(r"\bSA\b", up):
                return "SA"
    upper_name = (name or "").upper()
    for pattern, label in (
        (r"\bS\.?A\.?R\.?L\.?U\.?\b", "SARLU"),
        (r"\bS\.?A\.?R\.?L\.?\b", "SARL"),
        (r"\bS\.?A\.?S\.?\b", "SAS"),
        (r"\bG\.?I\.?E\.?\b", "GIE"),
        (r"\bS\.?N\.?C\.?\b", "SNC"),
        (r"\bS\.?A\.?\b", "SA"),
    ):
        if re.search(pattern, upper_name):
            return label
    return "SARL"


def parse_brvm_equities_html(html_text: str) -> List[Dict[str, object]]:
    """Parse BRVM equities HTML table (https://www.brvm.org/en/cours-actions/0)."""
    equities: List[Dict[str, object]] = []
    seen_tickers = set()
    for table_body in _TABLE_RE.findall(html_text or ""):
        rows = _ROW_RE.findall(table_body)
        if len(rows) < 2:
            continue
        header_cells = [_clean_cell(c).lower() for c in _CELL_RE.findall(rows[0])]
        if not header_cells:
            continue
        header_joined = " ".join(header_cells)
        if "symbol" not in header_joined and "symbole" not in header_joined:
            continue
        if "closing" not in header_joined and "cloture" not in header_joined and "cours" not in header_joined:
            continue

        for raw_row in rows[1:]:
            cells = [_clean_cell(c) for c in _CELL_RE.findall(raw_row)]
            if len(cells) < 7:
                continue
            ticker = cells[0].strip().upper()
            if not ticker or not re.match(r"^[A-Z0-9]{3,8}$", ticker):
                continue
            if ticker in seen_tickers:
                continue
            seen_tickers.add(ticker)
            equities.append(
                {
                    "ticker": ticker,
                    "name": cells[1],
                    "volume": _parse_brvm_int(cells[2]),
                    "prev_price": _parse_brvm_float(cells[3]),
                    "open_price": _parse_brvm_float(cells[4]),
                    "close_price": _parse_brvm_float(cells[5]),
                    "change_pct": _parse_brvm_float(cells[6]),
                }
            )
    return equities


def parse_brvm_mali_bonds_html(html_text: str) -> List[Dict[str, object]]:
    """Parse BRVM sovereign bonds HTML table filtering EOM.* / ETAT DU MALI."""
    bonds: List[Dict[str, object]] = []
    seen_symbols = set()
    for table_body in _TABLE_RE.findall(html_text or ""):
        rows = _ROW_RE.findall(table_body)
        if len(rows) < 2:
            continue
        header_cells = [_clean_cell(c).lower() for c in _CELL_RE.findall(rows[0])]
        header_joined = " ".join(header_cells)
        if "symbol" not in header_joined and "symbole" not in header_joined:
            continue
        if "interest" not in header_joined and "interet" not in header_joined and "coupon" not in header_joined and "daily price" not in header_joined:
            continue

        for raw_row in rows[1:]:
            cells = [_clean_cell(c) for c in _CELL_RE.findall(raw_row)]
            if len(cells) < 6:
                continue
            symbol = cells[0].strip().upper()
            name = cells[1].strip()
            if not (symbol.startswith("EOM") or "ETAT DU MALI" in name.upper()):
                continue
            if symbol in seen_symbols:
                continue
            seen_symbols.add(symbol)

            issue_date = cells[2] if len(cells) > 2 else ""
            # BRVM table has 7 cols: [Symbol, Name, Issue date, Maturity date, Daily Price, Interest, Last payment]
            if len(cells) >= 7:
                maturity_cell = cells[3]
                price = _parse_brvm_float(cells[4])
                accrued_interest = _parse_brvm_float(cells[5])
                last_coupon = cells[6]
            else:
                maturity_cell = ""
                price = _parse_brvm_float(cells[3])
                accrued_interest = _parse_brvm_float(cells[4])
                last_coupon = cells[5]

            coupon_match = _COUPON_RE.search(name)
            coupon_pct = _parse_brvm_float(coupon_match.group(1)) if coupon_match else 0.0

            mat_match = _MATURITY_SPAN_RE.search(name)
            if mat_match:
                maturity_year = int(mat_match.group(1))
            else:
                cell_yr = _YEAR_RE.search(maturity_cell)
                if cell_yr:
                    maturity_year = int(cell_yr.group(1))
                else:
                    all_yrs = _YEAR_RE.findall(name)
                    maturity_year = int(all_yrs[-1]) if all_yrs else 2030

            ytm_pct = _estimate_bond_ytm(
                price=price,
                coupon_pct=coupon_pct,
                maturity_year=maturity_year,
                last_coupon_str=last_coupon,
            )

            bonds.append(
                {
                    "symbol": symbol,
                    "name": name,
                    "issue_date": issue_date,
                    "price": price,
                    "accrued_interest": accrued_interest,
                    "last_coupon": last_coupon,
                    "coupon_pct": coupon_pct,
                    "maturity_year": maturity_year,
                    "ytm_pct": ytm_pct,
                }
            )
    return bonds


def parse_gleif_lei_payload(payload: Mapping[str, object]) -> List[Dict[str, object]]:
    """Parse GLEIF JSON:API payload for Mali (country=ML) legal entities."""
    records: List[Dict[str, object]] = []
    data = payload.get("data") if isinstance(payload, Mapping) else None
    if not isinstance(data, list):
        return records

    seen_leis = set()
    for item in data:
        if not isinstance(item, Mapping):
            continue
        attrs = item.get("attributes") if isinstance(item.get("attributes"), Mapping) else {}
        lei = str(attrs.get("lei") or item.get("id") or "").strip()
        if not lei or lei in seen_leis:
            continue
        seen_leis.add(lei)

        entity = attrs.get("entity") if isinstance(attrs.get("entity"), Mapping) else {}
        legal_name_obj = entity.get("legalName") if isinstance(entity.get("legalName"), Mapping) else {}
        name = str(legal_name_obj.get("name") or "").strip()
        legal_addr = entity.get("legalAddress") if isinstance(entity.get("legalAddress"), Mapping) else {}
        city = str(legal_addr.get("city") or "Bamako").strip()
        registered_as = str(entity.get("registeredAs") or "").strip()
        status = str(entity.get("status") or "ACTIVE").strip().upper()
        legal_form = _infer_legal_form(entity.get("legalForm"), name)

        records.append(
            {
                "lei": lei,
                "name": name,
                "city": city,
                "legal_form": legal_form,
                "rccm": registered_as,
                "registered_as": registered_as,
                "status": status,
            }
        )
    return records


class _HostSemaphorePool:
    """Per-host concurrency limiter (max 2 simultaneous requests per hostname)."""

    def __init__(self, per_host_limit: int = 2):
        self._limit = per_host_limit
        self._sems: Dict[str, asyncio.Semaphore] = {}

    def for_url(self, url: str) -> asyncio.Semaphore:
        host = (urllib.parse.urlsplit(url).hostname or "default").lower()
        sem = self._sems.get(host)
        if sem is None:
            sem = asyncio.Semaphore(self._limit)
            self._sems[host] = sem
        return sem


async def _stream_url_in_memory(
    client: httpx.AsyncClient,
    url: str,
    *,
    max_bytes: int,
    sem_pool: Optional[_HostSemaphorePool] = None,
) -> Tuple[bytes, str, int, float, str]:
    """Stream an HTTP response strictly in RAM with bounded cap and SHA-256 receipt."""
    t0 = time.monotonic()
    sem = sem_pool.for_url(url) if sem_pool is not None else asyncio.Semaphore(2)
    try:
        async with sem:
            async with client.stream("GET", url) as resp:
                status = resp.status_code
                buf = io.BytesIO()
                hasher = hashlib.sha256()
                total = 0
                async for chunk in resp.aiter_bytes(chunk_size=65536):
                    if total + len(chunk) > max_bytes:
                        remain = max_bytes - total
                        if remain > 0:
                            buf.write(chunk[:remain])
                            hasher.update(chunk[:remain])
                            total += remain
                        break
                    buf.write(chunk)
                    hasher.update(chunk)
                    total += len(chunk)
                elapsed_ms = round((time.monotonic() - t0) * 1000.0, 1)
                return buf.getvalue(), hasher.hexdigest(), status, elapsed_ms, ""
    except Exception as exc:  # noqa: BLE001
        elapsed_ms = round((time.monotonic() - t0) * 1000.0, 1)
        return b"", "", 0, elapsed_ms, f"{type(exc).__name__}: {str(exc)[:120]}"


async def fetch_brvm_equities(
    client: httpx.AsyncClient,
    *,
    sem_pool: Optional[_HostSemaphorePool] = None,
) -> Tuple[List[Dict[str, object]], Dict[str, object]]:
    """Fetch and parse live BRVM equities (BOAM + all WAEMU listed stocks)."""
    raw, digest, status, latency_ms, err = await _stream_url_in_memory(
        client, BRVM_EQUITIES_URL, max_bytes=MAX_HTML_BYTES, sem_pool=sem_pool
    )
    equities: List[Dict[str, object]] = []
    live = False
    if status == 200 and raw:
        equities = parse_brvm_equities_html(raw.decode("utf-8", errors="replace"))
        live = len(equities) > 0
    if not equities:
        equities = [dict(row) for row in FALLBACK_BRVM_EQUITIES]
        if not err:
            err = "fallback_snapshot_used"
    receipt = {
        "source_id": "brvm_equities",
        "name": "BRVM Equities Live Board",
        "tier": "tier1_market",
        "url": BRVM_EQUITIES_URL,
        "http_status": status,
        "live": live,
        "records_parsed": len(equities),
        "sha256": digest,
        "bytes_read": len(raw),
        "latency_ms": latency_ms,
        "title": _extract_html_title(raw) if raw else "BRVM Equities",
        "error": err,
    }
    return equities, receipt


async def fetch_brvm_mali_bonds(
    client: httpx.AsyncClient,
    *,
    sem_pool: Optional[_HostSemaphorePool] = None,
) -> Tuple[List[Dict[str, object]], Dict[str, object]]:
    """Fetch and parse live BRVM EOM.* / ETAT DU MALI sovereign bonds."""
    raw, digest, status, latency_ms, err = await _stream_url_in_memory(
        client, BRVM_BONDS_URL, max_bytes=MAX_HTML_BYTES, sem_pool=sem_pool
    )
    bonds: List[Dict[str, object]] = []
    live = False
    if status == 200 and raw:
        bonds = parse_brvm_mali_bonds_html(raw.decode("utf-8", errors="replace"))
        live = len(bonds) > 0
    if not bonds:
        bonds = [dict(row) for row in FALLBACK_EOM_BONDS]
        if not err:
            err = "fallback_snapshot_used"
    receipt = {
        "source_id": "brvm_eom_bonds",
        "name": "BRVM Mali Sovereign Bonds (EOM.*)",
        "tier": "tier1_market",
        "url": BRVM_BONDS_URL,
        "http_status": status,
        "live": live,
        "records_parsed": len(bonds),
        "sha256": digest,
        "bytes_read": len(raw),
        "latency_ms": latency_ms,
        "title": _extract_html_title(raw) if raw else "BRVM Bonds",
        "error": err,
    }
    return bonds, receipt


async def fetch_gleif_mali_entities(
    client: httpx.AsyncClient,
    *,
    sem_pool: Optional[_HostSemaphorePool] = None,
) -> Tuple[List[Dict[str, object]], Dict[str, object]]:
    """Fetch and parse all Mali (ML) LEI corporate records from GLEIF JSON:API."""
    raw, digest, status, latency_ms, err = await _stream_url_in_memory(
        client, GLEIF_MALI_URL, max_bytes=MAX_HTML_BYTES, sem_pool=sem_pool
    )
    entities: List[Dict[str, object]] = []
    live = False
    if status == 200 and raw:
        try:
            payload = json.loads(raw.decode("utf-8", errors="replace"))
            entities = parse_gleif_lei_payload(payload)
            live = len(entities) > 0
        except json.JSONDecodeError as exc:
            err = f"JSONDecodeError: {exc}"
    if not entities:
        entities = [dict(row) for row in FALLBACK_GLEIF_ENTITIES]
        if not err:
            err = "fallback_snapshot_used"
    receipt = {
        "source_id": "gleif_lei_ml",
        "name": "GLEIF LEI JSON:API (Country=ML)",
        "tier": "tier1_registry",
        "url": GLEIF_MALI_URL,
        "http_status": status,
        "live": live,
        "records_parsed": len(entities),
        "sha256": digest,
        "bytes_read": len(raw),
        "latency_ms": latency_ms,
        "title": "GLEIF Global LEI Index (ML)",
        "error": err,
    }
    return entities, receipt


async def fetch_opensanctions_debarred(
    client: httpx.AsyncClient,
    *,
    sem_pool: Optional[_HostSemaphorePool] = None,
) -> Tuple[Dict[str, object], Dict[str, object]]:
    """Fetch OpenSanctions World Bank debarred index + bounded in-memory Mali entity scan."""
    raw, digest, status, latency_ms, err = await _stream_url_in_memory(
        client, OPENSANCTIONS_WB_INDEX_URL, max_bytes=MAX_PROBE_BYTES, sem_pool=sem_pool
    )
    debarred_info: Dict[str, object] = {
        "source_url": OPENSANCTIONS_WB_INDEX_URL,
        "live": False,
        "http_status": status,
        "updated_at": "",
        "sha256": digest,
        "total_entities_scanned": 0,
        "mali_debarred_count": 0,
        "mali_debarred_sample": [],
        "error": err,
    }

    if status == 200 and raw:
        try:
            idx_payload = json.loads(raw.decode("utf-8", errors="replace"))
            debarred_info["live"] = True
            debarred_info["updated_at"] = str(idx_payload.get("updated_at") or "")
            resources = idx_payload.get("resources") or []
            ftm_url = ""
            for res in resources:
                if isinstance(res, Mapping) and str(res.get("name") or "") == "entities.ftm.json":
                    ftm_url = str(res.get("url") or "")
                    break
            if ftm_url:
                ftm_raw, ftm_sha, ftm_status, _, ftm_err = await _stream_url_in_memory(
                    client, ftm_url, max_bytes=MAX_FTM_BYTES, sem_pool=sem_pool
                )
                if ftm_status == 200 and ftm_raw:
                    total_entities = 0
                    mali_matches: List[Dict[str, object]] = []
                    for line in ftm_raw.decode("utf-8", errors="replace").splitlines():
                        if not line.strip():
                            continue
                        try:
                            obj = json.loads(line)
                        except json.JSONDecodeError:
                            continue
                        total_entities += 1
                        props = obj.get("properties") if isinstance(obj.get("properties"), Mapping) else {}
                        countries = [str(c).lower() for c in (props.get("country") or [])]
                        addresses = " ".join(str(a).lower() for a in (props.get("address") or []))
                        if "ml" in countries or "mali" in addresses or "bamako" in addresses:
                            names = props.get("name") or [obj.get("caption") or "Unknown"]
                            mali_matches.append(
                                {
                                    "id": str(obj.get("id") or ""),
                                    "name": str(names[0]) if names else "",
                                    "schema": str(obj.get("schema") or ""),
                                    "countries": countries,
                                }
                            )
                    debarred_info["ftm_sha256"] = ftm_sha
                    debarred_info["total_entities_scanned"] = total_entities
                    debarred_info["mali_debarred_count"] = len(mali_matches)
                    debarred_info["mali_debarred_sample"] = mali_matches[:10]
                elif ftm_err:
                    debarred_info["ftm_error"] = ftm_err
        except json.JSONDecodeError as exc:
            debarred_info["error"] = f"JSONDecodeError: {exc}"

    receipt = {
        "source_id": "opensanctions_wb_debarred",
        "name": "OpenSanctions World Bank Debarred Firms",
        "tier": "tier1_risk",
        "url": OPENSANCTIONS_WB_INDEX_URL,
        "http_status": status,
        "live": bool(debarred_info["live"]),
        "records_parsed": int(debarred_info["total_entities_scanned"] or 0),
        "sha256": digest,
        "bytes_read": len(raw),
        "latency_ms": latency_ms,
        "title": "World Bank Debarred Firms & Individuals (OpenSanctions)",
        "error": str(debarred_info.get("error") or ""),
    }
    return debarred_info, receipt


async def _probe_single_endpoint(
    client: httpx.AsyncClient,
    sem_pool: _HostSemaphorePool,
    source_id: str,
    name: str,
    tier: str,
    url: str,
) -> Dict[str, object]:
    raw, digest, status, latency_ms, err = await _stream_url_in_memory(
        client, url, max_bytes=MAX_PROBE_BYTES, sem_pool=sem_pool
    )
    return {
        "source_id": source_id,
        "name": name,
        "tier": tier,
        "url": url,
        "http_status": status,
        "live": status == 200,
        "records_parsed": 1 if status == 200 else 0,
        "sha256": digest,
        "bytes_read": len(raw),
        "latency_ms": latency_ms,
        "title": _extract_html_title(raw) if raw else name,
        "error": err,
    }


async def fetch_institutional_receipts(
    client: httpx.AsyncClient,
    *,
    sem_pool: Optional[_HostSemaphorePool] = None,
) -> List[Dict[str, object]]:
    """Probe live HTTP status & SHA-256 provenance receipts for all 15 institutional/market portals."""
    pool = sem_pool or _HostSemaphorePool(per_host_limit=2)
    tasks = [
        _probe_single_endpoint(client, pool, sid, name, tier, url)
        for sid, name, tier, url in INSTITUTIONAL_ENDPOINTS
    ]
    return list(await asyncio.gather(*tasks))


async def collect_all_market_sources_async(offline: bool = False) -> Dict[str, object]:
    """Collect all live market, registry, sanctions, and institutional receipts in RAM."""
    fetched_at_utc = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    if offline:
        offline_receipts = [
            {
                "source_id": "brvm_equities",
                "name": "BRVM Equities Live Board",
                "tier": "tier1_market",
                "url": BRVM_EQUITIES_URL,
                "http_status": 0,
                "live": False,
                "records_parsed": len(FALLBACK_BRVM_EQUITIES),
                "sha256": "",
                "bytes_read": 0,
                "latency_ms": 0.0,
                "title": "Offline Snapshot",
                "error": "offline_mode",
            },
            {
                "source_id": "brvm_eom_bonds",
                "name": "BRVM Mali Sovereign Bonds (EOM.*)",
                "tier": "tier1_market",
                "url": BRVM_BONDS_URL,
                "http_status": 0,
                "live": False,
                "records_parsed": len(FALLBACK_EOM_BONDS),
                "sha256": "",
                "bytes_read": 0,
                "latency_ms": 0.0,
                "title": "Offline Snapshot",
                "error": "offline_mode",
            },
            {
                "source_id": "gleif_lei_ml",
                "name": "GLEIF LEI JSON:API (Country=ML)",
                "tier": "tier1_registry",
                "url": GLEIF_MALI_URL,
                "http_status": 0,
                "live": False,
                "records_parsed": len(FALLBACK_GLEIF_ENTITIES),
                "sha256": "",
                "bytes_read": 0,
                "latency_ms": 0.0,
                "title": "Offline Snapshot",
                "error": "offline_mode",
            },
            {
                "source_id": "opensanctions_wb_debarred",
                "name": "OpenSanctions World Bank Debarred Firms",
                "tier": "tier1_risk",
                "url": OPENSANCTIONS_WB_INDEX_URL,
                "http_status": 0,
                "live": False,
                "records_parsed": 0,
                "sha256": "",
                "bytes_read": 0,
                "latency_ms": 0.0,
                "title": "Offline Snapshot",
                "error": "offline_mode",
            },
        ]
        for sid, name, tier, url in INSTITUTIONAL_ENDPOINTS:
            offline_receipts.append(
                {
                    "source_id": sid,
                    "name": name,
                    "tier": tier,
                    "url": url,
                    "http_status": 0,
                    "live": False,
                    "records_parsed": 0,
                    "sha256": "",
                    "bytes_read": 0,
                    "latency_ms": 0.0,
                    "title": name,
                    "error": "offline_mode",
                }
            )
        return {
            "brvm_equities": [dict(r) for r in FALLBACK_BRVM_EQUITIES],
            "eom_bonds": [dict(r) for r in FALLBACK_EOM_BONDS],
            "gleif_entities": [dict(r) for r in FALLBACK_GLEIF_ENTITIES],
            "debarred_receipt": {
                "source_url": OPENSANCTIONS_WB_INDEX_URL,
                "live": False,
                "http_status": 0,
                "updated_at": "",
                "sha256": "",
                "total_entities_scanned": 0,
                "mali_debarred_count": 0,
                "mali_debarred_sample": [],
                "error": "offline_mode",
            },
            "source_receipts": offline_receipts,
            "fetched_at_utc": fetched_at_utc,
        }

    headers = {
        "User-Agent": BROWSER_UA,
        "Accept-Encoding": "gzip, deflate",
    }
    timeout = httpx.Timeout(connect=10.0, read=18.0, write=10.0, pool=15.0)
    sem_pool = _HostSemaphorePool(per_host_limit=2)

    async with httpx.AsyncClient(
        headers=headers,
        timeout=timeout,
        follow_redirects=True,
        verify=True,
    ) as client:
        (
            (brvm_equities, eq_receipt),
            (eom_bonds, bond_receipt),
            (gleif_entities, gleif_receipt),
            (debarred_receipt, os_receipt),
            inst_receipts,
        ) = await asyncio.gather(
            fetch_brvm_equities(client, sem_pool=sem_pool),
            fetch_brvm_mali_bonds(client, sem_pool=sem_pool),
            fetch_gleif_mali_entities(client, sem_pool=sem_pool),
            fetch_opensanctions_debarred(client, sem_pool=sem_pool),
            fetch_institutional_receipts(client, sem_pool=sem_pool),
        )

    source_receipts = [eq_receipt, bond_receipt, gleif_receipt, os_receipt, *inst_receipts]
    return {
        "brvm_equities": brvm_equities,
        "eom_bonds": eom_bonds,
        "gleif_entities": gleif_entities,
        "debarred_receipt": debarred_receipt,
        "source_receipts": source_receipts,
        "fetched_at_utc": fetched_at_utc,
    }


def collect_all_market_sources(offline: bool = False) -> Dict[str, object]:
    """Synchronous entrypoint returning all live market, registry, and institutional receipts."""
    return asyncio.run(collect_all_market_sources_async(offline=offline))
