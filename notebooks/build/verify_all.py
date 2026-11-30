"""Verify all 3 executed NZDS notebooks and re-export their inline PNG figures to reports/figures/."""

import base64
import re
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
import nbformat

NOTEBOOKS_DIR = Path(__file__).resolve().parent.parent
REPORTS_DIR = NOTEBOOKS_DIR / "reports"
FIG_DIR = REPORTS_DIR / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)

FIG_MAP = {
    "01_nzds_exploratory_data_analysis.ipynb": [
        "nb01_fig1_suppression_equity.png",
        "nb01_fig2_baseline_disparities.png",
        "nb01_fig3_simpsons_paradox_age_std.png",
        "nb01_fig4_regional_heatmap_and_wages.png",
    ],
    "02_bayesian_disparity_modelling.ipynb": [
        "nb02_fig1_beta_binomial_shrinkage.png",
        "nb02_fig2_damp_housing_did_forest.png",
        "nb02_fig3_wage_gap_student_t_posterior.png",
    ],
    "03_strategy_deep_dives.ipynb": [
        "nb03_fig1_intersectionality_homelessness_employment.png",
        "nb03_fig2_housing_landlord_shift_and_scatter.png",
        "nb03_fig3_hqsc_quarterly_and_poppr_fan.png",
    ],
}

for name, expected_figs in FIG_MAP.items():
    nb = nbformat.read(NOTEBOOKS_DIR / name, as_version=4)
    code_cells = [c for c in nb.cells if c.cell_type == "code"]
    errs = [c for c in code_cells if any(o.get("output_type") == "error" for o in c.get("outputs", []))]
    unexecuted = [c for c in code_cells if c.get("execution_count") is None]
    missing_analysis = [
        i for i, c in enumerate(nb.cells)
        if c.cell_type == "code" and (i + 1 >= len(nb.cells) or nb.cells[i + 1].cell_type != "markdown")
    ]
    last_src = nb.cells[-1].source
    has_summary_sections = (
        all(h in last_src for h in ("### Q&A", "### Data Analysis Key Findings", "### Insights or Next Steps"))
        and "```python" not in last_src
    )
    png_idx = 0
    for c in code_cells:
        for o in c.get("outputs", []):
            if "image/png" in o.get("data", {}):
                (FIG_DIR / expected_figs[png_idx]).write_bytes(base64.b64decode(o["data"]["image/png"]))
                png_idx += 1
    print(
        f"{name}: total={len(nb.cells)}, code={len(code_cells)}, errors={len(errs)}, "
        f"unexecuted={len(unexecuted)}, pngs={png_idx}/{len(expected_figs)}, "
        f"missing_md_after_code={missing_analysis}, valid_summary={has_summary_sections}"
    )
    assert len(errs) == 0 and len(unexecuted) == 0 and not missing_analysis and has_summary_sections and png_idx == len(expected_figs)

REPO_ROOT = NOTEBOOKS_DIR.parent
md_check_files = list(sorted(REPORTS_DIR.glob("*.md"))) + [
    REPO_ROOT / "docs" / "DESIGN.md",
    REPO_ROOT / "specs" / "README.md",
    REPO_ROOT / "README.md",
]
for rfile in md_check_files:
    if not rfile.exists():
        continue
    txt = rfile.read_text(encoding="utf-8")
    for link in re.findall(r"\]\((\.[^)#]+)", txt):
        assert (rfile.parent / link).exists(), f"Broken link in {rfile.relative_to(REPO_ROOT)}: {link}"
    if rfile.parent == REPORTS_DIR:
        for fig in re.findall(r"`(figures/[^`]+\.png)`", txt):
            assert (REPORTS_DIR / fig).exists(), f"Missing figure in {rfile.name}: {fig}"

xlsx_path = REPORTS_DIR / "nzds_calculations_validation.xlsx"
assert xlsx_path.exists(), "Missing nzds_calculations_validation.xlsx"
ns = {"s": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
formula_count = 0
with zipfile.ZipFile(xlsx_path, "r") as zf:
    for zname in zf.namelist():
        if zname.endswith(".xml") or zname.endswith(".rels"):
            root = ET.fromstring(zf.read(zname))
            if zname.startswith("xl/worksheets/sheet"):
                prev_r = 0
                for row_el in root.findall(".//s:sheetData/s:row", ns):
                    r_num = int(row_el.attrib["r"])
                    assert r_num > prev_r, f"Out-of-order row {r_num} in {zname}"
                    prev_r = r_num
                    for f_el in row_el.findall("s:c/s:f", ns):
                        ftxt = f_el.text or ""
                        assert not ftxt.startswith("="), f"Leading '=' in formula {ftxt}"
                        assert ftxt.count("(") == ftxt.count(")"), f"Unbalanced parens in {ftxt}"
                        formula_count += 1
print(f"All 3 notebooks, 10 exported PNGs, all report links, and Excel workbook ({formula_count} live formulas) verified cleanly.")
