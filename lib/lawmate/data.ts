import type { PromptSuggestion } from "@/types/lawmate";

export interface DraftTemplate {
  id: string;
  label: string;
  description: string;
}

export const PROMPT_SUGGESTIONS: PromptSuggestion[] = [
  {
    id: "ea-termination",
    label: "Employment termination",
    prompt: "Summarise lawful termination steps under the Malaysian Employment Act 1955 and key employer risks.",
    category: "analyse",
  },
  {
    id: "contract-risk",
    label: "Contract risk review",
    prompt: "Review this contract for indemnity, limitation of liability, termination, and PDPA compliance risks.",
    category: "review",
  },
  {
    id: "case-research",
    label: "Case law research",
    prompt: "Find Malaysian authorities on breach of contract damages and distinguish recent Federal Court decisions.",
    category: "research",
  },
  {
    id: "demand-letter",
    label: "Demand letter",
    prompt: "Draft a professional demand letter for unpaid invoices under Malaysian law, with a clear deadline.",
    category: "draft",
  },
  {
    id: "pdpa-check",
    label: "PDPA compliance",
    prompt: "Check this data processing clause against the Personal Data Protection Act 2010 and list gaps.",
    category: "review",
  },
  {
    id: "meeting-summary",
    label: "Matter summary",
    prompt: "Summarise the latest matter activity, open risks, and next actions for a client update.",
    category: "analyse",
  },
];

export const DRAFT_TEMPLATES: DraftTemplate[] = [
  { id: "demand-letter", label: "Demand letter", description: "Payment or performance demand with deadline." },
  { id: "nda", label: "NDA", description: "Mutual confidentiality agreement." },
  { id: "employment-contract", label: "Employment contract", description: "Role, compensation, and termination terms." },
  { id: "legal-opinion", label: "Legal opinion", description: "Issue, law, analysis, and recommendation." },
  { id: "statement-of-claim", label: "Statement of claim", description: "Pleadings outline for civil proceedings." },
  { id: "board-resolution", label: "Board resolution", description: "Formal directors' resolution." },
];

export const LEGAL_AREAS = [
  { id: "Employment", label: "Employment" },
  { id: "Contract", label: "Contract" },
  { id: "Corporate", label: "Corporate" },
  { id: "Compliance", label: "Compliance" },
  { id: "Data Protection", label: "Data Protection" },
  { id: "Property", label: "Property" },
  { id: "Litigation", label: "Litigation" },
  { id: "Other", label: "Other" },
] as const;

export const JURISDICTIONS = [
  { id: "Malaysia", label: "Malaysia" },
  { id: "Singapore", label: "Singapore" },
  { id: "United Kingdom", label: "United Kingdom" },
  { id: "Other", label: "Other" },
] as const;

export const MALAYSIAN_SOURCES = [
  { id: "ea-1955", title: "Employment Act 1955", type: "act", section: "Act 265", area: "Employment" },
  { id: "ca-1950", title: "Contracts Act 1950", type: "act", section: "Act 136", area: "Contract" },
  { id: "pdpa-2010", title: "Personal Data Protection Act 2010", type: "act", section: "Act 709", area: "Data Protection" },
  { id: "ca-2016", title: "Companies Act 2016", type: "act", section: "Act 777", area: "Corporate" },
  { id: "cpc", title: "Civil Procedure Rules 2012", type: "regulation", section: "PU(A) 205/2012", area: "Litigation" },
] as const;

export const MOCK_DOCUMENTS: Array<{ id: string; name: string; classification: string }> = [];
export const MOCK_MATTERS: Array<{ id: string; name: string; client?: string; number?: string; area: string }> = [];
export const MOCK_CONVERSATIONS: Array<{ id: string; title: string; preview?: string }> = [];
export const MOCK_DRAFTS: Array<{ id: string; title: string; status: string }> = [];
export const MOCK_TASKS: Array<{ id: string; title: string; matterName?: string }> = [];
export const MOCK_NOTIFICATIONS: unknown[] = [];
export const MOCK_SAVED: Array<{ id: string; title: string; tags?: string[] }> = [];
