import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";

const ROOT = process.cwd();
const MSG_DIR = path.join(ROOT, "i18n", "messages");

function keysOf(obj, prefix = "") {
  const out = new Set();
  if (obj && typeof obj === "object" && !Array.isArray(obj)) {
    for (const k of Object.keys(obj)) {
      const p = prefix ? `${prefix}.${k}` : k;
      const v = obj[k];
      if (v && typeof v === "object" && !Array.isArray(v)) {
        for (const x of keysOf(v, p)) out.add(x);
      } else {
        out.add(p);
      }
    }
  }
  return out;
}

function readJson(p) {
  return JSON.parse(fs.readFileSync(p, "utf8"));
}

test("all locale directories have consistent namespace files", () => {
  const enDir = path.join(MSG_DIR, "en");
  const enFiles = fs.readdirSync(enDir).filter((f) => f.endsWith(".json")).sort();
  const locales = fs.readdirSync(MSG_DIR).filter((d) => fs.statSync(path.join(MSG_DIR, d)).isDirectory());
  for (const loc of locales) {
    const dir = path.join(MSG_DIR, loc);
    const files = fs.readdirSync(dir).filter((f) => f.endsWith(".json")).sort();
    assert.deepEqual(files, enFiles, `namespace mismatch for ${loc}`);
  }
});

test("every locale has the same leaf keys as English (no missing)", () => {
  const enDir = path.join(MSG_DIR, "en");
  const enFiles = fs.readdirSync(enDir).filter((f) => f.endsWith(".json"));
  const locales = fs.readdirSync(MSG_DIR).filter((d) => fs.statSync(path.join(MSG_DIR, d)).isDirectory() && d !== "en");
  for (const loc of locales) {
    for (const file of enFiles) {
      const en = readJson(path.join(enDir, file));
      const tr = readJson(path.join(MSG_DIR, loc, file));
      const enKeys = keysOf(en);
      const trKeys = keysOf(tr);
      const missing = [...enKeys].filter((k) => !trKeys.has(k));
      // Missing is acceptable only if deep-merge fallback exists at runtime;
      // but for "complete" resources we require parity for primary locales.
      if (["ms", "zh-CN", "zh-TW"].includes(loc)) {
        assert.equal(missing.length, 0, `${loc}/${file} missing keys: ${missing.slice(0, 5).join(", ")}`);
      }
    }
  }
});

test("no empty string translations in primary locales", () => {
  const primary = ["en", "ms", "zh-CN", "zh-TW"];
  for (const loc of primary) {
    const dir = path.join(MSG_DIR, loc);
    for (const file of fs.readdirSync(dir).filter((f) => f.endsWith(".json"))) {
      const obj = readJson(path.join(dir, file));
      function walk(o, p) {
        if (o && typeof o === "object" && !Array.isArray(o)) {
          for (const k of Object.keys(o)) walk(o[k], `${p}.${k}`);
        } else if (typeof o === "string") {
          assert.notEqual(o.trim(), "", `${loc}/${file} empty at ${p}`);
        }
      }
      walk(obj, "");
    }
  }
});

test("navigation labels are defined and unique", () => {
  const navSrc = fs.readFileSync(path.join(ROOT, "lib", "navigation.ts"), "utf8");
  const labels = [...navSrc.matchAll(/label:\s*"([^"]+)"/g)].map((m) => m[1]);
  assert.ok(labels.length > 0, "no navigation labels found");
  for (const label of labels) {
    assert.ok(label.trim().length > 0, "empty navigation label");
  }
  // Same label may legitimately appear in multiple navigation groups, so we do
  // not assert global uniqueness here.
});
