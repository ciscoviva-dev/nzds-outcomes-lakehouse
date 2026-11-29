/**
 * Checks every external URL referenced in source and docs.
 *
 * A dead source link is invisible in a build — the page still renders, it just
 * sends readers nowhere. Run this before deploying:
 *
 *   npm run lint:links
 */

import { readdirSync, readFileSync } from "node:fs";
import { extname, join } from "node:path";

function walk(dir, out = []) {
  let entries;
  try {
    entries = readdirSync(dir, { withFileTypes: true });
  } catch {
    return out;
  }
  for (const e of entries) {
    const p = join(dir, e.name);
    if (e.isDirectory()) walk(p, out);
    else if ([".ts", ".tsx", ".js", ".mjs", ".md"].includes(extname(e.name))) out.push(p);
  }
  return out;
}

const files = [...walk("src"), ...walk("app"), "README.md"].filter((f, i, a) => a.indexOf(f) === i);

const urls = new Set();
for (const f of files) {
  let text;
  try {
    text = readFileSync(f, "utf8");
  } catch {
    continue;
  }
  for (const m of text.matchAll(/https?:\/\/[^\s"'`)<>]+/g)) {
    urls.add(m[0].replace(/[.,;:]+$/, ""));
  }
}

// links that are expected to be unreachable from an automated client
const SKIP = [/localhost/, /127\.0\.0\.1/, /schema\.org/];
const targets = [...urls].filter((u) => !SKIP.some((re) => re.test(u))).sort();

console.log(`checking ${targets.length} external links…\n`);

let broken = 0;
for (const url of targets) {
  try {
    let res = await fetch(url, {
      redirect: "follow",
      headers: { "user-agent": "Mozilla/5.0 (link-check)" },
    });
    if (res.status === 405 || res.status === 403) {
      // some hosts reject HEAD-like clients; retry as a plain GET
      res = await fetch(url, {
        redirect: "follow",
        headers: { "user-agent": "Mozilla/5.0 (link-check)" },
      });
    }
    const ok = res.status < 400;
    if (!ok) broken++;
    console.log(`${String(res.status).padEnd(4)} ${ok ? "ok  " : "DEAD"} ${url}`);
  } catch (err) {
    broken++;
    console.log(`ERR  DEAD ${url}  (${err.message})`);
  }
}

console.log(`\n${targets.length - broken}/${targets.length} reachable`);
if (broken) {
  console.error(`\n${broken} broken link(s).`);
  process.exit(1);
}
