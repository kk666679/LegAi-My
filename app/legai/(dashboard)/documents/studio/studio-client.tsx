"use client";
import * as React from "react";
import { StudioLayout, type OutlineSection, type StudioAIMessage, type StudioTemplate } from "@/components/documents";
import type { AIClassification } from "@/components/ai";
import { useTranslation } from "@/i18n/hooks/use-translation";
import type { StudioQualityScore } from "@/components/documents/studio/studio-ai-panel";

const TEMPLATES: StudioTemplate[] = [
  { id: "employment", label: "templates.employment" },
  { id: "nda", label: "templates.nda" },
  { id: "services", label: "templates.services" },
  { id: "warning", label: "templates.warning" },
];

const INITIAL_OUTLINE: OutlineSection[] = [
  { id: "parties", title: "outline.parties", status: "empty" },
  { id: "recitals", title: "outline.recitals", status: "empty" },
  { id: "terms", title: "outline.terms", status: "empty", children: [
    { id: "term", title: "outline.term", status: "empty" },
    { id: "payment", title: "outline.payment", status: "empty" },
    { id: "termination", title: "outline.termination", status: "empty" },
  ] },
  { id: "signatures", title: "outline.signatures", status: "empty" },
];

export function StudioPageClient() {
  const { t } = useTranslation("documents");
  const [title, setTitle] = React.useState(t("studio.untitledDocument"));
  const [templateId, setTemplateId] = React.useState("employment");
  const [jurisdiction, setJurisdiction] = React.useState<"MY" | "FEDERAL" | "STATE">("MY");
  const [body, setBody] = React.useState("");
  const [sections] = React.useState(INITIAL_OUTLINE);
  const [activeSectionId, setActiveSectionId] = React.useState<string>("terms");
  const [messages] = React.useState<StudioAIMessage[]>([]);
  const [classification, setClassification] = React.useState<AIClassification>("confidential");
  const quality: StudioQualityScore = {
    coverage: body.trim() ? 0.85 : 0,
    citationCount: 0,
    wordCount: body.trim() ? body.trim().split(/\s+/).length : 0,
    unsupportedAssertions: body.trim() ? ["No citations detected — add verified authorities."] : [],
  };

  return (
    <StudioLayout
      title={title}
      status={t("status.draft")}
      templates={TEMPLATES.map((tmpl) => ({ ...tmpl, label: t(tmpl.label) }))}
      templateId={templateId}
      onTemplateChange={setTemplateId}
      jurisdiction={jurisdiction}
      onJurisdictionChange={setJurisdiction}
      sections={sections.map((s) => ({ ...s, title: t(s.title) }))}
      activeSectionId={activeSectionId}
      onSectionSelect={setActiveSectionId}
      body={body}
      onBodyChange={setBody}
      messages={messages}
      classification={classification}
      onClassificationChange={setClassification}
      quality={quality}
      onSave={() => { /* POST /api/documents */ }}
      onExport={() => { /* POST /api/documents/export */ }}
    />
  );
}
