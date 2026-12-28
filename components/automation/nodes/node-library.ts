// components/automation/nodes/node-library.ts
import type { NodeConfigField, NodePort, PaletteItem } from "../types";
import { NODE_ICONS } from "./node-icons";

type FieldBuilder = (overrides?: Partial<NodeConfigField>) => NodeConfigField;

const field = (overrides?: Partial<NodeConfigField>): NodeConfigField => ({
  key: "", label: "", type: "text", group: "config", ...overrides,
});
const t = (key: string, label: string, placeholder?: string, required?: boolean, group?: NodeConfigField["group"]): NodeConfigField => ({
  key, label, type: "text", placeholder, required, group: group ?? "config",
});
const ta = (key: string, label: string, placeholder?: string, required?: boolean, group?: NodeConfigField["group"]): NodeConfigField => ({
  key, label, type: "textarea", placeholder, required, group: group ?? "config",
});
const num = (key: string, label: string, placeholder?: string, group?: NodeConfigField["group"]): NodeConfigField => ({
  key, label, type: "number", placeholder, group: group ?? "config",
});
const sel = (key: string, label: string, options: Array<{ label: string; value: string }>, group?: NodeConfigField["group"]): NodeConfigField => ({
  key, label, type: "select", options, group: group ?? "config",
});
const bool = (key: string, label: string, group?: NodeConfigField["group"]): NodeConfigField => ({
  key, label, type: "boolean", group: group ?? "config",
});
const json = (key: string, label: string, placeholder?: string, group?: NodeConfigField["group"]): NodeConfigField => ({
  key, label, type: "json", placeholder, group: group ?? "config",
});
const prompt = (key: string, label: string, placeholder?: string, group?: NodeConfigField["group"]): NodeConfigField => ({
  key, label, type: "prompt", placeholder, group: group ?? "ai",
});
const out = (id: string, label: string, type?: NodePort["type"]): NodePort => ({ id, label, type: type ?? "default" });
const inPort = (id: string, label: string, type?: NodePort["type"]): NodePort => ({ id, label, type: type ?? "default" });

export interface NodeLibraryEntry {
  id: string; // "category.subtype" unique id
  kind: NodeConfigField["group"] extends never ? string : string;
  subtype: string;
  title: string;
  description: string;
  icon?: keyof typeof NODE_ICONS | string;
  accent: string;
  category: string;
  keywords?: string[];
  fields: NodeConfigField[];
  inputs: NodePort[];
  outputs: NodePort[];
  defaults?: Record<string, unknown>;
  canRun?: boolean;
  canEdit?: boolean;
  canDelete?: boolean;
}

const TRIGGER_FIELDS: NodeConfigField[] = [t("triggerId", "Trigger ID", "auto", false, "general")];
const AGENT_FIELDS: NodeConfigField[] = [
  sel("agentId", "Agent", [{ label: "Default", value: "default" }], "general"),
  sel("model", "Model", [{ label: "llama3.1 (local)", value: "ollama/llama3.1" }, { label: "gpt-4o", value: "openai/gpt-4o" }], "ai"),
  ta("systemPrompt", "System instructions", "You are a legal assistant...", false, "ai"),
  ta("userPrompt", "User prompt", "Analyse {{input}}", false, "ai"),
  num("temperature", "Temperature", "0.2", "ai"),
  num("timeoutMs", "Timeout (ms)", "30000", "execution"),
  num("retryCount", "Retries", "1", "execution"),
  bool("requiresHumanReview", "Requires human review", "advanced"),
  json("outputSchema", "Output schema (JSON)", "{}", "advanced"),
];
const DOCUMENT_FIELDS: NodeConfigField[] = [
  t("documentId", "Document ID", "{{docId}}", false, "config"),
  sel("source", "Source", [{ label: "Matter", value: "matter" }, { label: "Knowledge base", value: "kb" }, { label: "Upload", value: "upload" }], "config"),
];
const RESEARCH_FIELDS: NodeConfigField[] = [
  ta("query", "Query", "Search query", false, "config"),
  sel("jurisdiction", "Jurisdiction", [{ label: "Malaysia (MY)", value: "MY" }, { label: "Federal", value: "FEDERAL" }], "config"),
  num("maxResults", "Max results", "10", "config"),
];
const INTEGRATION_FIELDS: NodeConfigField[] = [
  t("endpoint", "Endpoint / resource", "https://", false, "config"),
  sel("method", "Method", [{ label: "GET", value: "GET" }, { label: "POST", value: "POST" }], "config"),
  json("headers", "Headers (JSON)", "{}", "advanced"),
  json("body", "Body (JSON)", "{}", "advanced"),
];
const TRANSFORM_FIELDS: NodeConfigField[] = [
  t("variableName", "Variable name", "result", false, "config"),
  ta("expression", "Expression / value", "{{input}}", false, "config"),
];

