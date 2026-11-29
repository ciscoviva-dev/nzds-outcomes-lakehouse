"""Minimal, dependency-free ECMA-376 OpenXML (.xlsx) workbook writer supporting live formulas + cached values."""

from __future__ import annotations

import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape


def col_letter(col_idx_1based: int) -> str:
    """Convert 1-based column index (1 -> 'A', 27 -> 'AA') to Excel column letters."""
    res = []
    n = col_idx_1based
    while n > 0:
        n, rem = divmod(n - 1, 26)
        res.append(chr(65 + rem))
    return "".join(reversed(res))


def cell_ref(row_1based: int, col_1based: int) -> str:
    return f"{col_letter(col_1based)}{row_1based}"


@dataclass
class CellSpec:
    row: int
    col: int
    value: Any = None
    formula: str | None = None
    style: str = "body"


# Named styles mapped cleanly to cellXfs indices in styles.xml
STYLE_IDS: dict[str, int] = {
    "body": 0,             # General / text
    "body_wrap": 1,        # Wrapped text
    "banner": 2,           # Deep plum title banner (#2C1E47, white bold 13pt)
    "subbanner": 3,        # Soft lavender metadata row (#F3EFFA, italic/dark)
    "sec_hdr": 4,          # Teal section header (#1F5F6B, white bold 10.5pt)
    "tbl_hdr": 5,          # Slate table column header (#E5E7EB, bold, centered/wrapped)
    "in_int": 6,           # Input integer (#FBF9F5, #,##0)
    "in_dec1": 7,          # Input 1-dp (#FBF9F5, 0.0)
    "in_dec2": 8,          # Input 2-dp (#FBF9F5, 0.00)
    "in_dec4": 9,          # Input 4-dp (#FBF9F5, 0.0000)
    "in_curr": 10,         # Input currency (#FBF9F5, $#,##0.00)
    "fm_int": 11,          # Formula integer (#E8F4F6, #,##0, bold dark-teal)
    "fm_dec1": 12,         # Formula 1-dp (#E8F4F6, 0.0)
    "fm_dec2": 13,         # Formula 2-dp (#E8F4F6, 0.00)
    "fm_dec3": 14,         # Formula 3-dp (#E8F4F6, 0.000)
    "fm_dec4": 15,         # Formula 4-dp (#E8F4F6, 0.0000)
    "fm_curr": 16,         # Formula signed currency (#E8F4F6, +$0.00;-$0.00;$0.00)
    "fm_curr3": 17,        # Formula signed currency 3-dp (#E8F4F6, +$0.000;-$0.000;$0.000)
    "fm_mult": 18,         # Formula multiplier (#E8F4F6, 0.0"x")
    "pass_badge": 19,      # Green PASS badge (#DCFCE7, bold #166534, centered)
    "ref_tag": 20,         # Monospace-feel cross-reference tag (#F8FAFC, #334155)
    "bold_lbl": 21,        # Bold row label (#FFFFFF)
}


