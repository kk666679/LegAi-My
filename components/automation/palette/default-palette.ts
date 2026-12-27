import type { NodeConfigField, NodePort, PaletteItem } from "../types";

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

const items: PaletteItem[] = [];

// ---------- TRIGGERS ----------
const triggers: Array<[string, string, string, string, NodeConfigField[]?]> = [
  ["manual_trigger", "Manual Trigger", "Start workflow manually", "play"],
  ["scheduled_trigger", "Scheduled Trigger", "Run on a cron schedule", "clock"],
  ["webhook_trigger", "Webhook Trigger", "When an HTTP webhook fires", "webhook"],
  ["form_submission_trigger", "Form Submission Trigger", "When a form is submitted", "inbox"],
  ["document_upload_trigger", "Document Upload Trigger", "When a document is uploaded", "upload"],
  ["matter_created_trigger", "Matter Created Trigger", "When a new matter is created", "file"],
  ["matter_updated_trigger", "Matter Updated Trigger", "When a matter is updated", "file"],
  ["regulatory_update_trigger", "Regulatory Update Trigger", "When a regulatory change is detected", "globe"],
  ["approval_trigger", "Approval Trigger", "When an approval is requested", "user"],
  ["email_received_trigger", "Email Received Trigger", "When an email is received", "mail"],
  ["api_event_trigger", "API Event Trigger", "When an API event occurs", "link"],
];
for (const [sub, title, desc, icon] of triggers) {
  items.push({ kind: "trigger", subtype: sub, title, description: desc, accent: "violet", icon: icon as any, category: "Triggers", keywords: [sub, "trigger"], defaultFields: [t("triggerId", "Trigger ID", "auto", false, "general")], defaultInputs: [], defaultOutputs: [out("out", "Output")] });
}

// ---------- INPUTS ----------
const inputs: Array<[string, string, string, string]> = [
  ["text_input", "Text Input", "Single-line text input", "file"],
  ["textarea_input", "Textarea Input", "Multi-line text input", "file"],
  ["document_input", "Document Input", "Upload a document", "upload"],
  ["pdf_input", "PDF Input", "PDF file input", "download"],
  ["docx_input", "DOCX Input", "Word document input", "download"],
  ["file_upload", "File Upload", "Generic file upload", "upload"],
  ["url_input", "URL Input", "URL input", "link"],
  ["form_input", "Form Input", "Structured form input", "inbox"],
  ["json_input", "JSON Input", "JSON payload input", "code"],
  ["database_input", "Database Input", "Query database input", "database"],
  ["api_input", "API Input", "API request input", "link"],
];
for (const [sub, title, desc, icon] of inputs) {
  items.push({ kind: "input", subtype: sub, title, description: desc, accent: "blue", icon: icon as any, category: "Inputs", keywords: [sub, "input"], defaultFields: [t("name", "Variable name", "input", false, "config"), ta("value", "Default value", "", false, "config")], defaultInputs: [], defaultOutputs: [out("out", "Output")] });
}

// ---------- AI AGENTS ----------
const agents: Array<[string, string, string, string]> = [
  ["research_agent", "Research Agent", "Legal research agent", "search"],
  ["legal_drafting_agent", "Legal Drafting Agent", "Draft legal documents", "file"],
  ["contract_review_agent", "Contract Review Agent", "Review contracts", "file"],
  ["compliance_agent", "Compliance Agent", "Compliance assessment", "shield"],
  ["regulatory_intelligence_agent", "Regulatory Intelligence Agent", "Regulatory intelligence", "globe"],
  ["citation_verification_agent", "Citation Verification Agent", "Verify citations", "book"],
  ["document_summarization_agent", "Document Summarization Agent", "Summarise documents", "file"],
  ["risk_analysis_agent", "Risk Analysis Agent", "Analyse legal risk", "alert"],
  ["legal_classification_agent", "Legal Classification Agent", "Classify legal content", "tag"],
  ["translation_agent", "Translation Agent", "Translate legal text", "globe"],
  ["custom_ai_agent", "Custom AI Agent", "Custom AI agent", "bot"],
];
for (const [sub, title, desc, icon] of agents) {
  items.push({
    kind: "agent", subtype: sub, title, description: desc, accent: "violet", icon: icon as any, category: "AI Agents", keywords: [sub, "agent", "ai"],
    defaultFields: [
      sel("agentId", "Agent", [{ label: "Default", value: "default" }], "general"),
      sel("model", "Model", [{ label: "llama3.1 (local)", value: "ollama/llama3.1" }, { label: "gpt-4o", value: "openai/gpt-4o" }], "ai"),
      ta("systemPrompt", "System instructions", "You are a legal assistant...", false, "ai"),
      ta("userPrompt", "User prompt", "Analyse {{input}}", false, "ai"),
      num("temperature", "Temperature", "0.2", "ai"),
      num("timeoutMs", "Timeout (ms)", "30000", "execution"),
      num("retryCount", "Retries", "1", "execution"),
      bool("requiresHumanReview", "Requires human review", "advanced"),
      json("outputSchema", "Output schema (JSON)", "{}", "advanced"),
    ],
    defaultInputs: [inPort("in", "Input")],
    defaultOutputs: [out("out", "Output")],
  });
}

