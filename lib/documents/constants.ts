export const DOC_TYPES = [
  { value: "CONTRACT", label: "Contract" },
  { value: "AGREEMENT", label: "Agreement" },
  { value: "PLEADING", label: "Pleading" },
  { value: "MOTION", label: "Motion" },
  { value: "BRIEF", label: "Brief" },
  { value: "MEMORANDUM", label: "Memorandum" },
  { value: "LETTER", label: "Letter" },
  { value: "OTHER", label: "Other" },
] as const;

export type DocumentType = (typeof DOC_TYPES)[number]["value"];

export const DOC_STATUSES = [
  { value: "draft", label: "Draft" },
  { value: "review", label: "In Review" },
  { value: "approved", label: "Approved" },
  { value: "archived", label: "Archived" },
] as const;

export type DocumentStatus = (typeof DOC_STATUSES)[number]["value"];

export const DOC_COURTS = [
  { value: "federal_court", label: "Federal Court" },
  { value: "court_of_appeal", label: "Court of Appeal" },
  { value: "high_court_malaya", label: "High Court (Malaya)" },
  { value: "high_court_sabah_sarawak", label: "High Court (Sabah & Sarawak)" },
  { value: "sessions_court", label: "Sessions Court" },
  { value: "magistrates_court", label: "Magistrates Court" },
  { value: "industrial_court", label: "Industrial Court" },
  { value: "syariah_court", label: "Syariah Court" },
  { value: "tribunal", label: "Tribunal" },
  { value: "other", label: "Other" },
] as const;

export type DocumentCourt = (typeof DOC_COURTS)[number]["value"];