class SheetBuilder:
    def __init__(self, name: str, freeze_row: int = 4) -> None:
        assert 1 <= len(name) <= 31, f"Sheet name too long: {name}"
        for ch in r":\/?*[]":
            assert ch not in name, f"Illegal char {ch!r} in sheet name {name}"
        self.name = name
        self.freeze_row = freeze_row
        self.cells: dict[tuple[int, int], CellSpec] = {}
        self.col_widths: dict[int, float] = {}
        self.merges: list[tuple[int, int, int, int]] = []

    def set(self, row: int, col: int, value: Any = None, *, formula: str | None = None, style: str = "body") -> str:
        assert style in STYLE_IDS, f"Unknown style: {style}"
        if formula is not None:
            formula = formula.lstrip("=")
        self.cells[(row, col)] = CellSpec(row=row, col=col, value=value, formula=formula, style=style)
        return cell_ref(row, col)

    def set_row(self, row: int, start_col: int, items: list[Any], style: str | list[str] = "body") -> None:
        for idx, item in enumerate(items):
            st = style[idx] if isinstance(style, list) else style
            self.set(row, start_col + idx, item, style=st)

    def merge_banner(self, row: int, col1: int, col2: int, text: str, style: str = "banner") -> None:
        self.set(row, col1, text, style=style)
        for c in range(col1 + 1, col2 + 1):
            self.set(row, c, "", style=style)
        if col2 > col1:
            self.merges.append((row, col1, row, col2))

    def set_widths(self, widths: dict[int, float]) -> None:
        self.col_widths.update(widths)

    def to_xml(self) -> str:
        lines = [
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
            '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">',
        ]
        # 1. sheetViews (freeze top header rows)
        if self.freeze_row and self.freeze_row > 1:
            top_cell = f"A{self.freeze_row}"
            lines.append("  <sheetViews><sheetView workbookViewId=\"0\">")
            lines.append(
                f'    <pane ySplit="{self.freeze_row - 1}" topLeftCell="{top_cell}" '
                'activePane="bottomLeft" state="frozen"/>'
            )
            lines.append("  </sheetView></sheetViews>")
        else:
            lines.append('  <sheetViews><sheetView workbookViewId="0"/></sheetViews>')

        # 2. cols
        max_col = max((c for _, c in self.cells.keys()), default=1)
        lines.append("  <cols>")
        for c in range(1, max_col + 1):
            w = self.col_widths.get(c, 15.0)
            lines.append(f'    <col min="{c}" max="{c}" width="{w:.1f}" customWidth="1"/>')
        lines.append("  </cols>")

        # 3. sheetData (strictly sorted by row then col)
        lines.append("  <sheetData>")
        rows_map: dict[int, list[CellSpec]] = {}
        for (r, _), spec in self.cells.items():
            rows_map.setdefault(r, []).append(spec)

        for r in sorted(rows_map.keys()):
            row_specs = sorted(rows_map[r], key=lambda s: s.col)
            ht_attr = ' ht="26" customHeight="1"' if any(s.style == "banner" for s in row_specs) else (
                ' ht="22" customHeight="1"' if any(s.style in ("sec_hdr", "tbl_hdr") for s in row_specs) else ""
            )
            lines.append(f'    <row r="{r}"{ht_attr}>')
            for spec in row_specs:
                ref = cell_ref(spec.row, spec.col)
                sid = STYLE_IDS[spec.style]
                if spec.formula is not None:
                    f_xml = escape(spec.formula)
                    if isinstance(spec.value, str):
                        v_xml = escape(spec.value)
                        lines.append(f'      <c r="{ref}" s="{sid}" t="str"><f>{f_xml}</f><v>{v_xml}</v></c>')
                    elif isinstance(spec.value, (int, float)) and spec.value is not None:
                        lines.append(f'      <c r="{ref}" s="{sid}"><f>{f_xml}</f><v>{repr(float(spec.value))}</v></c>')
                    else:
                        lines.append(f'      <c r="{ref}" s="{sid}"><f>{f_xml}</f></c>')
                else:
                    if spec.value is None or spec.value == "":
                        lines.append(f'      <c r="{ref}" s="{sid}"/>')
                    elif isinstance(spec.value, bool):
                        lines.append(f'      <c r="{ref}" s="{sid}" t="b"><v>{1 if spec.value else 0}</v></c>')
                    elif isinstance(spec.value, (int, float)):
                        lines.append(f'      <c r="{ref}" s="{sid}"><v>{repr(float(spec.value))}</v></c>')
                    else:
                        t_xml = escape(str(spec.value))
                        preserve = ' xml:space="preserve"' if (str(spec.value).startswith(" ") or str(spec.value).endswith(" ") or "\n" in str(spec.value)) else ""
                        lines.append(f'      <c r="{ref}" s="{sid}" t="inlineStr"><is><t{preserve}>{t_xml}</t></is></c>')
            lines.append("    </row>")
        lines.append("  </sheetData>")

        # 4. mergeCells (only if non-empty)
        if self.merges:
            lines.append(f'  <mergeCells count="{len(self.merges)}">')
            for r1, c1, r2, c2 in self.merges:
                lines.append(f'    <mergeCell ref="{cell_ref(r1, c1)}:{cell_ref(r2, c2)}"/>')
            lines.append("  </mergeCells>")

        lines.append("</worksheet>")
        return "\n".join(lines)