// ---------- RESEARCH ----------
const research: Array<[string, string, string, string]> = [
  ["case_law_search", "Case Law Search", "Search case law", "search"],
  ["legislation_search", "Legislation Search", "Search legislation", "book"],
  ["statutory_provision_lookup", "Statutory Provision Lookup", "Lookup statutory provision", "book"],
  ["legal_authority_retrieval", "Legal Authority Retrieval", "Retrieve legal authorities", "scale"],
  ["jurisdiction_filter", "Jurisdiction Filter", "Filter by jurisdiction", "filter"],
  ["citation_extraction", "Citation Extraction", "Extract citations", "book"],
  ["citation_verification", "Citation Verification", "Verify citations", "check"],
  ["precedent_analysis", "Precedent Analysis", "Analyse precedents", "search"],
  ["legal_research_summary", "Legal Research Summary", "Summarise research", "file"],
  ["authority_comparison", "Authority Comparison", "Compare authorities", "compare"],
];
for (const [sub, title, desc, icon] of research) {
  items.push({
    kind: "research", subtype: sub, title, description: desc, accent: "cyan", icon: icon as any, category: "Legal Research", keywords: [sub, "research", "legal"],
    defaultFields: [
      ta("query", "Query", "Search query", false, "config"),
      sel("jurisdiction", "Jurisdiction", [{ label: "Malaysia (MY)", value: "MY" }, { label: "Federal", value: "FEDERAL" }], "config"),
      num("maxResults", "Max results", "10", "config"),
    ],
    defaultInputs: [inPort("in", "Input")],
    defaultOutputs: [out("out", "Results"), out("empty", "No results", "false")],
  });
}

// ---------- DOCUMENTS ----------
const docs: Array<[string, string, string, string]> = [
  ["pdf_parser", "PDF Parser", "Parse PDF document", "download"],
  ["docx_parser", "DOCX Parser", "Parse DOCX document", "download"],
  ["ocr_extraction", "OCR Extraction", "OCR text extraction", "scan"],
  ["document_classification", "Document Classification", "Classify document", "tag"],
  ["document_summarization", "Document Summarization", "Summarise document", "file"],
  ["contract_analysis", "Contract Analysis", "Analyse contract", "file"],
  ["clause_extraction", "Clause Extraction", "Extract clauses", "file"],
  ["document_comparison", "Document Comparison", "Compare documents", "compare"],
  ["template_selection", "Template Selection", "Select template", "template"],
  ["document_generation", "Document Generation", "Generate document", "file"],
  ["pdf_export", "PDF Export", "Export to PDF", "export"],
  ["docx_export", "DOCX Export", "Export to DOCX", "export"],
  ["document_storage", "Document Storage", "Store document", "folder"],
];
for (const [sub, title, desc, icon] of docs) {
  items.push({
    kind: "document", subtype: sub, title, description: desc, accent: "blue", icon: icon as any, category: "Documents", keywords: [sub, "document"],
    defaultFields: [
      t("documentId", "Document ID", "{{docId}}", false, "config"),
      sel("source", "Source", [{ label: "Matter", value: "matter" }, { label: "Knowledge base", value: "kb" }, { label: "Upload", value: "upload" }], "config"),
    ],
    defaultInputs: [inPort("in", "Input")],
    defaultOutputs: [out("out", "Output"), out("failure", "Failure", "failure")],
  });
}

