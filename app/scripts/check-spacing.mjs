/**
 * Spacing audit for the rendered site.
 *
 * Strips markup in a way that preserves block boundaries, then looks for text
 * that has run together — the class of bug JSX whitespace trimming causes
 * (`<strong>851,000</strong> people` silently becoming `851,000people`).
 *
 * Requires a running server:
 *   npm run start -- -p 3011 &
 *   node scripts/check-spacing.mjs http://127.0.0.1:3011
 */

const base = (process.argv[2] ?? "http://127.0.0.1:3012").replace(/\/$/, "");

// discover real routes from the home page so this does not rot when slugs change
async function discover() {
  const paths = new Set(["/", "/method"]);
  try {
    const html = await (await fetch(base + "/")).text();
    const links = [...html.matchAll(/href="(\/[a-z0-9\-/]+)"/gi)].map((m) => m[1]);
    const areas = links.filter((p) => p.startsWith("/area/")).slice(0, 3);
    const measures = [...new Set(links.filter((p) => p.startsWith("/measure/")))].slice(0, 3);
    [...areas, ...measures].forEach((p) => paths.add(p));
    // follow one area to reach its measure links, which the home page does not list
    if (!measures.length && areas.length) {
      const sub = await (await fetch(base + areas[0])).text();
      const found = [...sub.matchAll(/href="(\/measure\/[a-z0-9\-]+)"/gi)].map((m) => m[1]);
      found.slice(0, 3).forEach((p) => paths.add(p));
    }
  } catch {
    /* discovery is best-effort */
  }
  return [...paths].slice(0, 9);
}

const PATHS = await discover();

// block-level boundaries become newlines; inline tags disappear
const BLOCK =
  /<\/?(p|div|li|ul|ol|h1|h2|h3|h4|h5|h6|td|th|tr|table|thead|tbody|section|article|nav|header|footer|dd|dt|dl|figure|figcaption|blockquote|pre|details|summary|br|hr)\b[^>]*>/gi;

const dec = (s) =>
  s
    .replace(/&nbsp;/g, " ")
    .replace(/&amp;/g, "&")
    .replace(/&#x27;|&#39;/g, "'")
    .replace(/&quot;/g, '"')
    .replace(/&lt;/g, "<")
    .replace(/&gt;/g, ">")
    .replace(/&minus;/g, "−")
    .replace(/&#xB1;|&plusmn;/g, "±")
    .replace(/&#x2013;|&ndash;/g, "–")
    .replace(/&#x2014;|&mdash;/g, "—")
    .replace(/&#x([0-9a-f]+);/gi, (_, h) => String.fromCharCode(parseInt(h, 16)))
    .replace(/&#(\d+);/g, (_, d) => String.fromCharCode(Number(d)));

// things that are genuinely wrong in prose (code blocks are excluded below)
const CHECKS = [
  ["number glued to word", /\b\d[\d,.]*[a-z]{2,}\b/g],
  ["word glued to number", /\b[a-z]{3,}\d{2,}\b/g],
  ["no space after period", /[a-z]\.[A-Z][a-z]/g],
  ["space before punctuation", /\s[,.;:](?=\s)/g],
  ["percent detached", /\d\s%/g],
  ["double space", /[^\s]  +[^\s]/g],
];

let problems = 0;

for (const path of PATHS) {
  const url = base + path;
  let html;
  try {
    html = await (await fetch(url)).text();
  } catch (e) {
    console.error(`cannot reach ${url} — is the server running? (${e.message})`);
    process.exit(2);
  }

  const text = dec(
    html
      .replace(/<script[\s\S]*?<\/script>/gi, "\n")
      .replace(/<style[\s\S]*?<\/style>/gi, "\n")
      .replace(/<svg[\s\S]*?<\/svg>/gi, "\n")
      // code samples and their captured output are not prose; inline <code> is,
      // so it is left in place
      .replace(/<pre[\s\S]*?<\/pre>/gi, "\n")
      .replace(/<option[\s\S]*?<\/option>/gi, "\n")
      .replace(BLOCK, "\n")
      .replace(/<[^>]+>/g, ""),
  );

  const found = [];
  for (const [label, re] of CHECKS) {
    for (const m of text.matchAll(re)) {
      const i = Math.max(0, m.index - 40);
      found.push(`${label}: …${text.slice(i, m.index + m[0].length + 40).replace(/\s+/g, " ").trim()}…`);
    }
  }

  if (found.length) {
    problems += found.length;
    console.log(`\n${path} — ${found.length} issue(s)`);
    found.slice(0, 10).forEach((f) => console.log("  " + f));
  } else {
    console.log(`${path} — clean`);
  }
}

console.log(problems ? `\n${problems} spacing issue(s) found` : "\nno spacing issues found");
process.exit(problems ? 1 : 0);
