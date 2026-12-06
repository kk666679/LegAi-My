#!/usr/bin/env node
// scripts/eval-detect.mjs
// Evaluates the content-based locale detector against i18n/data/detect.jsonl.
//
//   node scripts/eval-detect.mjs
//   node scripts/eval-detect.mjs --confusion   # print confusion matrix
//   node scripts/eval-detect.mjs --failures    # print only misclassifications
import fs from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";

const ROOT = process.cwd();
const DATA = path.join(ROOT, "i18n/data/detect.jsonl");

// Use dynamic import to pick up the TS module via tsx or ts-node.
// In production Next.js runs it through the SWC pipeline; here we
// do a lightweight transpile via the same utils folder (TS is fine
// when run with tsx). Fall back to a stub otherwise.
async function loadDetector() {
  try {
    // Works if `tsx` or `ts-node/esm` is registered (recommended).
    const mod = await import(
      pathToFileURL(path.join(ROOT, "i18n/utils/detect-language.ts")).href
    );
    return mod.detectLocaleFromText;
  } catch (e) {
    console.error("Could not load detector. Run with: npx tsx scripts/eval-detect.mjs");
    console.error(e.message);
    process.exit(1);
  }
}

function parseJsonl(raw) {
  return raw
    .split("\n")
    .map((l) => l.trim())
    .filter(Boolean)
    .map((l) => JSON.parse(l));
}

const detect = await loadDetector();
const entries = parseJsonl(fs.readFileSync(DATA, "utf8"));

const args = new Set(process.argv.slice(2));
let correct = 0;
const totals = {};
const hits = {};
const confusion = {};
const failures = [];

for (const e of entries) {
  const r = detect({ text: e.text });
  totals[e.lang] = (totals[e.lang] ?? 0) + 1;
  hits[e.lang] = (hits[e.lang] ?? 0) + (r.locale === e.lang ? 1 : 0);
  if (r.locale === e.lang) correct++;
  else {
    confusion[e.lang] ??= {};
    confusion[e.lang][r.locale] = (confusion[e.lang][r.locale] ?? 0) + 1;
    failures.push({ id: e.id, expected: e.lang, got: r.locale, confidence: r.confidence, method: r.method, text: e.text });
  }
}

const accuracy = (correct / entries.length) * 100;
console.log(`Total entries: ${entries.length}`);
console.log(`Correct:       ${correct}`);
console.log(`Accuracy:      ${accuracy.toFixed(2)}%\n`);

console.log("Per-language accuracy:");
const langs = Object.keys(totals).sort();
for (const l of langs) {
  const pct = ((hits[l] / totals[l]) * 100).toFixed(1);
  const bar = "█".repeat(Math.round((hits[l] / totals[l]) * 20));
  console.log(`  ${l.padEnd(4)} ${hits[l]}/${totals[l]} (${pct.padStart(5)}%) ${bar}`);
}

if (args.has("--confusion")) {
  console.log("\nConfusion matrix (expected → got):");
  for (const expected of Object.keys(confusion)) {
    console.log(`  ${expected}:`);
    for (const [got, n] of Object.entries(confusion[expected])) {
      console.log(`    → ${got}: ${n}`);
    }
  }
}

if (args.has("--failures") || failures.length > 0) {
  console.log("\nMisclassifications:");
  for (const f of failures) {
    console.log(`  [${f.id}] expected ${f.expected} got ${f.got} (${f.method}, ${f.confidence.toFixed(2)})`);
    console.log(`    ${f.text.slice(0, 80)}`);
  }
}

process.exit(accuracy >= 95 ? 0 : 1);
