"use client";

import * as React from "react";
import { cn } from "@/lib/utils";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { FileText, FileType, Briefcase, Scale, Sparkles, Loader2, Download } from "lucide-react";
import { AIStatusBadge } from "@/components/ai/AIStatusBadge";
import { AIOrb } from "@/components/ai/AIOrb";

export type DocumentType = 
  | "writ-of-summons"
  | "statement-of-claim"
  | "defence"
  | "affidavit"
  | "submission"
  | "memorandum"
  | "letter"
  | "contract"
  | "other";

interface AIDocumentGeneratorProps {
  onGenerate?: (data: { docType: DocumentType; matterId?: string; instructions: string }) => void;
  isGenerating?: boolean;
  className?: string;
}

const DOCUMENT_TYPES: Record<DocumentType, { label: string; icon: React.ReactNode; description: string }> = {
  "writ-of-summons": { label: "Writ of Summons", icon: <FileText className="size-4" />, description: "Commence civil proceedings" },
  "statement-of-claim": { label: "Statement of Claim", icon: <FileText className="size-4" />, description: "Plaintiff's formal claim" },
  defence: { label: "Defence", icon: <FileText className="size-4" />, description: "Defendant's response" },
  affidavit: { label: "Affidavit", icon: <FileType className="size-4" />, description: "Sworn statement of evidence" },
  submission: { label: "Submission", icon: <Briefcase className="size-4" />, description: "Written submissions to court" },
  memorandum: { label: "Memorandum", icon: <FileText className="size-4" />, description: "Internal legal memorandum" },
  letter: { label: "Letter", icon: <FileText className="size-4" />, description: "Legal correspondence" },
  contract: { label: "Contract", icon: <Scale className="size-4" />, description: "Commercial contract" },
  other: { label: "Other", icon: <Sparkles className="size-4" />, description: "Custom document" },
};

export function AIDocumentGenerator({
  onGenerate,
  isGenerating = false,
  className,
}: AIDocumentGeneratorProps) {
  const [docType, setDocType] = React.useState<DocumentType>("statement-of-claim");
  const [matterId, setMatterId] = React.useState("");
  const [instructions, setInstructions] = React.useState("");

  const handleGenerate = () => {
    if (!instructions.trim()) return;
    onGenerate?.({ docType, matterId: matterId || undefined, instructions });
  };

  return (
    <div className={cn("flex flex-col gap-4 w-full", className)}>
      <div className="flex flex-col lg:flex-row lg:items-start lg:justify-between gap-4">
        <div className="flex flex-col gap-1">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <FileText className="size-4 text-primary" />
              AI Document Generator
            </CardTitle>
          </CardHeader>
          <p className="text-sm text-muted-foreground">
            Generate Malaysian legal documents with AI-assisted drafting.
          </p>
        </div>
        <AIStatusBadge status={isGenerating ? "streaming" : "ready"} size="sm" />
      </div>

      <Card>
        <CardContent className="py-4">
          <div className="grid gap-4 md:grid-cols-1 lg:grid-cols-3">
            <div className="flex flex-col gap-3">
              <label className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
                Document type
              </label>
              <Select value={docType} onValueChange={(v: string) => setDocType(v as DocumentType)}>
                <SelectTrigger className="w-full">
                  <SelectValue placeholder="Select type" />
                </SelectTrigger>
                <SelectContent>
                  {Object.entries(DOCUMENT_TYPES).map(([key, config]) => (
                    <SelectItem key={key} value={key as DocumentType}>
                      <div className="flex items-center gap-2">
                        {config.icon}
                        <span>{config.label}</span>
                      </div>
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
              <p className="text-[10px] text-muted-foreground">{DOCUMENT_TYPES[docType].description}</p>
            </div>

            <div className="flex flex-col gap-3">
              <label className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
                Matter reference (optional)
              </label>
              <Input
                placeholder="e.g. MAT-2024-001"
                value={matterId}
                onChange={(e) => setMatterId(e.target.value)}
              />
            </div>

            <div className="lg:col-span-2 flex flex-col gap-3">
              <label className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
                Drafting instructions
              </label>
              <Textarea
                placeholder="Describe the parties, key facts, legal issues, and desired outcome…"
                value={instructions}
                onChange={(e) => setInstructions(e.target.value)}
                className="min-h-[200px]"
              />
              <p className="text-[10px] text-muted-foreground">
                Be specific about parties, dates, and legal principles.
              </p>
            </div>
          </div>

          <div className="mt-4 flex justify-end gap-2">
            <Button
              variant="outline"
              onClick={() => {
                setInstructions("");
                setMatterId("");
              }}
              disabled={isGenerating}
            >
              <Download className="size-4 mr-2" /> Clear
            </Button>
            <Button
              onClick={handleGenerate}
              disabled={!instructions.trim() || isGenerating}
              className="bg-gradient-to-r from-[hsl(var(--brand-blue))] to-[hsl(var(--brand-indigo))] hover:from-[hsl(var(--brand-blue-dark))] hover:to-[hsl(var(--brand-indigo))]"
            >
              {isGenerating ? (
                <>
                  <Loader2 className="size-4 animate-spin mr-2" />
                  Generating…
                </>
              ) : (
                <>
                  <Sparkles className="size-4 mr-2" />
                  Generate document
                </>
              )}
            </Button>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}