// ---------- LOGIC ----------
const logic: Array<[string, string, string, string, NodePort[], NodePort[]]> = [
  ["if_else", "If / Else", "Branch on boolean", "branch", [inPort("in", "Input")], [out("true", "True", "true"), out("false", "False", "false")]],
  ["conditional_branch", "Conditional Branch", "Conditional branch", "branch", [inPort("in", "Input")], [out("true", "True", "true"), out("false", "False", "false")]],
  ["switch", "Switch", "Route by value", "branch", [inPort("in", "Input")], [out("case1", "Case 1"), out("case2", "Case 2"), out("default", "Default")]],
  ["merge", "Merge", "Merge branches", "transform", [inPort("a", "Branch A"), inPort("b", "Branch B")], [out("out", "Merged")]],
  ["filter", "Filter", "Filter items", "filter", [inPort("in", "Input")], [out("passed", "Passed", "success"), out("rejected", "Rejected", "failure")]],
  ["router", "Router", "Route by rule", "branch", [inPort("in", "Input")], [out("route1", "Route 1"), out("route2", "Route 2")]],
  ["loop", "Loop", "Iterate collection", "zap", [inPort("in", "Items")], [out("item", "Item"), out("done", "Done")]],
  ["iterator", "Iterator", "Iterate", "zap", [inPort("in", "Items")], [out("item", "Item"), out("done", "Done")]],
  ["delay", "Delay", "Pause for duration", "clock", [inPort("in", "Input")], [out("out", "Output")]],
  ["wait", "Wait", "Wait for event", "clock", [inPort("in", "Input")], [out("out", "Output")]],
  ["parallel_execution", "Parallel Execution", "Run in parallel", "zap", [inPort("in", "Input")], [out("out", "Output")]],
  ["sequential_execution", "Sequential Execution", "Run sequentially", "zap", [inPort("in", "Input")], [out("out", "Output")]],
  ["retry", "Retry", "Retry on failure", "alert", [inPort("in", "Input")], [out("success", "Success", "success"), out("failure", "Failure", "failure")]],
  ["error_handler", "Error Handler", "Handle errors", "alert", [inPort("in", "Input")], [out("success", "Handled", "success"), out("failure", "Unhandled", "failure")]],
  ["approval_gate", "Approval Gate", "Human approval gate", "user", [inPort("in", "Input")], [out("approved", "Approved", "approved"), out("rejected", "Rejected", "rejected")]],
  ["stop_workflow", "Stop Workflow", "Stop execution", "x", [inPort("in", "Input")], []],
];
for (const [sub, title, desc, icon, ins, outs] of logic) {
  const fields: NodeConfigField[] = [];
  if (sub === "if_else" || sub === "conditional_branch") fields.push(ta("condition", "Condition", "{{value}} == 'yes'", true, "config"));
  if (sub === "switch") fields.push(t("switchValue", "Switch value", "{{value}}", false, "config"));
  if (sub === "delay" || sub === "wait") fields.push(num("durationMs", "Duration (ms)", "1000", "config"));
  if (sub === "loop" || sub === "iterator") fields.push(t("collection", "Collection variable", "{{items}}", false, "config"));
  if (sub === "approval_gate") fields.push(sel("approverRole", "Approver role", [{ label: "Lawyer", value: "lawyer" }, { label: "Partner", value: "partner" }, { label: "Compliance", value: "compliance" }], "config"));
  if (sub === "retry") fields.push(num("maxRetries", "Max retries", "3", "config"));
  items.push({ kind: "logic", subtype: sub, title, description: desc, accent: "amber", icon: icon as any, category: "Logic & Control", keywords: [sub, "logic"], defaultFields: fields, defaultInputs: ins, defaultOutputs: outs });
}

// ---------- TRANSFORMS ----------
const transforms: Array<[string, string, string, string]> = [
  ["set_variable", "Set Variable", "Set a variable", "code"],
  ["get_variable", "Get Variable", "Get a variable", "code"],
  ["transform_data", "Transform Data", "Transform data", "transform"],
  ["json_parser", "JSON Parser", "Parse JSON", "code"],
  ["json_formatter", "JSON Formatter", "Format JSON", "code"],
  ["data_mapping", "Data Mapping", "Map data fields", "transform"],
  ["data_validation", "Data Validation", "Validate data", "check"],
  ["text_formatter", "Text Formatter", "Format text", "transform"],
  ["date_formatter", "Date Formatter", "Format date", "calendar"],
  ["array_operations", "Array Operations", "Array ops", "transform"],
  ["object_operations", "Object Operations", "Object ops", "transform"],
  ["mathematical_operations", "Mathematical Operations", "Math ops", "transform"],
  ["data_aggregation", "Data Aggregation", "Aggregate data", "transform"],
];
for (const [sub, title, desc, icon] of transforms) {
  items.push({
    kind: "transform", subtype: sub, title, description: desc, accent: "cyan", icon: icon as any, category: "Data Transformation", keywords: [sub, "transform", "data"],
    defaultFields: [
      t("variableName", "Variable name", "result", false, "config"),
      ta("expression", "Expression / value", "{{input}}", false, "config"),
    ],
    defaultInputs: [inPort("in", "Input")],
    defaultOutputs: [out("out", "Output")],
  });
}

