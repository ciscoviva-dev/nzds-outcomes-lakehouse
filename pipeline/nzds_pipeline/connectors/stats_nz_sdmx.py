"""Stats NZ ADE SDMX 2.1 connector: ingests DSD metadata + filtered Expansion Pack CSVs into Bronze tables."""

from __future__ import annotations

import csv
import urllib.request
from pathlib import Path
from typing import Any

import pyarrow as pa

from ..catalog import AGE_5YR_MAP, AGE_PREVALENCE_FLOW, CENSUS_SPECS, HLFS_FLOWS, POPPR_FLOWS, unique_flow_ids
from .sdmx_metadata import (
    SDMX_BASE,
    TARGET_GEO_CODES_MAP,
    DataflowStructure,
    build_sdmx_filter_key,
    canonical_geo_label,
    fetch_flow_structure_xml,
    parse_sdmx_structure_xml,
)


def _parse_float(raw: str) -> float | None:
    s = (raw or "").strip()
    if not s or s.upper() in {"NULL", "NA", "S", "C", ".."}:
        return None
    return float(s)


def _canonical_label(codelist_id: str, code: str, raw_label: str) -> str:
    """Map Stats NZ SDMX codelist labels into canonical NZDS dimension labels."""
    cl = codelist_id.upper()
    s = raw_label.replace("\xa0", " ").strip()
    low = s.lower()

    if "GEO" in cl:
        return canonical_geo_label(code, s)

    if "DISABLED" in cl or "ACT_" in cl:
        if code in {"1", "01"} or low == "disabled":
            return "Disabled"
        if code in {"2", "00"} or low == "not disabled":
            return "Non-disabled"
        return s

    if "ETH" in cl:
        if code == "999" or low.startswith("total"):
            return "All"
        if low == "pacific peoples":
            return "Pacific peoples"
        return s

    if "GEN" in cl:
        if code == "99" or low.startswith("total"):
            return "All"
        if low.startswith("male"):
            return "Male"
        if low.startswith("female"):
            return "Female"
        if low.startswith("another"):
            return "Another gender"
        return s

    if "AGE" in cl:
        if code in {"98", "99"} or low.startswith("total"):
            return "All ages" if ("013" in cl or "011" in cl) else "15 years and over"
        if s == "15 to 64":
            return "15-64 years"
        if s == "65 Plus":
            return "65 years and over"
        return s

    return s


def _merged_dim_filters_for_flow(flow_id: str) -> dict[str, list[str]]:
    if flow_id == AGE_PREVALENCE_FLOW:
        cen_ages = [c[0] for c in AGE_5YR_MAP]
        rc_geos = ["9999", "01", "02", "03", "04", "05", "06", "07", "08", "09", "12", "13", "14", "15", "16", "17", "18"]
        return {
            "CEN23_YEAR_001": ["2023"],
            "CEN23_GEO_002": rc_geos,
            "CEN23_ACT_002": ["01", "777"],
            "CEN23_ETH_002": ["999"],
            "CEN23_AGE_011": cen_ages,
            "CEN23_GEN_002": ["99"],
        }
    if flow_id == "POPPR_NAT_007":
        pop_ages = [c[1] for c in AGE_5YR_MAP]
        years = [str(y) for y in range(2024, 2054)]
        return {
            "SCENARIO_POPPR_NAT_007": ["P05", "P50", "P95"],
            "YEAR_POPPR_NAT_007": years,
            "SEX_POPPR_NAT_007": ["SEX3"],
            "AGE_POPPR_NAT_007": pop_ages,
        }
    if flow_id == "POPPR_SUB_014":
        pop_ages = [c[1] for c in AGE_5YR_MAP]
        sub_areas = ["NZRC", "01", "02", "03", "04", "05", "06", "07", "08", "09", "12", "13", "14", "15", "16", "17", "18"]
        return {
            "PROJECTION_POPPR_SUB_014": ["LOW", "MEDIUM", "HIGH"],
            "AREA_POPPR_SUB_014": sub_areas,
            "YEAR_POPPR_SUB_014": ["2023", "2028", "2033", "2038", "2043", "2048", "2053"],
            "SEX_POPPR_SUB_014": ["SEX3"],
            "AGE_POPPR_SUB_014": pop_ages,
        }

    merged: dict[str, set[str]] = {}
    for spec in CENSUS_SPECS:
        if spec.flow_id != flow_id:
            continue
        for dim_id, codes in spec.dim_filters.items():
            merged.setdefault(dim_id, set()).update(codes)
    return {k: sorted(v) for k, v in merged.items()}


