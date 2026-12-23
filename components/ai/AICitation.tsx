"use client";

import * as React from "react";
import { cn } from "@/lib/utils";
import { BookOpen, Link, ExternalLink, Shield, AlertTriangle } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover";

export interface LegalCitation {
  id: string;
  caseName?: string;
  statute?: string;
  section?: string;
  court?: string;
  year?: number;
  jurisdiction?: string;
  neutralCitation?: string;
  paragraph?: string;
  url?: string;
  verified: boolean;
  snippet?: string;
  relevanceScore?: number;
}

interface AICitationProps {
  citation: LegalCitation;
  variant?: "default" | "minimal" | "badge";
  className?: string;
  showVerified?: boolean;
  onCopy?: () => void;
}

export function AICitation({
  citation,
  variant = "default",
  className,
  showVerified = true,
  onCopy,
}: AICitationProps) {
  const { neutralCitation, caseName, statute, section, court, year, jurisdiction, paragraph, verified, snippet, url } = citation;

  const displayLabel = neutralCitation || caseName || statute || "Legal source";
  const detailLine = [
    court && court,
    year && `${year}`,
    section && `s ${section}`,
    paragraph && `para ${paragraph}`,
  ]
    .filter(Boolean)
    .join(" • ");

  const baseClasses = cn(
    "flex items-center gap-2 rounded-lg border bg-card p-2 text-sm transition-colors hover:border-accent/50 focus-within:border-accent/50 outline-none",
    variant === "badge" && "px-3 py-1.5 gap-1.5",
    className
  );

  return (
    <div className={cn(baseClasses, "group")}>
      <Popover>
        <PopoverTrigger asChild>
          <button
            className="flex items-center gap-1.5 text-muted-foreground hover:text-foreground transition-colors"
            aria-label={`View citation details: ${displayLabel}`}
          >
            <BookOpen className="size-4 opacity-60 group-hover:opacity-100" />
            <span className="truncate">
              {variant === "badge" ? (
                <span className="font-medium">{displayLabel}</span>
              ) : (
                <span className="font-medium text-foreground">{displayLabel}</span>
              )}
            </span>
            {detailLine && (
              <span className="text-xs text-muted-foreground/70">
                {detailLine}
              </span>
            )}
          </button>
        </PopoverTrigger>
        <PopoverContent side="bottom" className="w-80 p-4">
          <div className="flex items-start gap-3">
            <BookOpen className="size-5 mt-0.5 text-primary" />
            <div>
              <h4 className="font-heading font-semibold text-sm text-foreground">
                {displayLabel}
              </h4>
              {court && (
                <p className="text-xs text-muted-foreground">
                  {court}{year ? `, ${year}` : ""}
                </p>
              )}
              {section && (
                <p className="text-xs text-muted-foreground">
                  Section {section}
                </p>
              )}
              {paragraph && (
                <p className="text-xs text-muted-foreground">
                  Paragraph {paragraph}
                </p>
              )}
            </div>
          </div>
          {snippet && (
            <div className="mt-3 pt-3 border-t border-border/50">
              <p className="text-xs text-muted-foreground/80 italic">
                "{snippet}"
              </p>
            </div>
          )}
          {url && (
            <div className="mt-3 flex items-center gap-2">
              <a
                href={url}
                target="_blank"
                rel="noopener noreferrer"
                className="flex items-center gap-1 text-xs text-primary underline underline-offset-4 hover:text-primary/80"
              >
                <ExternalLink className="size-3.5" /> View source
              </a>
            </div>
          )}
        </PopoverContent>
      </Popover>

      {showVerified && (
        <Tooltip>
          <TooltipTrigger asChild>
            <Badge
              variant={verified ? "default" : "outline"}
              className="text-[10px] px-1.5 py-0.5"
            >
              {verified ? (
                <>
                  <AlertTriangle className="size-3 mr-1" /> Verified
                </>
              ) : (
                <>
                  <AlertTriangle className="size-3 mr-1" /> Unverified
                </>
              )}
            </Badge>
          </TooltipTrigger>
          <TooltipContent>
            {verified
              ? "This citation has been verified against the source document."
              : "This citation could not be independently verified. Treat with caution."}
          </TooltipContent>
        </Tooltip>
      )}
    </div>
  );
}

export interface CitationGroupProps {
  citations: LegalCitation[];
  className?: string;
  title?: string;
}

export function CitationGroup({
  citations,
  className,
  title,
}: CitationGroupProps) {
  if (!citations.length) return null;

  return (
    <div className={cn("flex flex-col gap-2", className)}>
      {title && (
        <h5 className="text-xs font-semibold uppercase tracking-wider text-muted-foreground mb-2">
          {title}
        </h5>
      )}
      <div className="flex flex-wrap gap-2">
        {citations.map((citation) => (
          <AICitation key={citation.id} citation={citation} variant="badge" />
        ))}
      </div>
    </div>
  );
}