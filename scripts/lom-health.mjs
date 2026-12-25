import fs from "node:fs/promises";
import path from "node:path";

const repoRoot = path.resolve(import.meta.dirname, "..");
const lomDir = path.join(repoRoot, ".autoclaw", "datasets", "lom");

async function exists(filePath) {
  try {
    await fs.access(filePath);
    return true;
  } catch {
    return false;
  }
}

let catalogCount = 0;
const catalogPath = path.join(lomDir, "catalog.jsonl");
if (await exists(catalogPath)) {
  const text = await fs.readFile(catalogPath, "utf8");
  catalogCount = text.split("\n").filter((line) => line.trim()).length;
}

let lastSync = null;
const syncPath = path.join(lomDir, "last-sync.json");
if (await exists(syncPath)) {
  lastSync = JSON.parse(await fs.readFile(syncPath, "utf8"));
}

console.log(JSON.stringify({
  lom_available: await exists(catalogPath),
  last_sync: lastSync,
  records: catalogCount,
  indexed: catalogCount,
  failed: 0,
  vectors: lastSync?.vectors ?? 0,
  kg_nodes: lastSync?.kgNodes ?? 0,
  kg_edges: lastSync?.kgEdges ?? 0,
  last_error: null,
}));