def _fetch_flow_csv(
    structure: DataflowStructure,
    api_key: str,
    cache_dir: Path,
    refresh: bool,
) -> tuple[Path, str, str]:
    """Fetch filtered SDMX CSV for one dataflow, returning (path, status, endpoint)."""
    cache_path = cache_dir / f"data_{structure.flow_id}.csv"
    dim_filters = _merged_dim_filters_for_flow(structure.flow_id)
    key = build_sdmx_filter_key(structure, dim_filters=dim_filters, auto_filter_geo=True)
    endpoint = f"{SDMX_BASE}/data/STATSNZ,{structure.flow_id},1.0/{key}?format=csv"

    if not refresh and cache_path.exists():
        return cache_path, "cached", endpoint

    if not api_key:
        if cache_path.exists():
            return cache_path, "skipped_missing_key", endpoint
        raise RuntimeError(f"Missing STATS_NZ_API_KEY and no cached CSV at {cache_path}")

    try:
        req = urllib.request.Request(
            endpoint,
            headers={
                "Ocp-Apim-Subscription-Key": api_key,
                "Accept": "text/csv",
                "User-Agent": "nzds-pipeline/1.0",
            },
        )
        with urllib.request.urlopen(req, timeout=60) as resp:
            cache_path.write_bytes(resp.read())
        return cache_path, "live", endpoint
    except Exception as err:
        if cache_path.exists():
            print(f"[stats_nz_sdmx] {structure.flow_id} refresh failed ({err}); using cache")
            return cache_path, "fallback_cache", endpoint
        raise


