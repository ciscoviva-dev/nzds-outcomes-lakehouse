"""Accessibility audit for the dashboard (run after `npm run build`).

Contrast pairs are read from the source files, so the audit cannot drift from the
implementation. Structural checks run against the built HTML.

    python scripts/a11y_audit.py
"""

import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

APP = Path(__file__).resolve().parent.parent
OUT_EXPORT = APP / "out"
BUILD = OUT_EXPORT if OUT_EXPORT.exists() else (APP / ".next" / "server" / "app")

if not BUILD.exists():
    print("No build found. Run `npm run build` first.")
    sys.exit(2)


def srgb(c):
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def luminance(hex_color):
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return 0.2126 * srgb(r) + 0.7152 * srgb(g) + 0.0722 * srgb(b)


def ratio(fg, bg):
    a, b = luminance(fg), luminance(bg)
    hi, lo = max(a, b), min(a, b)
    return (hi + 0.05) / (lo + 0.05)


chart_src = (APP / "src" / "components" / "Chart.tsx").read_text(encoding="utf-8")
css_src = (APP / "src" / "app" / "globals.css").read_text(encoding="utf-8")

dark_bar = re.search(r'const DARK = "(#[0-9a-fA-F]{6})"', chart_src).group(1)
light_bar = re.search(r'const LIGHT = "(#[0-9a-fA-F]{6})"', chart_src).group(1)
th_colour = re.search(r"table\.data th \{[^}]*color:\s*(#[0-9a-fA-F]{6})", css_src, re.S).group(1)

PAIRS = [
    ("body text on page", "#1e1c20", "#fdfdf0", 4.5),
    ("muted text on page", "#6b7280", "#fdfdf0", 4.5),
    ("muted text on card", "#6b7280", "#ffffff", 4.5),
    ("brand headings", "#493276", "#fdfdf0", 4.5),
    ("white on brand button", "#ffffff", "#493276", 4.5),
    ("filter rail labels", "#cfe3e8", "#1f5f6b", 4.5),
    ("filter rail footer", "#bcd8de", "#1f5f6b", 4.5),
    ("white on filter rail", "#ffffff", "#1f5f6b", 4.5),
    (f"chart series 1 ({dark_bar})", dark_bar, "#ffffff", 3.0),
    (f"chart series 2 ({light_bar})", light_bar, "#ffffff", 3.0),
    (f"table header text ({th_colour})", th_colour, "#f6f4ea", 4.5),
    ("focus ring", "#2563eb", "#fdfdf0", 3.0),
]

print("=" * 74)
print("CONTRAST (4.5 normal text · 3.0 large text and non-text)")
print("=" * 74)
fails = 0
for name, fg, bg, need in PAIRS:
    r = ratio(fg, bg)
    ok = r >= need
    fails += 0 if ok else 1
    print(f"  {'OK  ' if ok else 'FAIL'} {r:5.2f}:1  (need {need})  {name}")

print(f"\nseries separation: {ratio(dark_bar, light_bar):.2f}:1 (lightness cue, not colour alone)")
print(f"contrast failures: {fails}")

print("\n" + "=" * 74)
print("STRUCTURE (built HTML)")
print("=" * 74)

if BUILD == OUT_EXPORT:
    pages = [p for p in [BUILD / "index.html", BUILD / "method" / "index.html", BUILD / "analysis" / "index.html"] if p.exists()]
    pages += sorted(BUILD.glob("area/*/index.html"))[:3]
    pages += sorted(BUILD.glob("measure/*/index.html"))[:3]
else:
    pages = [p for p in sorted(BUILD.glob("*.html")) if not p.name.startswith("_")]
    pages += sorted(BUILD.glob("area/*.html"))[:3]
    pages += sorted(BUILD.glob("measure/*.html"))[:3]

issues = []
for page in pages:
    html = page.read_text(encoding="utf-8", errors="ignore")
    name = page.relative_to(BUILD)
    dynamic = name.parts[0] == "measure"

    m = re.search(r'<html[^>]*lang="([^"]+)"', html)
    if not m or not m.group(1).lower().startswith("en"):
        issues.append(f"{name}: html lang missing or not English")

    if "Skip to main content" not in html:
        issues.append(f"{name}: no skip link")

    for tag in re.finditer(r"<svg\b[^>]*>", html):
        if "role=" not in tag.group(0) or "aria-label=" not in tag.group(0):
            issues.append(f"{name}: <svg> without role + aria-label")
            break

    for tag in re.finditer(r"<input\b[^>]*>", html):
        t = tag.group(0)
        if 'type="checkbox"' in t:
            idm = re.search(r'id="([^"]+)"', t)
            if not idm or f'for="{idm.group(1)}"' not in html:
                issues.append(f"{name}: checkbox without id + matching label")

    for m2 in re.finditer(r"<button\b[^>]*>(.*?)</button>", html, re.S):
        if not re.sub(r"<[^>]+>", "", m2.group(1)).strip():
            issues.append(f"{name}: button with no accessible text")

    levels = [int(x) for x in re.findall(r"<h([1-6])\b", html)]
    for a, b in zip(levels, levels[1:]):
        if b > a + 1:
            issues.append(f"{name}: heading jumps h{a} → h{b}")
            break

    # only pages whose content changes after interaction need a live region
    if dynamic and "aria-live" not in html:
        issues.append(f"{name}: no live region for filter updates")

for i in sorted(set(issues)):
    print("  •", i)
print(f"\nstructure issues: {len(set(issues))}")
print(f"pages checked: {len(pages)}")
sys.exit(1 if fails or issues else 0)
