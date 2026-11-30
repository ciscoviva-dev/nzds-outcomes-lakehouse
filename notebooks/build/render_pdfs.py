"""Render standalone HTML and A4 PDFs for all NZDS Markdown reports and executed Jupyter notebooks.

Runs strictly AFTER verify_all.py passes so PDFs and static web assets are always validated.
Copies rendered HTML, PDFs, and the live .xlsx workbook into app/public/reports/ for the Next.js /analysis page."""

from __future__ import annotations

import base64
import html
import io
import re
import shutil
import subprocess
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import nbformat
from nbconvert import HTMLExporter

BUILD_DIR = Path(__file__).resolve().parent
NOTEBOOKS_DIR = BUILD_DIR.parent
DOCS_DIR = NOTEBOOKS_DIR.parent / "docs"
REPORTS_DIR = NOTEBOOKS_DIR / "reports"
PDF_OUT_DIR = REPORTS_DIR / "pdf"
HTML_OUT_DIR = REPORTS_DIR / "html"
PUBLIC_REPORTS_DIR = NOTEBOOKS_DIR.parent / "app" / "public" / "reports"


def _latex_to_svg_or_html(tex: str, display: bool) -> str:
    """Render LaTeX math offline to inline vector SVG via matplotlib mathtext (with clean HTML fallback for cases/underbrace)."""
    cleaned = (
        tex.strip()
        .replace(r"\tfrac", r"\frac")
        .replace(r"\mathbb{E}", "E")
        .replace(r"\mathbb{I}", "I")
        .replace(r"\mathbb{R}", "R")
        .replace(r"\mathbb{N}", "N")
        .replace(r"\mathcal{D}", "D")
        .replace(r"\mathcal{A}", "A")
        .replace(r"\mathcal{N}", "N")
        .replace(r"\Big[", "[")
        .replace(r"\Big]", "]")
        .replace(r"\big(", "(")
        .replace(r"\big)", ")")
        .replace(r"\!", "")
        .replace(r"\;", " ")
        .replace(r"\,", " ")
        .replace(r"\quad", "  ")
        .replace(r"\qquad", "    ")
        .replace(r"\text{", r"\mathrm{")
        .replace(r"\mathbf{", r"\mathbf{")
    )
    # Complex multi-line environments (\begin{cases}, \underbrace, \stackrel) -> clean styled math block
    if any(tok in tex for tok in (r"\begin{cases}", r"\underbrace", r"\stackrel", r"\pmod")):
        readable = (
            html.escape(tex.strip())
            .replace(r"\begin{cases}", "{ ")
            .replace(r"\end{cases}", " }")
            .replace(r"\\[4pt]", "  |  ")
            .replace("&amp;", " ")
            .replace(r"\tfrac{2}{3}", "2/3")
            .replace(r"\tfrac{1}{6}", "1/6")
            .replace(r"\equiv", "≡")
            .replace(r"\pmod 3", "(mod 3)")
            .replace(r"\theta", "θ")
            .replace(r"\Delta", "Δ")
            .replace(r"\varepsilon", "ε")
            .replace(r"\sigma", "σ")
            .replace(r"\beta", "β")
            .replace(r"\propto", "∝")
            .replace(r"\sum", "∑")
            .replace(r"\text", "")
        )
        cls = "math-fallback-block" if display else "math-fallback-inline"
        return f'<span class="{cls}">{readable}</span>'

    try:
        fig = plt.figure(figsize=(0.01, 0.01))
        fontsize = 11.5 if display else 10.2
        fig.text(0, 0, f"${cleaned}$", fontsize=fontsize, color="#1f2937")
        buf = io.BytesIO()
        fig.savefig(buf, format="svg", bbox_inches="tight", pad_inches=0.03, transparent=True)
        plt.close(fig)
        svg = buf.getvalue().decode("utf-8")
        svg = svg[svg.find("<svg"):]
        wrap_cls = "math-svg-block" if display else "math-svg-inline"
        return f'<span class="{wrap_cls}">{svg}</span>'
    except Exception:
        plt.close("all")
        cls = "math-fallback-block" if display else "math-fallback-inline"
        return f'<code class="{cls}">{html.escape(tex.strip())}</code>'