const LIBRARY: NodeLibraryEntry[] = [
  // ---------- TRIGGERS ----------
  { id: "trigger.manual_trigger", kind: "trigger", subtype: "manual_trigger", title: "Manual Trigger", description: "Start workflow manually", icon: "play", accent: "violet", category: "Triggers", keywords: ["manual_trigger", "trigger"], fields: TRIGGER_FIELDS, inputs: [], outputs: [out("out", "Output")] },
  { id: "trigger.scheduled_trigger", kind: "trigger", subtype: "scheduled_trigger", title: "Scheduled Trigger", description: "Run on a cron schedule", icon: "clock", accent: "violet", category: "Triggers", keywords: ["scheduled_trigger", "trigger"], fields: [...TRIGGER_FIELDS, num("cron", "Cron expression", "0 0 * * *")], inputs: [], outputs: [out("out", "Output")] },
  { id: "trigger.webhook_trigger", kind: "trigger", subtype: "webhook_trigger", title: "Webhook Trigger", description: "When an HTTP webhook fires", icon: "webhook", accent: "violet", category: "Triggers", keywords: ["webhook_trigger", "trigger"], fields: [...TRIGGER_FIELDS, t("path", "Webhook path", "/webhook", false, "config"), sel("method", "Method", [{ label: "POST", value: "POST" }, { label: "GET", value: "GET" }], "config")], inputs: [], outputs: [out("out", "Output")] },
  { id: "trigger.form_submission_trigger", kind: "trigger", subtype: "form_submission_trigger", title: "Form Submission Trigger", description: "When a form is submitted", icon: "inbox", accent: "violet", category: "Triggers", keywords: ["form_submission_trigger", "trigger"], fields: [...TRIGGER_FIELDS, t("formId", "Form ID", "", false, "config")], inputs: [], outputs: [out("out", "Output")] },
  { id: "trigger.document_upload_trigger", kind: "trigger", subtype: "document_upload_trigger", title: "Document Upload Trigger", description: "When a document is uploaded", icon: "upload", accent: "violet", category: "Triggers", keywords: ["document_upload_trigger", "trigger"], fields: [...TRIGGER_FIELDS, sel("jurisdiction", "Jurisdiction", [{ label: "Malaysia (MY)", value: "MY" }], "config")], inputs: [], outputs: [out("out", "Output")] },
  { id: "trigger.matter_created_trigger", kind: "trigger", subtype: "matter_created_trigger", title: "Matter Created Trigger", description: "When a new matter is created", icon: "file", accent: "violet", category: "Triggers", keywords: ["matter_created_trigger", "trigger"], fields: TRIGGER_FIELDS, inputs: [], outputs: [out("out", "Output")] },
  { id: "trigger.matter_updated_trigger", kind: "trigger", subtype: "matter_updated_trigger", title: "Matter Updated Trigger", description: "When a matter is updated", icon: "file", accent: "violet", category: "Triggers", keywords: ["matter_updated_trigger", "trigger"], fields: TRIGGER_FIELDS, inputs: [], outputs: [out("out", "Output")] },
  { id: "trigger.regulatory_update_trigger", kind: "trigger", subtype: "regulatory_update_trigger", title: "Regulatory Update Trigger", description: "When a regulatory change is detected", icon: "globe", accent: "violet", category: "Triggers", keywords: ["regulatory_update_trigger", "trigger"], fields: [...TRIGGER_FIELDS, t("jurisdiction", "Jurisdiction", "MY", false, "config")], inputs: [], outputs: [out("out", "Output")] },
  { id: "trigger.approval_trigger", kind: "trigger", subtype: "approval_trigger", title: "Approval Trigger", description: "When an approval is requested", icon: "user", accent: "violet", category: "Triggers", keywords: ["approval_trigger", "trigger"], fields: TRIGGER_FIELDS, inputs: [], outputs: [out("out", "Output")] },
  { id: "trigger.email_received_trigger", kind: "trigger", subtype: "email_received_trigger", title: "Email Received Trigger", description: "When an email is received", icon: "mail", accent: "violet", category: "Triggers", keywords: ["email_received_trigger", "trigger"], fields: [...TRIGGER_FIELDS, t("mailbox", "Mailbox", "inbox", false, "config")], inputs: [], outputs: [out("out", "Output")] },
  { id: "trigger.api_event_trigger", kind: "trigger", subtype: "api_event_trigger", title: "API Event Trigger", description: "When an API event occurs", icon: "link", accent: "violet", category: "Triggers", keywords: ["api_event_trigger", "trigger"], fields: [...TRIGGER_FIELDS, t("eventName", "Event name", "", false, "config")], inputs: [], outputs: [out("out", "Output")] },

  // ---------- INPUTS ----------
  { id: "input.text_input", kind: "input", subtype: "text_input", title: "Text Input", description: "Single-line text input", icon: "file", accent: "blue", category: "Inputs", keywords: ["text_input", "input"], fields: [t("name", "Variable name", "input", false, "config"), ta("value", "Default value", "", false, "config")], inputs: [], outputs: [out("out", "Output")] },
  { id: "input.textarea_input", kind: "input", subtype: "textarea_input", title: "Textarea Input", description: "Multi-line text input", icon: "file", accent: "blue", category: "Inputs", keywords: ["textarea_input", "input"], fields: [t("name", "Variable name", "input", false, "config"), ta("value", "Default value", "", false, "config")], inputs: [], outputs: [out("out", "Output")] },
  { id: "input.document_input", kind: "input", subtype: "document_input", title: "Document Input", description: "Upload a document", icon: "upload", accent: "blue", category: "Inputs", keywords: ["document_input", "input"], fields: [t("name", "Variable name", "input", false, "config"), sel("docType", "Document type", [{ label: "PDF", value: "pdf" }, { label: "DOCX", value: "docx" }], "config")], inputs: [], outputs: [out("out", "Output")] },
  { id: "input.pdf_input", kind: "input", subtype: "pdf_input", title: "PDF Input", description: "PDF file input", icon: "download", accent: "blue", category: "Inputs", keywords: ["pdf_input", "input"], fields: [t("name", "Variable name", "input", false, "config")], inputs: [], outputs: [out("out", "Output")] },
  { id: "input.docx_input", kind: "input", subtype: "docx_input", title: "DOCX Input", description: "Word document input", icon: "download", accent: "blue", category: "Inputs", keywords: ["docx_input", "input"], fields: [t("name", "Variable name", "input", false, "config")], inputs: [], outputs: [out("out", "Output")] },
  { id: "input.file_upload", kind: "input", subtype: "file_upload", title: "File Upload", description: "Generic file upload", icon: "upload", accent: "blue", category: "Inputs", keywords: ["file_upload", "input"], fields: [t("name", "Variable name", "input", false, "config"), t("accept", "Accept types", ".pdf,.docx,.txt", false, "config")], inputs: [], outputs: [out("out", "Output")] },
  { id: "input.url_input", kind: "input", subtype: "url_input", title: "URL Input", description: "URL input", icon: "link", accent: "blue", category: "Inputs", keywords: ["url_input", "input"], fields: [t("name", "Variable name", "input", false, "config"), t("url", "URL", "https://", false, "config")], inputs: [], outputs: [out("out", "Output")] },
  { id: "input.form_input", kind: "input", subtype: "form_input", title: "Form Input", description: "Structured form input", icon: "inbox", accent: "blue", category: "Inputs", keywords: ["form_input", "input"], fields: [t("name", "Variable name", "input", false, "config"), json("schema", "Form schema (JSON)", "{}", "config")], inputs: [], outputs: [out("out", "Output")] },
  { id: "input.json_input", kind: "input", subtype: "json_input", title: "JSON Input", description: "JSON payload input", icon: "code", accent: "blue", category: "Inputs", keywords: ["json_input", "input"], fields: [t("name", "Variable name", "input", false, "config"), json("schema", "JSON schema", "{}", "config")], inputs: [], outputs: [out("out", "Output")] },
  { id: "input.database_input", kind: "input", subtype: "database_input", title: "Database Input", description: "Query database input", icon: "database", accent: "blue", category: "Inputs", keywords: ["database_input", "input"], fields: [t("name", "Variable name", "input", false, "config"), ta("query", "SQL query", "SELECT ...", false, "config")], inputs: [], outputs: [out("out", "Output"), out("failure", "Failure", "failure")] },
  { id: "input.api_input", kind: "input", subtype: "api_input", title: "API Input", description: "API request input", icon: "link", accent: "blue", category: "Inputs", keywords: ["api_input", "input"], fields: [t("name", "Variable name", "input", false, "config"), t("endpoint", "Endpoint", "https://", false, "config")], inputs: [], outputs: [out("out", "Output"), out("failure", "Failure", "failure")] },

  // ---------- AI AGENTS ----------
  { id: "agent.research_agent", kind: "agent", subtype: "research_agent", title: "Research Agent", description: "Legal research agent", icon: "search", accent: "violet", category: "AI Agents", keywords: ["research_agent", "agent", "ai"], fields: AGENT_FIELDS, inputs: [inPort("in", "Input")], outputs: [out("out", "Output")] },
  { id: "agent.legal_drafting_agent", kind: "agent", subtype: "legal_drafting_agent", title: "Legal Drafting Agent", description: "Draft legal documents", icon: "file", accent: "violet", category: "AI Agents", keywords: ["legal_drafting_agent", "agent", "ai"], fields: AGENT_FIELDS, inputs: [inPort("in", "Input")], outputs: [out("out", "Output")] },
  { id: "agent.contract_review_agent", kind: "agent", subtype: "contract_review_agent", title: "Contract Review Agent", description: "Review contracts", icon: "file", accent: "violet", category: "AI Agents", keywords: ["contract_review_agent", "agent", "ai"], fields: AGENT_FIELDS, inputs: [inPort("in", "Input")], outputs: [out("out", "Output")] },
  { id: "agent.compliance_agent", kind: "agent", subtype: "compliance_agent", title: "Compliance Agent", description: "Compliance assessment", icon: "shield", accent: "violet", category: "AI Agents", keywords: ["compliance_agent", "agent", "ai"], fields: AGENT_FIELDS, inputs: [inPort("in", "Input")], outputs: [out("out", "Output")] },
  { id: "agent.regulatory_intelligence_agent", kind: "agent", subtype: "regulatory_intelligence_agent", title: "Regulatory Intelligence Agent", description: "Regulatory intelligence", icon: "globe", accent: "violet", category: "AI Agents", keywords: ["regulatory_intelligence_agent", "agent", "ai"], fields: AGENT_FIELDS, inputs: [inPort("in", "Input")], outputs: [out("out", "Output")] },
  { id: "agent.citation_verification_agent", kind: "agent", subtype: "citation_verification_agent", title: "Citation Verification Agent", description: "Verify citations", icon: "book", accent: "violet", category: "AI Agents", keywords: ["citation_verification_agent", "agent", "ai"], fields: AGENT_FIELDS, inputs: [inPort("in", "Input")], outputs: [out("out", "Output")] },
  { id: "agent.document_summarization_agent", kind: "agent", subtype: "document_summarization_agent", title: "Document Summarization Agent", description: "Summarise documents", icon: "file", accent: "violet", category: "AI Agents", keywords: ["document_summarization_agent", "agent", "ai"], fields: AGENT_FIELDS, inputs: [inPort("in", "Input")], outputs: [out("out", "Output")] },
  { id: "agent.risk_analysis_agent", kind: "agent", subtype: "risk_analysis_agent", title: "Risk Analysis Agent", description: "Analyse legal risk", icon: "alert", accent: "violet", category: "AI Agents", keywords: ["risk_analysis_agent", "agent", "ai"], fields: AGENT_FIELDS, inputs: [inPort("in", "Input")], outputs: [out("out", "Output")] },
  { id: "agent.legal_classification_agent", kind: "agent", subtype: "legal_classification_agent", title: "Legal Classification Agent", description: "Classify legal content", icon: "tag", accent: "violet", category: "AI Agents", keywords: ["legal_classification_agent", "agent", "ai"], fields: AGENT_FIELDS, inputs: [inPort("in", "Input")], outputs: [out("out", "Output")] },
  { id: "agent.translation_agent", kind: "agent", subtype: "translation_agent", title: "Translation Agent", description: "Translate legal text", icon: "globe", accent: "violet", category: "AI Agents", keywords: ["translation_agent", "agent", "ai"], fields: AGENT_FIELDS, inputs: [inPort("in", "Input")], outputs: [out("out", "Output")] },
  { id: "agent.custom_ai_agent", kind: "agent", subtype: "custom_ai_agent", title: "Custom AI Agent", description: "Custom AI agent", icon: "bot", accent: "violet", category: "AI Agents", keywords: ["custom_ai_agent", "agent", "ai"], fields: AGENT_FIELDS, inputs: [inPort("in", "Input")], outputs: [out("out", "Output")] },

  // ---------- LEGAL RESEARCH ----------
  { id: "research.case_law_search", kind: "research", subtype: "case_law_search", title: "Case Law Search", description: "Search case law", icon: "search", accent: "cyan", category: "Legal Research", keywords: ["case_law_search", "research", "legal"], fields: RESEARCH_FIELDS, inputs: [inPort("in", "Input")], outputs: [out("out", "Results"), out("empty", "No results", "false")] },
  { id: "research.legislation_search", kind: "research", subtype: "legislation_search", title: "Legislation Search", description: "Search legislation", icon: "book", accent: "cyan", category: "Legal Research", keywords: ["legislation_search", "research", "legal"], fields: RESEARCH_FIELDS, inputs: [inPort("in", "Input")], outputs: [out("out", "Results"), out("empty", "No results", "false")] },
  { id: "research.statutory_provision_lookup", kind: "research", subtype: "statutory_provision_lookup", title: "Statutory Provision Lookup", description: "Lookup statutory provision", icon: "book", accent: "cyan", category: "Legal Research", keywords: ["statutory_provision_lookup", "research", "legal"], fields: RESEARCH_FIELDS, inputs: [inPort("in", "Input")], outputs: [out("out", "Results"), out("empty", "No results", "false")] },
  { id: "research.legal_authority_retrieval", kind: "research", subtype: "legal_authority_retrieval", title: "Legal Authority Retrieval", description: "Retrieve legal authorities", icon: "scale", accent: "cyan", category: "Legal Research", keywords: ["legal_authority_retrieval", "research", "legal"], fields: RESEARCH_FIELDS, inputs: [inPort("in", "Input")], outputs: [out("out", "Results"), out("empty", "No results", "false")] },
  { id: "research.jurisdiction_filter", kind: "research", subtype: "jurisdiction_filter", title: "Jurisdiction Filter", description: "Filter by jurisdiction", icon: "filter", accent: "cyan", category: "Legal Research", keywords: ["jurisdiction_filter", "research", "legal"], fields: [...RESEARCH_FIELDS, sel("jurisdictions", "Jurisdictions", [{ label: "Malaysia (MY)", value: "MY" }, { label: "Federal", value: "FEDERAL" }], "config")], inputs: [inPort("in", "Input")], outputs: [out("out", "Filtered"), out("empty", "No match", "false")] },
  { id: "research.citation_extraction", kind: "research", subtype: "citation_extraction", title: "Citation Extraction", description: "Extract citations", icon: "book", accent: "cyan", category: "Legal Research", keywords: ["citation_extraction", "research", "legal"], fields: RESEARCH_FIELDS, inputs: [inPort("in", "Input")], outputs: [out("out", "Citations"), out("empty", "None found", "false")] },
  { id: "research.citation_verification", kind: "research", subtype: "citation_verification", title: "Citation Verification", description: "Verify citations", icon: "check", accent: "cyan", category: "Legal Research", keywords: ["citation_verification", "research", "legal"], fields: RESEARCH_FIELDS, inputs: [inPort("in", "Input")], outputs: [out("verified", "Verified", "success"), out("failed", "Failed", "failure")] },
  { id: "research.precedent_analysis", kind: "research", subtype: "precedent_analysis", title: "Precedent Analysis", description: "Analyse precedents", icon: "search", accent: "cyan", category: "Legal Research", keywords: ["precedent_analysis", "research", "legal"], fields: RESEARCH_FIELDS, inputs: [inPort("in", "Input")], outputs: [out("out", "Analysis")] },
  { id: "research.legal_research_summary", kind: "research", subtype: "legal_research_summary", title: "Legal Research Summary", description: "Summarise research", icon: "file", accent: "cyan", category: "Legal Research", keywords: ["legal_research_summary", "research", "legal"], fields: RESEARCH_FIELDS, inputs: [inPort("in", "Input")], outputs: [out("out", "Summary")] },
  { id: "research.authority_comparison", kind: "research", subtype: "authority_comparison", title: "Authority Comparison", description: "Compare authorities", icon: "compare", accent: "cyan", category: "Legal Research", keywords: ["authority_comparison", "research", "legal"], fields: [...RESEARCH_FIELDS, ta("compareWith", "Compare with", "", false, "config")], inputs: [inPort("in", "Input")], outputs: [out("out", "Comparison")] },

  // ---------- DOCUMENTS ----------
  { id: "document.pdf_parser", kind: "document", subtype: "pdf_parser", title: "PDF Parser", description: "Parse PDF document", icon: "download", accent: "blue", category: "Documents", keywords: ["pdf_parser", "document"], fields: DOCUMENT_FIELDS, inputs: [inPort("in", "Input")], outputs: [out("out", "Output"), out("failure", "Failure", "failure")] },
  { id: "document.docx_parser", kind: "document", subtype: "docx_parser", title: "DOCX Parser", description: "Parse DOCX document", icon: "download", accent: "blue", category: "Documents", keywords: ["docx_parser", "document"], fields: DOCUMENT_FIELDS, inputs: [inPort("in", "Input")], outputs: [out("out", "Output"), out("failure", "Failure", "failure")] },
  { id: "document.ocr_extraction", kind: "document", subtype: "ocr_extraction", title: "OCR Extraction", description: "OCR text extraction", icon: "scan", accent: "blue", category: "Documents", keywords: ["ocr_extraction", "document"], fields: [...DOCUMENT_FIELDS, num("dpi", "DPI", "300", "config")], inputs: [inPort("in", "Input")], outputs: [out("out", "Output"), out("failure", "Failure", "failure")] },
  { id: "document.document_classification", kind: "document", subtype: "document_classification", title: "Document Classification", description: "Classify document", icon: "tag", accent: "blue", category: "Documents", keywords: ["document_classification", "document"], fields: DOCUMENT_FIELDS, inputs: [inPort("in", "Input")], outputs: [out("out", "Classification"), out("failure", "Failure", "failure")] },
  { id: "document.document_summarization", kind: "document", subtype: "document_summarization", title: "Document Summarization", description: "Summarise document", icon: "file", accent: "blue", category: "Documents", keywords: ["document_summarization", "document"], fields: DOCUMENT_FIELDS, inputs: [inPort("in", "Input")], outputs: [out("out", "Summary"), out("failure", "Failure", "failure")] },
  { id: "document.contract_analysis", kind: "document", subtype: "contract_analysis", title: "Contract Analysis", description: "Analyse contract", icon: "scan", accent: "blue", category: "Documents", keywords: ["contract_analysis", "document"], fields: DOCUMENT_FIELDS, inputs: [inPort("in", "Input")], outputs: [out("out", "Analysis"), out("failure", "Failure", "failure")] },
  { id: "document.clause_extraction", kind: "document", subtype: "clause_extraction", title: "Clause Extraction", description: "Extract clauses", icon: "file", accent: "blue", category: "Documents", keywords: ["clause_extraction", "document"], fields: [...DOCUMENT_FIELDS, ta("clauseTypes", "Clause types", "", false, "config")], inputs: [inPort("in", "Input")], outputs: [out("out", "Clauses"), out("failure", "Failure", "failure")] },
  { id: "document.document_comparison", kind: "document", subtype: "document_comparison", title: "Document Comparison", description: "Compare documents", icon: "compare", accent: "blue", category: "Documents", keywords: ["document_comparison", "document"], fields: [...DOCUMENT_FIELDS, t("referenceDocId", "Reference doc ID", "", false, "config")], inputs: [inPort("in", "Input")], outputs: [out("out", "Comparison"), out("failure", "Failure", "failure")] },
  { id: "document.template_selection", kind: "document", subtype: "template_selection", title: "Template Selection", description: "Select template", icon: "template", accent: "blue", category: "Documents", keywords: ["template_selection", "document"], fields: [...DOCUMENT_FIELDS, t("templateId", "Template ID", "", false, "config")], inputs: [inPort("in", "Input")], outputs: [out("out", "Template"), out("failure", "Failure", "failure")] },
  { id: "document.document_generation", kind: "document", subtype: "document_generation", title: "Document Generation", description: "Generate document", icon: "file", accent: "blue", category: "Documents", keywords: ["document_generation", "document"], fields: [...DOCUMENT_FIELDS, ta("templateData", "Template data (JSON)", "{}", false, "config")], inputs: [inPort("in", "Input")], outputs: [out("out", "Document"), out("failure", "Failure", "failure")] },
  { id: "document.pdf_export", kind: "document", subtype: "pdf_export", title: "PDF Export", description: "Export to PDF", icon: "export", accent: "blue", category: "Documents", keywords: ["pdf_export", "document"], fields: DOCUMENT_FIELDS, inputs: [inPort("in", "Input")], outputs: [out("out", "Exported"), out("failure", "Failure", "failure")] },
  { id: "document.docx_export", kind: "document", subtype: "docx_export", title: "DOCX Export", description: "Export to DOCX", icon: "export", accent: "blue", category: "Documents", keywords: ["docx_export", "document"], fields: DOCUMENT_FIELDS, inputs: [inPort("in", "Input")], outputs: [out("out", "Exported"), out("failure", "Failure", "failure")] },
  { id: "document.document_storage", kind: "document", subtype: "document_storage", title: "Document Storage", description: "Store document", icon: "folder", accent: "blue", category: "Documents", keywords: ["document_storage", "document"], fields: [...DOCUMENT_FIELDS, sel("storageBackend", "Storage backend", [{ label: "Local", value: "local" }, { label: "S3", value: "s3" }], "config")], inputs: [inPort("in", "Input")], outputs: [out("out", "Stored"), out("failure", "Failure", "failure")] },

  // ---------- LOGIC & CONTROL ----------
  { id: "logic.if_else", kind: "logic", subtype: "if_else", title: "If / Else", description: "Branch on boolean", icon: "branch", accent: "amber", category: "Logic & Control", keywords: ["if_else", "logic"], fields: [ta("condition", "Condition", "{{value}} == 'yes'", true, "config")], inputs: [inPort("in", "Input")], outputs: [out("true", "True", "true"), out("false", "False", "false")] },
  { id: "logic.conditional_branch", kind: "logic", subtype: "conditional_branch", title: "Conditional Branch", description: "Conditional branch", icon: "branch", accent: "amber", category: "Logic & Control", keywords: ["conditional_branch", "logic"], fields: [ta("condition", "Condition", "{{value}} == 'yes'", true, "config")], inputs: [inPort("in", "Input")], outputs: [out("true", "True", "true"), out("false", "False", "false")] },
  { id: "logic.switch", kind: "logic", subtype: "switch", title: "Switch", description: "Route by value", icon: "branch", accent: "amber", category: "Logic & Control", keywords: ["switch", "logic"], fields: [t("switchValue", "Switch value", "{{value}}", false, "config"), json("cases", "Cases (JSON)", "{}", "config")], inputs: [inPort("in", "Input")], outputs: [out("case1", "Case 1"), out("case2", "Case 2"), out("default", "Default")] },
  { id: "logic.merge", kind: "logic", subtype: "merge", title: "Merge", description: "Merge branches", icon: "transform", accent: "amber", category: "Logic & Control", keywords: ["merge", "logic"], fields: [], inputs: [inPort("a", "Branch A"), inPort("b", "Branch B")], outputs: [out("out", "Merged")] },
  { id: "logic.filter", kind: "logic", subtype: "filter", title: "Filter", description: "Filter items", icon: "filter", accent: "amber", category: "Logic & Control", keywords: ["filter", "logic"], fields: [ta("predicate", "Predicate", "{{item}} != null", false, "config")], inputs: [inPort("in", "Input")], outputs: [out("passed", "Passed", "success"), out("rejected", "Rejected", "failure")] },
  { id: "logic.router", kind: "logic", subtype: "router", title: "Router", description: "Route by rule", icon: "branch", accent: "amber", category: "Logic & Control", keywords: ["router", "logic"], fields: [json("routes", "Routes (JSON)", "{}", "config")], inputs: [inPort("in", "Input")], outputs: [out("route1", "Route 1"), out("route2", "Route 2")] },
  { id: "logic.loop", kind: "logic", subtype: "loop", title: "Loop", description: "Iterate collection", icon: "zap", accent: "amber", category: "Logic & Control", keywords: ["loop", "logic"], fields: [t("collection", "Collection variable", "{{items}}", false, "config")], inputs: [inPort("in", "Items")], outputs: [out("item", "Item"), out("done", "Done")] },
  { id: "logic.iterator", kind: "logic", subtype: "iterator", title: "Iterator", description: "Iterate", icon: "zap", accent: "amber", category: "Logic & Control", keywords: ["iterator", "logic"], fields: [t("collection", "Collection variable", "{{items}}", false, "config")], inputs: [inPort("in", "Items")], outputs: [out("item", "Item"), out("done", "Done")] },
  { id: "logic.delay", kind: "logic", subtype: "delay", title: "Delay", description: "Pause for duration", icon: "clock", accent: "amber", category: "Logic & Control", keywords: ["delay", "logic"], fields: [num("durationMs", "Duration (ms)", "1000", "config")], inputs: [inPort("in", "Input")], outputs: [out("out", "Output")] },
  { id: "logic.wait", kind: "logic", subtype: "wait", title: "Wait", description: "Wait for event", icon: "clock", accent: "amber", category: "Logic & Control", keywords: ["wait", "logic"], fields: [num("durationMs", "Duration (ms)", "1000", "config"), t("eventName", "Event name", "", false, "config")], inputs: [inPort("in", "Input")], outputs: [out("out", "Output")] },
  { id: "logic.parallel_execution", kind: "logic", subtype: "parallel_execution", title: "Parallel Execution", description: "Run in parallel", icon: "zap", accent: "amber", category: "Logic & Control", keywords: ["parallel_execution", "logic"], fields: [num("concurrency", "Concurrency", "5", "config")], inputs: [inPort("in", "Input")], outputs: [out("out", "Output")] },
  { id: "logic.sequential_execution", kind: "logic", subtype: "sequential_execution", title: "Sequential Execution", description: "Run sequentially", icon: "zap", accent: "amber", category: "Logic & Control", keywords: ["sequential_execution", "logic"], fields: [], inputs: [inPort("in", "Input")], outputs: [out("out", "Output")] },
  { id: "logic.retry", kind: "logic", subtype: "retry", title: "Retry", description: "Retry on failure", icon: "alert", accent: "amber", category: "Logic & Control", keywords: ["retry", "logic"], fields: [num("maxRetries", "Max retries", "3", "config"), num("backoffMs", "Backoff (ms)", "1000", "config")], inputs: [inPort("in", "Input")], outputs: [out("success", "Success", "success"), out("failure", "Failure", "failure")] },
  { id: "logic.error_handler", kind: "logic", subtype: "error_handler", title: "Error Handler", description: "Handle errors", icon: "alert", accent: "amber", category: "Logic & Control", keywords: ["error_handler", "logic"], fields: [ta("fallback", "Fallback value", "", false, "config"), bool("rethrow", "Rethrow", "config")], inputs: [inPort("in", "Input")], outputs: [out("success", "Handled", "success"), out("failure", "Unhandled", "failure")] },
  { id: "logic.approval_gate", kind: "logic", subtype: "approval_gate", title: "Approval Gate", description: "Human approval gate", icon: "user", accent: "amber", category: "Logic & Control", keywords: ["approval_gate", "logic"], fields: [sel("approverRole", "Approver role", [{ label: "Lawyer", value: "lawyer" }, { label: "Partner", value: "partner" }, { label: "Compliance", value: "compliance" }], "config"), ta("instructions", "Instructions", "Review and approve", false, "config")], inputs: [inPort("in", "Input")], outputs: [out("approved", "Approved", "approved"), out("rejected", "Rejected", "rejected")] },
  { id: "logic.stop_workflow", kind: "logic", subtype: "stop_workflow", title: "Stop Workflow", description: "Stop execution", icon: "x", accent: "amber", category: "Logic & Control", keywords: ["stop_workflow", "logic"], fields: [], inputs: [inPort("in", "Input")], outputs: [] },

  // ---------- DATA TRANSFORMATION ----------
  { id: "transform.set_variable", kind: "transform", subtype: "set_variable", title: "Set Variable", description: "Set a variable", icon: "code", accent: "cyan", category: "Data Transformation", keywords: ["set_variable", "transform", "data"], fields: TRANSFORM_FIELDS, inputs: [inPort("in", "Input")], outputs: [out("out", "Output")] },
  { id: "transform.get_variable", kind: "transform", subtype: "get_variable", title: "Get Variable", description: "Get a variable", icon: "code", accent: "cyan", category: "Data Transformation", keywords: ["get_variable", "transform", "data"], fields: TRANSFORM_FIELDS, inputs: [inPort("in", "Input")], outputs: [out("out", "Output")] },
  { id: "transform.transform_data", kind: "transform", subtype: "transform_data", title: "Transform Data", description: "Transform data", icon: "transform", accent: "cyan", category: "Data Transformation", keywords: ["transform_data", "transform", "data"], fields: TRANSFORM_FIELDS, inputs: [inPort("in", "Input")], outputs: [out("out", "Output")] },
  { id: "transform.json_parser", kind: "transform", subtype: "json_parser", title: "JSON Parser", description: "Parse JSON", icon: "code", accent: "cyan", category: "Data Transformation", keywords: ["json_parser", "transform", "data"], fields: [t("path", "JSON path", "", false, "config")], inputs: [inPort("in", "Input")], outputs: [out("out", "Parsed"), out("failure", "Failure", "failure")] },
  { id: "transform.json_formatter", kind: "transform", subtype: "json_formatter", title: "JSON Formatter", description: "Format JSON", icon: "code", accent: "cyan", category: "Data Transformation", keywords: ["json_formatter", "transform", "data"], fields: [sel("indent", "Indent", [{ label: "2 spaces", value: "2" }, { label: "4 spaces", value: "4" }], "config")], inputs: [inPort("in", "Input")], outputs: [out("out", "Formatted")] },
  { id: "transform.data_mapping", kind: "transform", subtype: "data_mapping", title: "Data Mapping", description: "Map data fields", icon: "transform", accent: "cyan", category: "Data Transformation", keywords: ["data_mapping", "transform", "data"], fields: [json("mapping", "Field mapping (JSON)", "{}", "config")], inputs: [inPort("in", "Input")], outputs: [out("out", "Mapped")] },
  { id: "transform.data_validation", kind: "transform", subtype: "data_validation", title: "Data Validation", description: "Validate data", icon: "check", accent: "cyan", category: "Data Transformation", keywords: ["data_validation", "transform", "data"], fields: [json("schema", "Validation schema (JSON)", "{}", "config")], inputs: [inPort("in", "Input")], outputs: [out("valid", "Valid", "success"), out("invalid", "Invalid", "failure")] },
  { id: "transform.text_formatter", kind: "transform", subtype: "text_formatter", title: "Text Formatter", description: "Format text", icon: "transform", accent: "cyan", category: "Data Transformation", keywords: ["text_formatter", "transform", "data"], fields: [sel("case", "Case", [{ label: "None", value: "none" }, { label: "Upper", value: "upper" }, { label: "Lower", value: "lower" }, { label: "Title", value: "title" }], "config")], inputs: [inPort("in", "Input")], outputs: [out("out", "Formatted")] },
  { id: "transform.date_formatter", kind: "transform", subtype: "date_formatter", title: "Date Formatter", description: "Format date", icon: "calendar", accent: "cyan", category: "Data Transformation", keywords: ["date_formatter", "transform", "data"], fields: [t("format", "Format", "yyyy-MM-dd", false, "config")], inputs: [inPort("in", "Input")], outputs: [out("out", "Formatted")] },
  { id: "transform.array_operations", kind: "transform", subtype: "array_operations", title: "Array Operations", description: "Array ops", icon: "transform", accent: "cyan", category: "Data Transformation", keywords: ["array_operations", "transform", "data"], fields: [sel("op", "Operation", [{ label: "Map", value: "map" }, { label: "Filter", value: "filter" }, { label: "Reduce", value: "reduce" }], "config")], inputs: [inPort("in", "Input")], outputs: [out("out", "Result")] },
  { id: "transform.object_operations", kind: "transform", subtype: "object_operations", title: "Object Operations", description: "Object ops", icon: "transform", accent: "cyan", category: "Data Transformation", keywords: ["object_operations", "transform", "data"], fields: [sel("op", "Operation", [{ label: "Pick", value: "pick" }, { label: "Omit", value: "omit" }, { label: "Merge", value: "merge" }], "config")], inputs: [inPort("in", "Input")], outputs: [out("out", "Result")] },
  { id: "transform.mathematical_operations", kind: "transform", subtype: "mathematical_operations", title: "Mathematical Operations", description: "Math ops", icon: "transform", accent: "cyan", category: "Data Transformation", keywords: ["mathematical_operations", "transform", "data"], fields: [sel("op", "Operation", [{ label: "Add", value: "add" }, { label: "Subtract", value: "subtract" }, { label: "Multiply", value: "multiply" }, { label: "Divide", value: "divide" }], "config")], inputs: [inPort("in", "Input")], outputs: [out("out", "Result")] },
  { id: "transform.data_aggregation", kind: "transform", subtype: "data_aggregation", title: "Data Aggregation", description: "Aggregate data", icon: "transform", accent: "cyan", category: "Data Transformation", keywords: ["data_aggregation", "transform", "data"], fields: [sel("op", "Operation", [{ label: "Sum", value: "sum" }, { label: "Count", value: "count" }, { label: "Average", value: "average" }], "config")], inputs: [inPort("in", "Input")], outputs: [out("out", "Result")] },

  // ---------- INTEGRATIONS ----------
  { id: "integration.rest_api_request", kind: "integration", subtype: "rest_api_request", title: "REST API Request", description: "Call a REST API", icon: "link", accent: "orange", category: "Integrations", keywords: ["rest_api_request", "integration"], fields: INTEGRATION_FIELDS, inputs: [inPort("in", "Input")], outputs: [out("success", "Success", "success"), out("failure", "Failure", "failure")] },
  { id: "integration.webhook", kind: "integration", subtype: "webhook", title: "Webhook", description: "Send webhook", icon: "webhook", accent: "orange", category: "Integrations", keywords: ["webhook", "integration"], fields: [...INTEGRATION_FIELDS, t("secret", "Webhook secret", "", false, "advanced")], inputs: [inPort("in", "Input")], outputs: [out("success", "Sent", "success"), out("failure", "Failure", "failure")] },
  { id: "integration.database_query", kind: "integration", subtype: "database_query", title: "Database Query", description: "Run DB query", icon: "database", accent: "orange", category: "Integrations", keywords: ["database_query", "integration"], fields: [...INTEGRATION_FIELDS, ta("query", "SQL query", "SELECT ...", false, "config")], inputs: [inPort("in", "Input")], outputs: [out("success", "Results", "success"), out("failure", "Failure", "failure")] },
  { id: "integration.email", kind: "integration", subtype: "email", title: "Email", description: "Send email", icon: "mail", accent: "orange", category: "Integrations", keywords: ["email", "integration"], fields: [...INTEGRATION_FIELDS, t("to", "To", "", false, "config"), t("subject", "Subject", "", false, "config"), ta("body", "Body", "", false, "config")], inputs: [inPort("in", "Input")], outputs: [out("success", "Sent", "success"), out("failure", "Failure", "failure")] },
  { id: "integration.file_storage", kind: "integration", subtype: "file_storage", title: "File Storage", description: "Store file", icon: "folder", accent: "orange", category: "Integrations", keywords: ["file_storage", "integration"], fields: [...INTEGRATION_FIELDS, sel("backend", "Backend", [{ label: "Local", value: "local" }, { label: "S3", value: "s3" }], "config")], inputs: [inPort("in", "Input")], outputs: [out("success", "Stored", "success"), out("failure", "Failure", "failure")] },
  { id: "integration.notification", kind: "integration", subtype: "notification", title: "Notification", description: "Send notification", icon: "bell", accent: "orange", category: "Integrations", keywords: ["notification", "integration"], fields: [...INTEGRATION_FIELDS, t("channel", "Channel", "in-app", false, "config"), ta("message", "Message", "", false, "config")], inputs: [inPort("in", "Input")], outputs: [out("success", "Sent", "success"), out("failure", "Failure", "failure")] },
  { id: "integration.calendar_integration", kind: "integration", subtype: "calendar_integration", title: "Calendar Integration", description: "Calendar action", icon: "calendar", accent: "orange", category: "Integrations", keywords: ["calendar_integration", "integration"], fields: [...INTEGRATION_FIELDS, t("calendarId", "Calendar ID", "", false, "config"), t("action", "Action", "create", false, "config")], inputs: [inPort("in", "Input")], outputs: [out("success", "Done", "success"), out("failure", "Failure", "failure")] },
  { id: "integration.external_service_connector", kind: "integration", subtype: "external_service_connector", title: "External Service Connector", description: "Connect external service", icon: "link", accent: "orange", category: "Integrations", keywords: ["external_service_connector", "integration"], fields: INTEGRATION_FIELDS, inputs: [inPort("in", "Input")], outputs: [out("success", "Connected", "success"), out("failure", "Failure", "failure")] },

  // ---------- OUTPUTS ----------
  { id: "output.display_result", kind: "output", subtype: "display_result", title: "Display Result", description: "Display a result", icon: "message", accent: "green", category: "Outputs", keywords: ["display_result", "output"], fields: [], inputs: [inPort("in", "Input")], outputs: [] },
  { id: "output.generate_report", kind: "output", subtype: "generate_report", title: "Generate Report", description: "Generate report", icon: "file", accent: "green", category: "Outputs", keywords: ["generate_report", "output"], fields: [t("reportType", "Report type", "summary", false, "config")], inputs: [inPort("in", "Input")], outputs: [] },
  { id: "output.generate_legal_document", kind: "output", subtype: "generate_legal_document", title: "Generate Legal Document", description: "Generate legal document", icon: "gavel", accent: "green", category: "Outputs", keywords: ["generate_legal_document", "output"], fields: [t("templateId", "Template ID", "", false, "config"), t("matterId", "Matter ID", "", false, "config")], inputs: [inPort("in", "Input")], outputs: [] },
  { id: "output.save_to_matter", kind: "output", subtype: "save_to_matter", title: "Save to Matter", description: "Save to matter", icon: "file", accent: "green", category: "Outputs", keywords: ["save_to_matter", "output"], fields: [t("matterId", "Matter ID", "", false, "config")], inputs: [inPort("in", "Input")], outputs: [] },
  { id: "output.save_to_knowledge_base", kind: "output", subtype: "save_to_knowledge_base", title: "Save to Knowledge Base", description: "Save to KB", icon: "database", accent: "green", category: "Outputs", keywords: ["save_to_knowledge_base", "output"], fields: [t("kbId", "Knowledge base ID", "", false, "config")], inputs: [inPort("in", "Input")], outputs: [] },
  { id: "output.send_notification", kind: "output", subtype: "send_notification", title: "Send Notification", description: "Send notification", icon: "bell", accent: "green", category: "Outputs", keywords: ["send_notification", "output"], fields: [t("recipient", "Recipient", "", false, "config"), ta("message", "Message", "", false, "config")], inputs: [inPort("in", "Input")], outputs: [] },
  { id: "output.export_file", kind: "output", subtype: "export_file", title: "Export File", description: "Export file", icon: "export", accent: "green", category: "Outputs", keywords: ["export_file", "output"], fields: [sel("format", "Format", [{ label: "PDF", value: "pdf" }, { label: "DOCX", value: "docx" }], "config")], inputs: [inPort("in", "Input")], outputs: [] },
  { id: "output.create_task", kind: "output", subtype: "create_task", title: "Create Task", description: "Create task", icon: "check", accent: "green", category: "Outputs", keywords: ["create_task", "output"], fields: [t("title", "Task title", "", false, "config"), t("assignee", "Assignee", "", false, "config"), num("dueDays", "Due in days", "7", "config")], inputs: [inPort("in", "Input")], outputs: [] },
  { id: "output.request_approval", kind: "output", subtype: "request_approval", title: "Request Approval", description: "Request approval", icon: "user", accent: "green", category: "Outputs", keywords: ["request_approval", "output"], fields: [sel("approverRole", "Approver role", [{ label: "Lawyer", value: "lawyer" }, { label: "Partner", value: "partner" }, { label: "Compliance", value: "compliance" }], "config"), ta("instructions", "Instructions", "Review and approve", false, "config")], inputs: [inPort("in", "Input")], outputs: [] },
  { id: "output.complete_workflow", kind: "output", subtype: "complete_workflow", title: "Complete Workflow", description: "Complete workflow", icon: "check", accent: "green", category: "Outputs", keywords: ["complete_workflow", "output"], fields: [], inputs: [inPort("in", "Input")], outputs: [] },

  // ---------- APPROVALS ----------
  { id: "approval.lawyer_approval", kind: "approval", subtype: "lawyer_approval", title: "Lawyer Approval", description: "Lawyer approval", icon: "user", accent: "pink", category: "Approvals", keywords: ["lawyer_approval", "approval", "human"], fields: [sel("approverRole", "Approver role", [{ label: "Lawyer", value: "lawyer" }], "config"), ta("instructions", "Instructions", "Review and approve", false, "config"), ta("rejectionReason", "Rejection reason placeholder", "", false, "advanced")], inputs: [inPort("in", "Input")], outputs: [out("approved", "Approved", "approved"), out("rejected", "Rejected", "rejected")] },
  { id: "approval.partner_approval", kind: "approval", subtype: "partner_approval", title: "Partner Approval", description: "Partner approval", icon: "user", accent: "pink", category: "Approvals", keywords: ["partner_approval", "approval", "human"], fields: [sel("approverRole", "Approver role", [{ label: "Partner", value: "partner" }], "config"), ta("instructions", "Instructions", "Review and approve", false, "config"), ta("rejectionReason", "Rejection reason placeholder", "", false, "advanced")], inputs: [inPort("in", "Input")], outputs: [out("approved", "Approved", "approved"), out("rejected", "Rejected", "rejected")] },
  { id: "approval.compliance_approval", kind: "approval", subtype: "compliance_approval", title: "Compliance Approval", description: "Compliance approval", icon: "shield", accent: "pink", category: "Approvals", keywords: ["compliance_approval", "approval", "human"], fields: [sel("approverRole", "Approver role", [{ label: "Compliance", value: "compliance" }], "config"), ta("instructions", "Instructions", "Review and approve", false, "config"), ta("rejectionReason", "Rejection reason placeholder", "", false, "advanced")], inputs: [inPort("in", "Input")], outputs: [out("approved", "Approved", "approved"), out("rejected", "Rejected", "rejected")] },
  { id: "approval.document_review", kind: "approval", subtype: "document_review", title: "Document Review", description: "Document review", icon: "file", accent: "pink", category: "Approvals", keywords: ["document_review", "approval", "human"], fields: [sel("approverRole", "Approver role", [{ label: "Lawyer", value: "lawyer" }, { label: "Partner", value: "partner" }], "config"), ta("instructions", "Instructions", "Review the document", false, "config")], inputs: [inPort("in", "Input")], outputs: [out("approved", "Approved", "approved"), out("rejected", "Rejected", "rejected")] },
  { id: "approval.conditional_approval_routing", kind: "approval", subtype: "conditional_approval_routing", title: "Conditional Approval Routing", description: "Conditional routing", icon: "branch", accent: "pink", category: "Approvals", keywords: ["conditional_approval_routing", "approval", "human"], fields: [sel("approverRole", "Approver role", [{ label: "Lawyer", value: "lawyer" }, { label: "Partner", value: "partner" }, { label: "Compliance", value: "compliance" }], "config"), json("conditions", "Conditions (JSON)", "{}", "advanced")], inputs: [inPort("in", "Input")], outputs: [out("approved", "Approved", "approved"), out("rejected", "Rejected", "rejected"), out("escalated", "Escalated", "default")] },
];

