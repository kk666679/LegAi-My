import fs from "node:fs";
import path from "node:path";

type LomRow = {
  actNumber?: string;
  act_number?: string;
  number?: string;
  title?: string;
  shortTitle?: string;
  short_title?: string;
  longTitle?: string;
  long_title?: string;
  [k: string]: unknown;
};

type Citation = {
  type: "mlj" | "act" | "section" | "unknown";
  raw: string;
  actNumber?: string;
  section?: string;
  year?: number;
  volume?: number;
  page?: number;
};

function loadCatalog(): LomRow[] {
  const candidates = [
    path.resolve(process.cwd(), ".autoclaw/datasets/lom/catalog.jsonl"),
    path.resolve(process.cwd(), "backend/multimodal-knowledge-agent/datasets/lom_principal_acts_catalog.json"),
  ];
  for (const p of candidates) {
    if (!fs.existsSync(p)) continue;
    const raw = fs.readFileSync(p, "utf8").trim();
    if (!raw) continue;
    if (p.endsWith(".jsonl")) {
      return raw
        .split(/\r?\n/)
        .filter(Boolean)
        .map((line) => {
          try {
            return JSON.parse(line) as LomRow;
          } catch {
            return null;
          }
        })
        .filter((v): v is LomRow => Boolean(v));
    }
    try {
      const parsed = JSON.parse(raw);
      if (Array.isArray(parsed)) return parsed as LomRow[];
    } catch {
      // ignore
    }
  }
  return [];
}

const CATALOG = loadCatalog();

function normActNumber(row: LomRow): string {
  return String(row.actNumber ?? row.act_number ?? row.number ?? "").trim();
}

function titleOf(row: LomRow): string {
  return String(row.title ?? row.shortTitle ?? row.short_title ?? row.longTitle ?? row.long_title ?? "").trim();
}

export function searchLomCatalog(query: string, opts?: { limit?: number }) {
  const q = String(query || "").trim().toLowerCase();
  const limit = Math.max(1, Math.min(opts?.limit ?? 20, 100));
  if (!q) return [];

  const scored = CATALOG.map((row) => {
    const act = normActNumber(row);
    const title = titleOf(row);
    const actLower = act.toLowerCase();
    const titleLower = title.toLowerCase();
    let relevance = 0;
    if (actLower === q) relevance = 100;
    else if (actLower.startsWith(q)) relevance = 90;
    else if (actLower.includes(q)) relevance = 75;
    else if (titleLower.includes(q)) relevance = 60;
    return { row, actNumber: act, title, relevance };
  })
    .filter((x) => x.relevance > 0)
    .sort((a, b) => b.relevance - a.relevance || a.actNumber.localeCompare(b.actNumber))
    .slice(0, limit);

  return scored.map(({ actNumber, title, relevance, row }) => ({
    actNumber,
    title,
    relevance,
    source: "LOM",
    ...row,
  }));
}

export function extractCitations(text: string): Citation[] {
  const out: Citation[] = [];
  const src = String(text || "");

  const mljRe = /\[(\d{4})\]\s+(\d+)\s+MLJ\s+(\d+)/g;
  for (const m of src.matchAll(mljRe)) {
    out.push({
      type: "mlj",
      raw: m[0],
      year: Number(m[1]),
      volume: Number(m[2]),
      page: Number(m[3]),
    });
  }

  const actRe = /\bAct\s+([A-Za-z0-9]+)\b/gi;
  for (const m of src.matchAll(actRe)) {
    out.push({ type: "act", raw: m[0], actNumber: m[1] });
  }

  const sectionRe = /\b(?:s\.?|section)\s*(\d+[A-Za-z]?(?:\([^)]+\))*)/gi;
  for (const m of src.matchAll(sectionRe)) {
    out.push({ type: "section", raw: m[0], section: m[1] });
  }

  return out;
}

export function detectUnsupportedAssertions(text: string): Array<{ sentence: string; reason: string }> {
  const sentences = String(text || "")
    .split(/(?<=[.!?])\s+/)
    .map((s) => s.trim())
    .filter(Boolean);
  const flagged: Array<{ sentence: string; reason: string }> = [];
  for (const sentence of sentences) {
    const lower = sentence.toLowerCase();
    const hasModal = /\b(must|shall|will|always|never)\b/.test(lower);
    const hasAuthority = /\b(act|section|s\.|art\.|article|case|v\.|mlj|clj)\b/i.test(sentence) || /\[\d{4}\]/.test(sentence);
    if (hasModal && !hasAuthority) {
      flagged.push({ sentence, reason: "Normative/legal assertion without cited authority" });
    }
  }
  return flagged;
}

export function citationCoverage(text: string): { coverage: number; cited: number; total: number } {
  const assertions = detectUnsupportedAssertions(String(text || "") + " ").length;
  const citations = extractCitations(text).length;
  const total = assertions + citations;
  const cited = citations;
  const coverage = total === 0 ? 0 : Math.max(0, Math.min(1, cited / total));
  return { coverage, cited, total };
}

const proc = (name: string) => ({ _type: "procedure", name });

export const draftingRouter = {
  lomSearch: proc("lomSearch"),
  insertCitation: proc("insertCitation"),
  validateCitation: proc("validateCitation"),
  retrieveEvidence: proc("retrieveEvidence"),
  listEvidence: proc("listEvidence"),
  quality: proc("quality"),
  aiSuggest: proc("aiSuggest"),
  generate: proc("generate"),
  jobStatus: proc("jobStatus"),
  cancelJob: proc("cancelJob"),
  create: proc("create"),
  update: proc("update"),
};