def _inline_md(text: str, base_dir: Path = REPORTS_DIR) -> str:
    """Convert inline GFM formatting, math ($...$), code (`...`), bold, italic, and links to HTML."""
    repo_root = NOTEBOOKS_DIR.parent
    # Protect inline code spans first
    code_tokens: list[str] = []

    def save_code(m: re.Match[str]) -> str:
        code_tokens.append(f"<code>{html.escape(m.group(1))}</code>")
        return f"@@CODE_{len(code_tokens) - 1}@@"

    text = re.sub(r"`([^`]+)`", save_code, text)

    # Protect escaped literal \$
    text = text.replace(r"\$", "@@LITERAL_DOLLAR@@")

    # Inline math $...$
    math_tokens: list[str] = []

    def save_math(m: re.Match[str]) -> str:
        math_tokens.append(_latex_to_svg_or_html(m.group(1), display=False))
        return f"@@MATH_{len(math_tokens) - 1}@@"

    text = re.sub(r"\$([^$\n]+?)\$", save_math, text)

    # Escape HTML on remaining prose
    text = html.escape(text)

    # Images ![alt](path) -> embedded base64 PNG
    def repl_img(m: re.Match[str]) -> str:
        alt, rel = html.unescape(m.group(1)), html.unescape(m.group(2))
        img_path = (base_dir / rel).resolve()
        if img_path.exists():
            b64 = base64.b64encode(img_path.read_bytes()).decode("ascii")
            return f'<figure class="report-fig"><img src="data:image/png;base64,{b64}" alt="{html.escape(alt)}"/><figcaption>{html.escape(alt)}</figcaption></figure>'
        return f'<p><em>[Image: {html.escape(alt)}]</em></p>'

    text = re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", repl_img, text)

    # Links [label](href)
    def repl_link(m: re.Match[str]) -> str:
        lbl, href = m.group(1), html.unescape(m.group(2))
        if not href.startswith(("http://", "https://", "mailto:", "#")):
            path_part, sep, frag = href.partition("#")
            anchor = f"#{frag}" if sep else ""
            target = (base_dir / path_part).resolve()
            if target.parent == NOTEBOOKS_DIR and target.suffix == ".ipynb":
                href = f"../notebooks/{target.stem}.html{anchor}"
            elif target.parent == REPORTS_DIR and target.suffix == ".md":
                href = f"./{target.stem}.html{anchor}"
            elif target == (DOCS_DIR / "DESIGN.md").resolve():
                href = f"./SYSTEM_DESIGN_DOCUMENT.html{anchor}"
            elif target == (REPORTS_DIR / "nzds_calculations_validation.xlsx").resolve():
                href = "../nzds_calculations_validation.xlsx"
            elif target.is_relative_to(repo_root):
                rel_posix = target.relative_to(repo_root).as_posix()
                href = f"https://github.com/ciscoviva-dev/nzds-outcomes-lakehouse/blob/main/{rel_posix}{anchor}"
        return f'<a href="{html.escape(href)}">{lbl}</a>'

    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", repl_link, text)

    # Bold & italic
    text = re.sub(r"\*\*\*([^*]+)\*\*\*", r"<strong><em>\1</em></strong>", text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"\*([^*\n]+)\*", r"<em>\1</em>", text)

    for idx, mhtml in enumerate(math_tokens):
        text = text.replace(f"@@MATH_{idx}@@", mhtml)
    for idx, chtml in enumerate(code_tokens):
        text = text.replace(f"@@CODE_{idx}@@", chtml)
    text = text.replace("@@LITERAL_DOLLAR@@", "$")
    return text


