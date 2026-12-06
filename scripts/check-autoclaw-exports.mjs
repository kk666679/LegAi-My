#!/usr/bin/env node
// scripts/check-autoclaw-exports.mjs — verify every test's named imports resolve.
import fs from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";

const ROOT = process.cwd();
const TESTS_DIR = path.join(ROOT, "tests/autoclaw");
const IMPORT_RE = /import\s+(?:[A-Za-z_$][\w$]*\s*,?\s*)?(?:\{([^}]+)\})?\s*from\s*['"](\.[^'"]+)['"]/g;

let bad = 0;
for (const entry of fs.readdirSync(TESTS_DIR)) {
  if (!entry.endsWith(".test.js")) continue;
  const tPath = path.join(TESTS_DIR, entry);
  const src = fs.readFileSync(tPath, "utf8");
  for (const m of src.matchAll(IMPORT_RE)) {
    const names = (m[1] ?? "").split(",").map(s => s.trim().split(/\s+as\s+/)[0]).filter(Boolean);
    if (!names.length) continue;
    const modPath = path.resolve(path.dirname(tPath), m[2]);
    if (!fs.existsSync(modPath)) { console.log(`❌ ${entry}: ${m[2]} missing`); bad++; continue; }
    try {
      const mod = await import(pathToFileURL(modPath).href + "?t=" + Date.now());
      const have = new Set(Object.keys(mod));
      const missing = names.filter(n => !have.has(n));
      if (missing.length) { console.log(`❌ ${entry} → ${m[2]}: missing ${missing.join(", ")}`); bad++; }
      else console.log(`✅ ${entry} → ${m[2]}`);
    } catch (e) {
      console.log(`❌ ${entry} → ${m[2]}: ${e.code ?? "ERR"} ${e.message.split("\n")[0]}`); bad++;
    }
  }
}
process.exit(bad ? 1 : 0);
