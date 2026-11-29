"""Automated Stats NZ SDMX 2.1 Data Structure Definition (DSD) & Codelist parser + Geo filter builder."""

from __future__ import annotations

import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path

SDMX_BASE = "https://api.data.stats.govt.nz/rest"


@dataclass(frozen=True)
class DimensionMeta:
    flow_id: str
    position: int  # 1-based SDMX key position
    dim_id: str
    codelist_id: str


@dataclass(frozen=True)
class DataflowStructure:
    flow_id: str
    name: str
    dimensions: list[DimensionMeta]
    codelists: dict[str, dict[str, str]]  # codelist_id -> {code: label}


# Exact National + 16 Regional Councils + 4 Te Whatu Ora Health Regions in CL_CEN23_GEO_008
TARGET_GEO_CODES_MAP = {
    "9999": "New Zealand",
    # 16 Regional Councils
    "01": "Northland Region",
    "02": "Auckland Region",
    "03": "Waikato Region",
    "04": "Bay of Plenty Region",
    "05": "Gisborne Region",
    "06": "Hawke's Bay Region",
    "07": "Taranaki Region",
    "08": "Manawatū-Whanganui Region",
    "09": "Wellington Region",
    "16": "Tasman Region",
    "17": "Nelson Region",
    "18": "Marlborough Region",
    "12": "West Coast Region",
    "13": "Canterbury Region",
    "14": "Otago Region",
    "15": "Southland Region",
    # 4 Health Regions (labelled explicitly to distinguish from RC names)
    "10": "Northern (Health Region)",
    "20": "Te Manawa Taki (Health Region)",
    "30": "Central (Health Region)",
    "40": "Te Waipounamu (Health Region)",
}


def fetch_flow_structure_xml(flow_id: str, api_key: str, cache_dir: Path, refresh: bool = False) -> Path:
    """Fetch and cache SDMX dataflow + referenced DSD & Codelists XML."""
    cache_dir.mkdir(parents=True, exist_ok=True)
    out_path = cache_dir / f"dsd_{flow_id}.xml"
    if out_path.exists() and not refresh:
        return out_path
    if not api_key:
        if out_path.exists():
            return out_path
        raise RuntimeError(f"Missing STATS_NZ_API_KEY and no cached DSD at {out_path}")

    url = f"{SDMX_BASE}/dataflow/STATSNZ/{flow_id}/1.0?references=all"
    req = urllib.request.Request(
        url,
        headers={
            "Ocp-Apim-Subscription-Key": api_key,
            "User-Agent": "nzds-pipeline/1.0",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        out_path.write_bytes(resp.read())
    return out_path


def _local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1] if "}" in tag else tag


def parse_sdmx_structure_xml(xml_text: str, flow_id: str) -> DataflowStructure:
    """Parse SDMX-ML 2.1 Structure XML into ordered dimensions and codelists."""
    root = ET.fromstring(xml_text)

    flow_name = flow_id
    for elem in root.iter():
        if _local_name(elem.tag) == "Dataflow" and elem.attrib.get("id") == flow_id:
            for child in elem:
                if _local_name(child.tag) == "Name" and child.text:
                    flow_name = child.text.strip()
                    break

    codelists: dict[str, dict[str, str]] = {}
    for elem in root.iter():
        if _local_name(elem.tag) == "Codelist":
            cl_id = elem.attrib.get("id", "")
            items: dict[str, str] = {}
            for code_el in elem:
                if _local_name(code_el.tag) == "Code":
                    c_id = code_el.attrib.get("id", "")
                    c_label = c_id
                    for sub in code_el:
                        if _local_name(sub.tag) == "Name" and sub.text:
                            c_label = sub.text.replace("\xa0", " ").strip()
                            break
                    if c_id:
                        items[c_id] = c_label
            if cl_id:
                codelists[cl_id] = items

    dims: list[DimensionMeta] = []
    for elem in root.iter():
        if _local_name(elem.tag) == "DimensionList":
            pos_counter = 0
            for d_el in elem:
                lname = _local_name(d_el.tag)
                if lname != "Dimension":
                    continue
                pos_counter += 1
                dim_id = d_el.attrib.get("id", "")
                pos = int(d_el.attrib.get("position", str(pos_counter)))
                cl_id = ""
                for ref in d_el.iter():
                    if _local_name(ref.tag) == "Ref" and ref.attrib.get("id"):
                        cand = ref.attrib["id"]
                        if cand in codelists or cand.startswith("CL_"):
                            cl_id = cand
                            break
                dims.append(DimensionMeta(flow_id=flow_id, position=pos, dim_id=dim_id, codelist_id=cl_id))
            break

    dims.sort(key=lambda d: d.position)
    return DataflowStructure(flow_id=flow_id, name=flow_name, dimensions=dims, codelists=codelists)


def select_target_geo_codes(geo_codelist: dict[str, str]) -> list[str]:
    """Select National ('9999') + 16 Regional Councils + 4 Health Regions from Census geography codelist."""
    return [code for code in TARGET_GEO_CODES_MAP if code in geo_codelist]


def canonical_geo_label(code: str, fallback_label: str = "New Zealand") -> str:
    """Return clean canonical geography name for a Census geography code."""
    if code in TARGET_GEO_CODES_MAP:
        return TARGET_GEO_CODES_MAP[code]
    s = fallback_label.replace("\xa0", " ").strip()
    if s.lower().startswith("total") or s.lower() == "new zealand":
        return "New Zealand"
    return s


def build_sdmx_filter_key(
    structure: DataflowStructure,
    dim_filters: dict[str, list[str]] | None = None,
    auto_filter_geo: bool = True,
) -> str:
    """Construct positional SDMX dot-separated key (e.g. '2018+2023.9999+01+02....') to keep pulls compact."""
    filters = dict(dim_filters or {})
    parts: list[str] = []
    for dim in structure.dimensions:
        if dim.dim_id in filters and filters[dim.dim_id]:
            parts.append("+".join(filters[dim.dim_id]))
        elif auto_filter_geo and "GEO" in dim.dim_id.upper():
            cl = structure.codelists.get(dim.codelist_id, {})
            geo_codes = select_target_geo_codes(cl)
            parts.append("+".join(geo_codes) if geo_codes else "")
        else:
            parts.append("")
    key = ".".join(parts)
    return key if any(parts) else "all"