export const NODE_LIBRARY: NodeLibraryEntry[] = LIBRARY;

export function getNodeEntry(id: string): NodeLibraryEntry | undefined {
  return LIBRARY.find((e) => e.id === id);
}

export function getNodeEntryByKindSubtype(kind: string, subtype: string): NodeLibraryEntry | undefined {
  return LIBRARY.find((e) => e.kind === kind && e.subtype === subtype);
}

export function getNodeLibraryByCategory(category: string): NodeLibraryEntry[] {
  return LIBRARY.filter((e) => e.category === category);
}

export function getNodeLibraryCategories(): string[] {
  return Array.from(new Set(LIBRARY.map((e) => e.category)));
}

export function searchNodeLibrary(query: string): NodeLibraryEntry[] {
  const q = query.trim().toLowerCase();
  if (!q) return LIBRARY;
  return LIBRARY.filter((e) => {
    const hay = `${e.id} ${e.kind} ${e.subtype} ${e.title} ${e.description} ${e.category} ${(e.keywords ?? []).join(" ")}`.toLowerCase();
    return hay.includes(q);
  });
}

export function nodeEntryToPaletteItem(entry: NodeLibraryEntry): PaletteItem {
  return {
    kind: entry.kind as any,
    subtype: entry.subtype,
    title: entry.title,
    description: entry.description,
    accent: entry.accent as any,
    icon: entry.icon as any,
    category: entry.category,
    keywords: entry.keywords,
    defaultFields: entry.fields,
    defaultInputs: entry.inputs,
    defaultOutputs: entry.outputs,
  };
}

export const PALETTE_CATEGORIES = getNodeLibraryCategories();