def ingest_stats_nz_expansion_pack(
    cache_dir: Path,
    api_key: str,
    refresh: bool = False,
) -> tuple[dict[str, pa.Table], list[dict[str, Any]]]:
    """Fetch/load DSD metadata and data CSVs for all Expansion Pack flows into Bronze Arrow tables."""
    cache_dir.mkdir(parents=True, exist_ok=True)

    structures: dict[str, DataflowStructure] = {}
    dim_rows: list[dict[str, Any]] = []
    seen_codelists: set[tuple[str, str]] = set()
    cl_rows: list[dict[str, Any]] = []

    for flow_id in unique_flow_ids():
        xml_path = fetch_flow_structure_xml(flow_id, api_key=api_key, cache_dir=cache_dir, refresh=refresh)
        st = parse_sdmx_structure_xml(xml_path.read_text(encoding="utf-8"), flow_id)
        structures[flow_id] = st
        for d in st.dimensions:
            dim_rows.append(
                {
                    "flow_id": d.flow_id,
                    "position": d.position,
                    "dim_id": d.dim_id,
                    "codelist_id": d.codelist_id,
                }
            )
        for cl_id, mapping in st.codelists.items():
            for code, label in mapping.items():
                if (cl_id, code) not in seen_codelists:
                    seen_codelists.add((cl_id, code))
                    cl_rows.append(
                        {
                            "codelist_id": cl_id,
                            "code": code,
                            "raw_label": label,
                            "canonical_label": _canonical_label(cl_id, code, label),
                        }
                    )

    # Spec rules table so SQL can decode numerator vs Total stated denominator per indicator
    spec_rows: list[dict[str, Any]] = []
    for spec in CENSUS_SPECS:
        for code in spec.numerator_codes:
            spec_rows.append(
                {
                    "indicator_name": spec.indicator_name,
                    "outcome_area": spec.outcome_area,
                    "measure_type": spec.measure_type,
                    "flow_id": spec.flow_id,
                    "target_dim": spec.target_dim,
                    "role": "numerator",
                    "target_code": code,
                }
            )
        for code in spec.denominator_codes:
            spec_rows.append(
                {
                    "indicator_name": spec.indicator_name,
                    "outcome_area": spec.outcome_area,
                    "measure_type": spec.measure_type,
                    "flow_id": spec.flow_id,
                    "target_dim": spec.target_dim,
                    "role": "denominator",
                    "target_code": code,
                }
            )

    hlfs_rows: list[dict[str, Any]] = []
    census_rows: list[dict[str, Any]] = []
    adapter_statuses: list[dict[str, Any]] = []

    # 1. HLFS multi-year flows (INC_INC_012, INC_INC_016)
    for fid in HLFS_FLOWS:
        st = structures[fid]
        csv_path, status, endpoint = _fetch_flow_csv(st, api_key=api_key, cache_dir=cache_dir, refresh=refresh)
        count = 0
        with csv_path.open("r", encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                count += 1
                hlfs_rows.append(
                    {
                        "flow_id": fid,
                        "period_code": (r.get(f"PERIOD_{fid}") or "").strip(),
                        "income_source_code": (r.get(f"INCOME_SOURCE_{fid}") or "2").strip(),
                        "disab_code": (r.get(f"DISABLED_{fid}") or "").strip(),
                        "age_code": (r.get(f"AGEGP_{fid}") or "").strip(),
                        "measure_code": (r.get(f"MEASURE_{fid}") or "").strip(),
                        "obs_value": _parse_float(r.get("OBS_VALUE", "")),
                    }
                )
        adapter_statuses.append(
            {"id": f"stats_nz_{fid.lower()}", "source": "Stats NZ - HLFS", "status": status, "endpoint": endpoint, "rows": count}
        )

    # 2. Census regional & intersectional flows
    spec_flow_ids = []
    for s in CENSUS_SPECS:
        if s.flow_id not in spec_flow_ids:
            spec_flow_ids.append(s.flow_id)

    for fid in spec_flow_ids:
        st = structures[fid]
        csv_path, status, endpoint = _fetch_flow_csv(st, api_key=api_key, cache_dir=cache_dir, refresh=refresh)

        # Identify dimension columns dynamically from the DSD!
        dim_ids = [d.dim_id for d in st.dimensions]
        year_col = next((c for c in dim_ids if "YEAR" in c), "")
        geo_col = next((c for c in dim_ids if "GEO" in c), "")
        disab_col = next((c for c in dim_ids if "ACT_" in c), "")
        eth_col = next((c for c in dim_ids if "ETH_" in c), "")
        age_col = next((c for c in dim_ids if "AGE_" in c), "")
        gen_col = next((c for c in dim_ids if "GEN_" in c), "")

        age_cl_id = next((d.codelist_id for d in st.dimensions if d.dim_id == age_col), "CL_CEN23_AGE_007")
        flow_specs = [s for s in CENSUS_SPECS if s.flow_id == fid]
        target_dims = sorted({s.target_dim for s in flow_specs})
        fixed_reqs = {}
        for s in flow_specs:
            fixed_reqs.update(s.fixed_dims)

        count = 0
        with csv_path.open("r", encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                # Enforce pinned Total dimensions (e.g., TIH='99', HOD_004='999', EQH='999')
                if any((r.get(fk) or "").strip() != fv for fk, fv in fixed_reqs.items()):
                    continue
                for tdim in target_dims:
                    count += 1
                    census_rows.append(
                        {
                            "flow_id": fid,
                            "year_code": (r.get(year_col) or "").strip(),
                            "geo_code": (r.get(geo_col) or "9999").strip() if geo_col else "9999",
                            "disab_code": (r.get(disab_col) or "").strip(),
                            "target_dim": tdim,
                            "target_code": (r.get(tdim) or "").strip(),
                            "eth_code": (r.get(eth_col) or "999").strip() if eth_col else "999",
                            "age_cl_id": age_cl_id,
                            "age_code": (r.get(age_col) or "99").strip() if age_col else "99",
                            "gen_code": (r.get(gen_col) or "99").strip() if gen_col else "99",
                            "obs_value": _parse_float(r.get("OBS_VALUE", "")),
                            "obs_status": (r.get("OBS_STATUS") or "").strip().lower(),
                        }
                    )
        adapter_statuses.append(
            {"id": f"stats_nz_{fid.lower()}", "source": "Stats NZ - Census", "status": status, "endpoint": endpoint, "rows": count}
        )

    # 3. Age-specific 2023 Census disability prevalence (CEN23_HAD_029) + POPPR projections (POPPR_NAT_007, POPPR_SUB_014)
    cen_to_band = {cen_c: (pop_c, lbl, life_stage) for cen_c, pop_c, lbl, life_stage in AGE_5YR_MAP}
    pop_to_band = {pop_c: (lbl, life_stage) for _, pop_c, lbl, life_stage in AGE_5YR_MAP}

    age_prev_rows: list[dict[str, Any]] = []
    st_prev = structures[AGE_PREVALENCE_FLOW]
    prev_csv, prev_status, prev_ep = _fetch_flow_csv(st_prev, api_key=api_key, cache_dir=cache_dir, refresh=refresh)
    with prev_csv.open("r", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            age_c = (r.get("CEN23_AGE_011") or "").strip()
            geo_c = (r.get("CEN23_GEO_002") or "9999").strip()
            act_c = (r.get("CEN23_ACT_002") or "").strip()
            if age_c not in cen_to_band or act_c not in {"01", "777"}:
                continue
            pop_age_c, age_lbl, life_stage = cen_to_band[age_c]
            age_prev_rows.append(
                {
                    "geography": TARGET_GEO_CODES_MAP.get(geo_c, "New Zealand"),
                    "pop_age_code": pop_age_c,
                    "age_band_5yr": age_lbl,
                    "life_stage": life_stage,
                    "role": "disabled" if act_c == "01" else "total_stated",
                    "obs_value": _parse_float(r.get("OBS_VALUE", "")),
                }
            )
    adapter_statuses.append(
        {"id": f"stats_nz_{AGE_PREVALENCE_FLOW.lower()}", "source": "Stats NZ - Census", "status": prev_status, "endpoint": prev_ep, "rows": len(age_prev_rows)}
    )

    poppr_rows: list[dict[str, Any]] = []
    for pfid in POPPR_FLOWS:
        st_p = structures[pfid]
        p_csv, p_status, p_ep = _fetch_flow_csv(st_p, api_key=api_key, cache_dir=cache_dir, refresh=refresh)
        p_count = 0
        with p_csv.open("r", encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                if pfid == "POPPR_NAT_007":
                    age_c = (r.get("AGE_POPPR_NAT_007") or "").strip()
                    if age_c not in pop_to_band:
                        continue
                    age_lbl, life_stage = pop_to_band[age_c]
                    geo_lbl = "New Zealand"
                    scen = (r.get("SCENARIO_POPPR_NAT_007") or "").strip()
                    yr = (r.get("YEAR_POPPR_NAT_007") or "").strip()
                else:
                    age_c = (r.get("AGE_POPPR_SUB_014") or "").strip()
                    area_c = (r.get("AREA_POPPR_SUB_014") or "").strip()
                    if age_c not in pop_to_band:
                        continue
                    age_lbl, life_stage = pop_to_band[age_c]
                    geo_lbl = "New Zealand" if area_c == "NZRC" else TARGET_GEO_CODES_MAP.get(area_c, area_c)
                    scen = (r.get("PROJECTION_POPPR_SUB_014") or "").strip()
                    yr = (r.get("YEAR_POPPR_SUB_014") or "").strip()

                p_count += 1
                poppr_rows.append(
                    {
                        "flow_id": pfid,
                        "geography": geo_lbl,
                        "year": yr,
                        "scenario": scen,
                        "pop_age_code": age_c,
                        "age_band_5yr": age_lbl,
                        "life_stage": life_stage,
                        "projected_pop": _parse_float(r.get("OBS_VALUE", "")),
                    }
                )
        adapter_statuses.append(
            {"id": f"stats_nz_{pfid.lower()}", "source": "Stats NZ - POPPR", "status": p_status, "endpoint": p_ep, "rows": p_count}
        )

    tables = {
        "meta_dimensions": pa.Table.from_pylist(
            dim_rows,
            schema=pa.schema(
                [("flow_id", pa.string()), ("position", pa.int64()), ("dim_id", pa.string()), ("codelist_id", pa.string())]
            ),
        ),
        "meta_codelists": pa.Table.from_pylist(
            cl_rows,
            schema=pa.schema(
                [("codelist_id", pa.string()), ("code", pa.string()), ("raw_label", pa.string()), ("canonical_label", pa.string())]
            ),
        ),
        "meta_census_specs": pa.Table.from_pylist(
            spec_rows,
            schema=pa.schema(
                [
                    ("indicator_name", pa.string()),
                    ("outcome_area", pa.string()),
                    ("measure_type", pa.string()),
                    ("flow_id", pa.string()),
                    ("target_dim", pa.string()),
                    ("role", pa.string()),
                    ("target_code", pa.string()),
                ]
            ),
        ),
        "stats_nz_hlfs_raw": pa.Table.from_pylist(
            hlfs_rows,
            schema=pa.schema(
                [
                    ("flow_id", pa.string()),
                    ("period_code", pa.string()),
                    ("income_source_code", pa.string()),
                    ("disab_code", pa.string()),
                    ("age_code", pa.string()),
                    ("measure_code", pa.string()),
                    ("obs_value", pa.float64()),
                ]
            ),
        ),
        "stats_nz_census_raw": pa.Table.from_pylist(
            census_rows,
            schema=pa.schema(
                [
                    ("flow_id", pa.string()),
                    ("year_code", pa.string()),
                    ("geo_code", pa.string()),
                    ("disab_code", pa.string()),
                    ("target_dim", pa.string()),
                    ("target_code", pa.string()),
                    ("eth_code", pa.string()),
                    ("age_cl_id", pa.string()),
                    ("age_code", pa.string()),
                    ("gen_code", pa.string()),
                    ("obs_value", pa.float64()),
                    ("obs_status", pa.string()),
                ]
            ),
        ),
        "stats_nz_age_prev_raw": pa.Table.from_pylist(
            age_prev_rows,
            schema=pa.schema(
                [
                    ("geography", pa.string()),
                    ("pop_age_code", pa.string()),
                    ("age_band_5yr", pa.string()),
                    ("life_stage", pa.string()),
                    ("role", pa.string()),
                    ("obs_value", pa.float64()),
                ]
            ),
        ),
        "stats_nz_poppr_raw": pa.Table.from_pylist(
            poppr_rows,
            schema=pa.schema(
                [
                    ("flow_id", pa.string()),
                    ("geography", pa.string()),
                    ("year", pa.string()),
                    ("scenario", pa.string()),
                    ("pop_age_code", pa.string()),
                    ("age_band_5yr", pa.string()),
                    ("life_stage", pa.string()),
                    ("projected_pop", pa.float64()),
                ]
            ),
        ),
    }
    return tables, adapter_statuses