def md_to_standalone_html(md_path: Path) -> str:
    raw = md_path.read_text(encoding="utf-8")
    bdir = md_path.parent

    # Replace display math $$...$$ blocks first
    disp_tokens: list[str] = []

    def save_disp(m: re.Match[str]) -> str:
        disp_tokens.append(f'<div class="math-display">{_latex_to_svg_or_html(m.group(1), display=True)}</div>')
        return f"\n@@DISP_MATH_{len(disp_tokens) - 1}@@\n"

    raw = re.sub(r"\$\$(.*?)\$\$", save_disp, raw, flags=re.DOTALL)

    lines = raw.splitlines()
    out: list[str] = []
    i = 0
    title_str = md_path.stem

    while i < len(lines):
        ln = lines[i]
        stripped = ln.strip()

        if not stripped:
            i += 1
            continue

        if stripped.startswith("@@DISP_MATH_") and stripped.endswith("@@"):
            idx = int(stripped.replace("@@DISP_MATH_", "").replace("@@", ""))
            out.append(disp_tokens[idx])
            i += 1
            continue

        if stripped == "---":
            out.append("<hr/>")
            i += 1
            continue

        # Fenced code block
        if stripped.startswith("```"):
            lang = stripped[3:].strip()
            code_lines = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code_lines.append(html.escape(lines[i]))
                i += 1
            i += 1
            out.append(f'<pre class="code-block" data-lang="{html.escape(lang)}"><code>' + "\n".join(code_lines) + "</code></pre>")
            continue

        # Headings
        m_hdr = re.match(r"^(#{1,4})\s+(.*)$", stripped)
        if m_hdr:
            lvl = len(m_hdr.group(1))
            htxt = m_hdr.group(2)
            if lvl == 1 and title_str == md_path.stem:
                title_str = re.sub(r"[`*_]", "", htxt)
            out.append(f"<h{lvl}>{_inline_md(htxt, bdir)}</h{lvl}>")
            i += 1
            continue

        # Blockquotes / GitHub Alerts (> [!IMPORTANT], > [!NOTE], > ...)
        if stripped.startswith(">"):
            q_lines = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                q_lines.append(re.sub(r"^>\s?", "", lines[i].strip()))
                i += 1
            first_q = q_lines[0] if q_lines else ""
            alert_cls = "callout"
            if first_q.startswith("[!IMPORTANT]"):
                alert_cls = "callout callout-important"
                q_lines[0] = first_q.replace("[!IMPORTANT]", "**Important:**").strip()
            elif first_q.startswith("[!NOTE]"):
                alert_cls = "callout callout-note"
                q_lines[0] = first_q.replace("[!NOTE]", "**Note:**").strip()
            out.append(f'<div class="{alert_cls}"><p>' + "<br/>".join(_inline_md(ql, bdir) for ql in q_lines if ql) + "</p></div>")
            continue

        # Markdown Table
        if "|" in stripped and i + 1 < len(lines) and re.match(r"^\|?[\s:-]+\|", lines[i + 1].strip()):
            hdr_cells = [c.strip() for c in stripped.strip("|").split("|")]
            align_cells = [c.strip() for c in lines[i + 1].strip().strip("|").split("|")]
            aligns = [
                "right" if c.endswith(":") and not c.startswith(":") else ("center" if c.startswith(":") and c.endswith(":") else "left")
                for c in align_cells
            ]
            i += 2
            t_rows = []
            while i < len(lines) and "|" in lines[i].strip() and lines[i].strip():
                t_rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            th_html = "".join(
                f'<th style="text-align:{aligns[idx] if idx < len(aligns) else "left"}">{_inline_md(hc, bdir)}</th>'
                for idx, hc in enumerate(hdr_cells)
            )
            tb_html = []
            for rcells in t_rows:
                tds = "".join(
                    f'<td style="text-align:{aligns[idx] if idx < len(aligns) else "left"}">{_inline_md(rc, bdir)}</td>'
                    for idx, rc in enumerate(rcells)
                )
                tb_html.append(f"<tr>{tds}</tr>")
            out.append(f'<div class="table-wrap"><table><thead><tr>{th_html}</tr></thead><tbody>{"".join(tb_html)}</tbody></table></div>')
            continue

        # Lists (-, *, 1.)
        if re.match(r"^([-*]|\d+\.)\s+", stripped):
            is_ol = bool(re.match(r"^\d+\.\s+", stripped))
            tag = "ol" if is_ol else "ul"
            items: list[str] = []
            while i < len(lines):
                s_item = lines[i].strip()
                m_li = re.match(r"^([-*]|\d+\.)\s+(.*)$", s_item)
                if m_li:
                    items.append(_inline_md(m_li.group(2), bdir))
                    i += 1
                elif lines[i].startswith("  ") and items:
                    items[-1] += "<br/>" + _inline_md(s_item, bdir)
                    i += 1
                else:
                    break
            out.append(f"<{tag}>" + "".join(f"<li>{it}</li>" for it in items) + f"</{tag}>")
            continue

        # Paragraph
        p_lines = [stripped]
        i += 1
        while (
            i < len(lines)
            and lines[i].strip()
            and not lines[i].strip().startswith(("#", ">", "```", "---", "@@DISP_MATH_"))
            and not re.match(r"^([-*]|\d+\.)\s+", lines[i].strip())
            and not ("|" in lines[i].strip() and i + 1 < len(lines) and re.match(r"^\|?[\s:-]+\|", lines[i + 1].strip()))
        ):
            p_lines.append(lines[i].strip())
            i += 1
        out.append(f"<p>{_inline_md(' '.join(p_lines), bdir)}</p>")

    body_html = "\n".join(out)
    return f"""<!DOCTYPE html>
<html lang="en-NZ">
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1"/>
  <title>{html.escape(title_str)}</title>
  <style>
    @page {{ size: A4; margin: 16mm 15mm 16mm 15mm; }}
    * {{ box-sizing: border-box; }}
    body {{
      font-family: Georgia, "Times New Roman", serif;
      color: #1f2937;
      background: #fbfaf5;
      line-height: 1.58;
      font-size: 10.5pt;
      max-width: 920px;
      margin: 0 auto;
      padding: 28px 32px;
    }}
    @media print {{
      body {{ background: #ffffff; padding: 0; max-width: none; font-size: 9.8pt; }}
      .no-print {{ display: none !important; }}
      h2, h3 {{ page-break-after: avoid; }}
      table, figure, .callout {{ page-break-inside: avoid; }}
    }}
    h1, h2, h3, h4 {{ font-family: "Segoe UI", system-ui, -apple-system, sans-serif; color: #2c1e47; line-height: 1.25; }}
    h1 {{ font-size: 19pt; border-bottom: 2.5px solid #2c1e47; padding-bottom: 10px; margin-top: 0; }}
    h2 {{ font-size: 14pt; color: #1f5f6b; border-bottom: 1px solid #e5e2d5; padding-bottom: 5px; margin-top: 26px; }}
    h3 {{ font-size: 11.5pt; color: #2c1e47; margin-top: 18px; }}
    p, li {{ font-family: "Segoe UI", system-ui, -apple-system, sans-serif; }}
    a {{ color: #1f5f6b; text-decoration: underline; }}
    hr {{ border: none; border-top: 1px solid #e2dec9; margin: 22px 0; }}
    code {{
      font-family: Consolas, "Courier New", monospace;
      font-size: 9.2pt;
      background: #f1efe4;
      color: #2c1e47;
      padding: 1px 5px;
      border-radius: 4px;
    }}
    pre.code-block {{
      background: #1e293b;
      color: #f8fafc;
      padding: 12px 14px;
      border-radius: 6px;
      overflow-x: auto;
      font-size: 8.8pt;
    }}
    pre.code-block code {{ background: transparent; color: inherit; padding: 0; }}
    .table-wrap {{ overflow-x: auto; margin: 14px 0; }}
    table {{ width: 100%; border-collapse: collapse; font-family: "Segoe UI", system-ui, sans-serif; font-size: 8.8pt; }}
    th {{ background: #2c1e47; color: #ffffff; font-weight: 600; padding: 7px 8px; border: 1px solid #2c1e47; }}
    td {{ padding: 6px 8px; border: 1px solid #dcd8c8; background: #ffffff; vertical-align: top; }}
    tr:nth-child(even) td {{ background: #f8f6ee; }}
    .callout {{
      background: #f3effa;
      border-left: 4px solid #493276;
      padding: 10px 14px;
      border-radius: 4px;
      margin: 14px 0;
      font-size: 9.6pt;
    }}
    .callout-note {{ background: #e8f4f6; border-left-color: #1f5f6b; }}
    figure.report-fig {{ margin: 18px 0; text-align: center; background: #ffffff; border: 1px solid #e2dec9; border-radius: 8px; padding: 10px; }}
    figure.report-fig img {{ max-width: 100%; height: auto; }}
    figure.report-fig figcaption {{ font-family: "Segoe UI", sans-serif; font-size: 8.8pt; color: #4b5563; margin-top: 6px; }}
    .math-display {{ text-align: center; margin: 14px 0; overflow-x: auto; }}
    .math-svg-inline svg {{ vertical-align: middle; height: 1.35em; width: auto; }}
    .math-svg-block svg {{ max-width: 100%; height: auto; }}
    .math-fallback-block {{ display: block; background: #f4f2e8; padding: 8px 12px; border-radius: 6px; font-family: Cambria, Georgia, serif; font-size: 10pt; }}
    .banner-disclaimer {{
      font-family: "Segoe UI", sans-serif; font-size: 8.5pt; color: #4b5563;
      border-top: 1px solid #e2dec9; margin-top: 28px; padding-top: 10px;
    }}
  </style>
</head>
<body>
{body_html}
<div class="banner-disclaimer">
  Independent analytical &amp; data-engineering prototype built on published NZ Disability Strategy (2026–2030) baseline data and Stats NZ Open Data (CC BY 4.0) — not an official publication of Whaikaha – Ministry of Disabled People.
</div>
</body>
</html>"""