def _styles_xml() -> str:
    return """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
  <numFmts count="9">
    <numFmt numFmtId="164" formatCode="#,##0"/>
    <numFmt numFmtId="165" formatCode="0.0"/>
    <numFmt numFmtId="166" formatCode="0.00"/>
    <numFmt numFmtId="167" formatCode="0.000"/>
    <numFmt numFmtId="168" formatCode="0.0000"/>
    <numFmt numFmtId="169" formatCode="$#,##0.00;-$#,##0.00;$0.00"/>
    <numFmt numFmtId="170" formatCode="+$#,##0.00;-$#,##0.00;$0.00"/>
    <numFmt numFmtId="171" formatCode="+$#,##0.000;-$#,##0.000;$0.000"/>
    <numFmt numFmtId="172" formatCode="0.0&quot;x&quot;"/>
  </numFmts>
  <fonts count="8">
    <font><sz val="10"/><color rgb="FF1F2937"/><name val="Calibri"/></font>
    <font><b/><sz val="13"/><color rgb="FFFFFFFF"/><name val="Calibri"/></font>
    <font><i/><sz val="9.5"/><color rgb="FF3730A3"/><name val="Calibri"/></font>
    <font><b/><sz val="10.5"/><color rgb="FFFFFFFF"/><name val="Calibri"/></font>
    <font><b/><sz val="10"/><color rgb="FF111827"/><name val="Calibri"/></font>
    <font><b/><sz val="10"/><color rgb="FF0F4C5C"/><name val="Calibri"/></font>
    <font><b/><sz val="10"/><color rgb="FF166534"/><name val="Calibri"/></font>
    <font><sz val="9.5"/><color rgb="FF334155"/><name val="Consolas"/></font>
  </fonts>
  <fills count="9">
    <fill><patternFill patternType="none"/></fill>
    <fill><patternFill patternType="gray125"/></fill>
    <fill><patternFill patternType="solid"><fgColor rgb="FF2C1E47"/></patternFill></fill>
    <fill><patternFill patternType="solid"><fgColor rgb="FFF3EFFA"/></patternFill></fill>
    <fill><patternFill patternType="solid"><fgColor rgb="FF1F5F6B"/></patternFill></fill>
    <fill><patternFill patternType="solid"><fgColor rgb="FFE5E7EB"/></patternFill></fill>
    <fill><patternFill patternType="solid"><fgColor rgb="FFFBF9F5"/></patternFill></fill>
    <fill><patternFill patternType="solid"><fgColor rgb="FFE8F4F6"/></patternFill></fill>
    <fill><patternFill patternType="solid"><fgColor rgb="FFDCFCE7"/></patternFill></fill>
  </fills>
  <borders count="2">
    <border><left/><right/><top/><bottom/><diagonal/></border>
    <border>
      <left style="thin"><color rgb="FFD1D5DB"/></left>
      <right style="thin"><color rgb="FFD1D5DB"/></right>
      <top style="thin"><color rgb="FFD1D5DB"/></top>
      <bottom style="thin"><color rgb="FFD1D5DB"/></bottom>
      <diagonal/>
    </border>
  </borders>
  <cellStyleXfs count="1">
    <xf numFmtId="0" fontId="0" fillId="0" borderId="0"/>
  </cellStyleXfs>
  <cellXfs count="22">
    <xf numFmtId="0" fontId="0" fillId="0" borderId="1" applyFont="1" applyBorder="1"><alignment vertical="center"/></xf>
    <xf numFmtId="0" fontId="0" fillId="0" borderId="1" applyFont="1" applyBorder="1" applyAlignment="1"><alignment vertical="center" wrapText="1"/></xf>
    <xf numFmtId="0" fontId="1" fillId="2" borderId="0" applyFont="1" applyFill="1" applyAlignment="1"><alignment vertical="center"/></xf>
    <xf numFmtId="0" fontId="2" fillId="3" borderId="1" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment vertical="center" wrapText="1"/></xf>
    <xf numFmtId="0" fontId="3" fillId="4" borderId="1" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment vertical="center"/></xf>
    <xf numFmtId="0" fontId="4" fillId="5" borderId="1" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment horizontal="center" vertical="center" wrapText="1"/></xf>
    <xf numFmtId="164" fontId="0" fillId="6" borderId="1" applyNumberFormat="1" applyFont="1" applyFill="1" applyBorder="1"><alignment horizontal="right" vertical="center"/></xf>
    <xf numFmtId="165" fontId="0" fillId="6" borderId="1" applyNumberFormat="1" applyFont="1" applyFill="1" applyBorder="1"><alignment horizontal="right" vertical="center"/></xf>
    <xf numFmtId="166" fontId="0" fillId="6" borderId="1" applyNumberFormat="1" applyFont="1" applyFill="1" applyBorder="1"><alignment horizontal="right" vertical="center"/></xf>
    <xf numFmtId="168" fontId="0" fillId="6" borderId="1" applyNumberFormat="1" applyFont="1" applyFill="1" applyBorder="1"><alignment horizontal="right" vertical="center"/></xf>
    <xf numFmtId="169" fontId="0" fillId="6" borderId="1" applyNumberFormat="1" applyFont="1" applyFill="1" applyBorder="1"><alignment horizontal="right" vertical="center"/></xf>
    <xf numFmtId="164" fontId="5" fillId="7" borderId="1" applyNumberFormat="1" applyFont="1" applyFill="1" applyBorder="1"><alignment horizontal="right" vertical="center"/></xf>
    <xf numFmtId="165" fontId="5" fillId="7" borderId="1" applyNumberFormat="1" applyFont="1" applyFill="1" applyBorder="1"><alignment horizontal="right" vertical="center"/></xf>
    <xf numFmtId="166" fontId="5" fillId="7" borderId="1" applyNumberFormat="1" applyFont="1" applyFill="1" applyBorder="1"><alignment horizontal="right" vertical="center"/></xf>
    <xf numFmtId="167" fontId="5" fillId="7" borderId="1" applyNumberFormat="1" applyFont="1" applyFill="1" applyBorder="1"><alignment horizontal="right" vertical="center"/></xf>
    <xf numFmtId="168" fontId="5" fillId="7" borderId="1" applyNumberFormat="1" applyFont="1" applyFill="1" applyBorder="1"><alignment horizontal="right" vertical="center"/></xf>
    <xf numFmtId="170" fontId="5" fillId="7" borderId="1" applyNumberFormat="1" applyFont="1" applyFill="1" applyBorder="1"><alignment horizontal="right" vertical="center"/></xf>
    <xf numFmtId="171" fontId="5" fillId="7" borderId="1" applyNumberFormat="1" applyFont="1" applyFill="1" applyBorder="1"><alignment horizontal="right" vertical="center"/></xf>
    <xf numFmtId="172" fontId="5" fillId="7" borderId="1" applyNumberFormat="1" applyFont="1" applyFill="1" applyBorder="1"><alignment horizontal="right" vertical="center"/></xf>
    <xf numFmtId="0" fontId="6" fillId="8" borderId="1" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment horizontal="center" vertical="center"/></xf>
    <xf numFmtId="0" fontId="7" fillId="0" borderId="1" applyFont="1" applyBorder="1" applyAlignment="1"><alignment vertical="center"/></xf>
    <xf numFmtId="0" fontId="4" fillId="0" borderId="1" applyFont="1" applyBorder="1"><alignment vertical="center"/></xf>
  </cellXfs>
  <cellStyles count="1">
    <cellStyle name="Normal" xfId="0" builtinId="0"/>
  </cellStyles>
</styleSheet>"""


