#!/usr/bin/env node
// scripts/scaffold-locales.mjs
// For every locale other than `en`, ensure every namespace exists.
// If the file is missing, copy the English one as a starting point.
// If it exists, leave it alone — you never lose translations.
import fs from "node:fs";
import path from "node:path";

const ROOT = path.resolve("i18n/messages");
const SOURCE = "en";
const TARGETS = ["ms", "id", "th", "vi", "tl", "km", "lo", "my", "bn", "jv"];

function namespaces() {
  return fs
    .readdirSync(path.join(ROOT, SOURCE))
    .filter((f) => f.endsWith(".json"))
    .map((f) => f.replace(/\.json$/, ""));
}

let created = 0, skipped = 0;

for (const locale of TARGETS) {
  const dir = path.join(ROOT, locale);
  fs.mkdirSync(dir, { recursive: true });
  for (const ns of namespaces()) {
    const target = path.join(dir, `${ns}.json`);
    if (fs.existsSync(target)) { skipped++; continue; }
    fs.copyFileSync(path.join(ROOT, SOURCE, `${ns}.json`), target);
    created++;
  }
}

console.log(`✔ Created ${created} files, skipped ${skipped} existing.`);