// ---------- INTEGRATIONS ----------
const integrations: Array<[string, string, string, string]> = [
  ["rest_api_request", "REST API Request", "Call a REST API", "link"],
  ["webhook", "Webhook", "Send webhook", "webhook"],
  ["database_query", "Database Query", "Run DB query", "database"],
  ["email", "Email", "Send email", "mail"],
  ["file_storage", "File Storage", "Store file", "folder"],
  ["notification", "Notification", "Send notification", "bell"],
  ["calendar_integration", "Calendar Integration", "Calendar action", "calendar"],
  ["external_service_connector", "External Service Connector", "Connect external service", "link"],
];
for (const [sub, title, desc, icon] of integrations) {
  items.push({
    kind: "integration", subtype: sub, title, description: desc, accent: "orange", icon: icon as any, category: "Integrations", keywords: [sub, "integration"],
    defaultFields: [
      t("endpoint", "Endpoint / resource", "https://", false, "config"),
      sel("method", "Method", [{ label: "GET", value: "GET" }, { label: "POST", value: "POST" }], "config"),
      json("headers", "Headers (JSON)", "{}", "advanced"),
      json("body", "Body (JSON)", "{}", "advanced"),
    ],
    defaultInputs: [inPort("in", "Input")],
    defaultOutputs: [out("success", "Success", "success"), out("failure", "Failure", "failure")],
  });
}

// ---------- OUTPUTS ----------
const outputs: Array<[string, string, string, string]> = [
  ["display_result", "Display Result", "Display a result", "message"],
  ["generate_report", "Generate Report", "Generate report", "file"],
  ["generate_legal_document", "Generate Legal Document", "Generate legal document", "gavel"],
  ["save_to_matter", "Save to Matter", "Save to matter", "file"],
  ["save_to_knowledge_base", "Save to Knowledge Base", "Save to KB", "database"],
  ["send_notification", "Send Notification", "Send notification", "bell"],
  ["export_file", "Export File", "Export file", "export"],
  ["create_task", "Create Task", "Create task", "check"],
  ["request_approval", "Request Approval", "Request approval", "user"],
  ["complete_workflow", "Complete Workflow", "Complete workflow", "check"],
];
for (const [sub, title, desc, icon] of outputs) {
  const fields: NodeConfigField[] = [];
  if (sub === "request_approval") fields.push(sel("approverRole", "Approver role", [{ label: "Lawyer", value: "lawyer" }, { label: "Partner", value: "partner" }, { label: "Compliance", value: "compliance" }], "config"));
  items.push({
    kind: "output", subtype: sub, title, description: desc, accent: "green", icon: icon as any, category: "Outputs", keywords: [sub, "output"],
    defaultFields: fields,
    defaultInputs: [inPort("in", "Input")],
    defaultOutputs: [],
  });
}

// ---------- APPROVALS ----------
const approvals: Array<[string, string, string, string]> = [
  ["lawyer_approval", "Lawyer Approval", "Lawyer approval", "user"],
  ["partner_approval", "Partner Approval", "Partner approval", "user"],
  ["compliance_approval", "Compliance Approval", "Compliance approval", "shield"],
  ["document_review", "Document Review", "Document review", "file"],
  ["conditional_approval_routing", "Conditional Approval Routing", "Conditional routing", "branch"],
];
for (const [sub, title, desc, icon] of approvals) {
  items.push({
    kind: "approval", subtype: sub, title, description: desc, accent: "pink", icon: icon as any, category: "Approvals", keywords: [sub, "approval", "human"],
    defaultFields: [
      sel("approverRole", "Approver role", [{ label: "Lawyer", value: "lawyer" }, { label: "Partner", value: "partner" }, { label: "Compliance", value: "compliance" }], "config"),
      ta("instructions", "Instructions", "Review and approve", false, "config"),
      ta("rejectionReason", "Rejection reason placeholder", "", false, "advanced"),
    ],
    defaultInputs: [inPort("in", "Input")],
    defaultOutputs: [out("approved", "Approved", "approved"), out("rejected", "Rejected", "rejected")],
  });
}

export const DEFAULT_PALETTE: PaletteItem[] = items;

export const PALETTE_CATEGORIES = Array.from(new Set(DEFAULT_PALETTE.map((i) => i.category)));