def write_xlsx(path: Path, sheets: list[SheetBuilder]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    n = len(sheets)

    content_types = [
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">',
        '  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>',
        '  <Default Extension="xml" ContentType="application/xml"/>',
        '  <Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>',
        '  <Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>',
    ]
    for i in range(1, n + 1):
        content_types.append(
            f'  <Override PartName="/xl/worksheets/sheet{i}.xml" '
            'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        )
    content_types.append("</Types>")

    root_rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>
</Relationships>"""

    wb_lines = [
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">',
        "  <sheets>",
    ]
    wb_rels = [
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">',
    ]
    for i, sh in enumerate(sheets, start=1):
        wb_lines.append(f'    <sheet name="{escape(sh.name)}" sheetId="{i}" r:id="rId{i}"/>')
        wb_rels.append(
            f'  <Relationship Id="rId{i}" '
            f'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
            f'Target="worksheets/sheet{i}.xml"/>'
        )
    wb_lines.append("  </sheets>")
    wb_lines.append('  <calcPr calcId="191029" fullCalcOnLoad="1"/>')
    wb_lines.append("</workbook>")
    wb_rels.append(
        f'  <Relationship Id="rId{n + 1}" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" '
        'Target="styles.xml"/>'
    )
    wb_rels.append("</Relationships>")

    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", "\n".join(content_types))
        zf.writestr("_rels/.rels", root_rels)
        zf.writestr("xl/workbook.xml", "\n".join(wb_lines))
        zf.writestr("xl/_rels/workbook.xml.rels", "\n".join(wb_rels))
        zf.writestr("xl/styles.xml", _styles_xml())
        for i, sh in enumerate(sheets, start=1):
            zf.writestr(f"xl/worksheets/sheet{i}.xml", sh.to_xml())
