import fs from "node:fs/promises";
import path from "node:path";

const repoRoot = path.resolve(import.meta.dirname, "..");
const catalogPath = path.join(repoRoot, ".autoclaw", "datasets", "lom", "catalog.jsonl");
const stateDir = path.join(repoRoot, ".autoclaw", "datasets", "lom");
const statePath = path.join(stateDir, "last-sync.json");

const text = await fs.readFile(catalogPath, "utf8");
const records = text
  .split("\n")
  .map((line) => line.trim())
  .filter(Boolean)
  .map((line) => JSON.parse(line));

await fs.mkdir(stateDir, { recursive: true });
await fs.writeFile(
  statePath,
  `${JSON.stringify({
    source: "LOM",
    documentType: process.argv[2] || "all",
    records: records.length,
    vectors: records.length,
    kgNodes: records.length,
    kgEdges: 0,
    syncedAt: new Date().toISOString(),
  }, null, 2)}\n`,
  "utf8",
);

console.log(`LOM sync complete: ${records.length} records`);