def nb_to_standalone_html(nb_path: Path) -> str:
    nb = nbformat.read(nb_path, as_version=4)
    exporter = HTMLExporter()
    exporter.template_name = "classic"
    body, _ = exporter.from_notebook_node(nb)
    print_fix_css = """
    <style>
      @page { size: A4 landscape; margin: 12mm; }
      @media print {
        body { font-size: 9pt; }
        pre, .output_subarea { white-space: pre-wrap !important; word-break: break-word !important; overflow: visible !important; }
        img { max-width: 100% !important; height: auto !important; page-break-inside: avoid; }
      }
    </style>
    """
    return body.replace("</head>", print_fix_css + "\n</head>", 1)


def _find_browser_cli() -> str | None:
    candidates = [
        shutil.which("msedge"),
        shutil.which("google-chrome"),
        shutil.which("chromium-browser"),
        shutil.which("chromium"),
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    ]
    for c in candidates:
        if c and Path(c).exists():
            return str(c)
    return None


def html_files_to_pdfs(pairs: list[tuple[Path, Path, bool]]) -> None:
    """Convert [(html_path, pdf_path, landscape), ...] via Playwright if browsers installed, else headless Edge/Chrome CLI."""
    # Try Playwright first
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            for hpath, ppath, is_land in pairs:
                ppath.parent.mkdir(parents=True, exist_ok=True)
                page.goto(hpath.resolve().as_uri(), wait_until="load")
                page.pdf(
                    path=str(ppath),
                    format="A4",
                    landscape=is_land,
                    print_background=True,
                    margin={"top": "14mm", "bottom": "14mm", "left": "13mm", "right": "13mm"},
                )
            browser.close()
        return
    except Exception:
        pass

    browser_bin = _find_browser_cli()
    if not browser_bin:
        raise RuntimeError("Neither Playwright Chromium nor Edge/Chrome headless binary found for PDF export.")

    for hpath, ppath, _ in pairs:
        ppath.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            [
                browser_bin,
                "--headless",
                "--no-sandbox",
                "--disable-dev-shm-usage",
                "--disable-gpu",
                "--no-pdf-header-footer",
                f"--print-to-pdf={ppath}",
                hpath.resolve().as_uri(),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )


def render_all() -> None:
    PDF_OUT_DIR.mkdir(parents=True, exist_ok=True)
    HTML_OUT_DIR.mkdir(parents=True, exist_ok=True)
    pub_pdf = PUBLIC_REPORTS_DIR / "pdf"
    pub_html = PUBLIC_REPORTS_DIR / "html"
    pub_nb = PUBLIC_REPORTS_DIR / "notebooks"
    for d in (pub_pdf, pub_html, pub_nb):
        d.mkdir(parents=True, exist_ok=True)

    pdf_jobs: list[tuple[Path, Path, bool]] = []

    # 1. Render all Markdown reports + System Design Document -> HTML + A4 Portrait PDF
    md_sources = list(sorted(REPORTS_DIR.glob("*.md")))
    design_doc = DOCS_DIR / "DESIGN.md"
    if design_doc.exists():
        md_sources.append(design_doc)

    for md_file in md_sources:
        stem_out = "SYSTEM_DESIGN_DOCUMENT" if md_file.name == "DESIGN.md" else md_file.stem
        h_str = md_to_standalone_html(md_file)
        h_out = HTML_OUT_DIR / f"{stem_out}.html"
        h_out.write_text(h_str, encoding="utf-8")
        shutil.copy2(h_out, pub_html / h_out.name)
        pdf_jobs.append((h_out, PDF_OUT_DIR / f"{stem_out}.pdf", False))

    # 2. Render all 3 executed Jupyter notebooks -> HTML + A4 Landscape PDF (wide stdout tables fit cleanly!)
    for nb_file in sorted(NOTEBOOKS_DIR.glob("*.ipynb")):
        nb_html = nb_to_standalone_html(nb_file)
        h_nb_out = HTML_OUT_DIR / f"{nb_file.stem}.html"
        h_nb_out.write_text(nb_html, encoding="utf-8")
        shutil.copy2(h_nb_out, pub_nb / h_nb_out.name)
        pdf_jobs.append((h_nb_out, PDF_OUT_DIR / f"{nb_file.stem}.pdf", True))

    html_files_to_pdfs(pdf_jobs)

    # Copy all generated PDFs + live Excel workbook into app/public/reports/ for static web download
    for _, ppath, _ in pdf_jobs:
        assert ppath.exists() and ppath.stat().st_size > 5_000, f"Empty or missing PDF: {ppath}"
        shutil.copy2(ppath, pub_pdf / ppath.name)

    xlsx_src = REPORTS_DIR / "nzds_calculations_validation.xlsx"
    if xlsx_src.exists():
        shutil.copy2(xlsx_src, PUBLIC_REPORTS_DIR / xlsx_src.name)

    print(f"Rendered {len(pdf_jobs)} standalone HTML + A4 PDF documents into {PDF_OUT_DIR} and synced to {PUBLIC_REPORTS_DIR}")


if __name__ == "__main__":
    render_all()
