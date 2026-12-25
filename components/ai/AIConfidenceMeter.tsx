"use client";

import * as React from "react";
import { cn } from "@/lib/utils";
import { Progress } from "@/components/ui/progress";
import { CheckCircle2, AlertTriangle, Info } from "lucide-react";

interface AIConfidenceMeterProps {
  score: number; // 0-100
  label?: string;
  size?: "sm" | "md" | "lg";
  showLabel?: boolean;
  className?: string;
}

const confidenceColor = (score: number) => {
  if (score >= 80) return "text-green-600 dark:text-green-400";
  if (score >= 60) return "text-amber-600 dark:text-amber-400";
  return "text-red-600 dark:text-red-400";
};

const confidenceIcon = (score: number) => {
  if (score >= 80) return <CheckCircle2 className="size-4" />;
  if (score >= 60) return <AlertTriangle className="size-4" />;
  return <Info className="size-4" />;
};

export function AIConfidenceMeter({
  score,
  label = "AI confidence",
  size = "md",
  showLabel = true,
  className,
}: AIConfidenceMeterProps) {
  const sizeConfig = {
    sm: { text: "text-xs", h: "h-1.5", gap: "gap-1" },
    md: { text: "text-sm", h: "h-2", gap: "gap-2" },
    lg: { text: "text-base", h: "h-2.5", gap: "gap-3" },
  }[size];

  const rounded = Math.round(score);

  return (
    <div
      className={cn(
        "flex flex-col gap-1.5 w-full",
        className
      )}
    >
      {showLabel && (
        <div className={cn("flex items-center justify-between", sizeConfig.gap)}>
          <span className={cn(sizeConfig.text, "font-medium text-foreground")}>
            {label}
          </span>
          <span
            className={cn(
              sizeConfig.text,
              "font-semibold",
              confidenceColor(rounded)
            )}
          >
            {rounded}%
          </span>
        </div>
      )}
      <div className="relative w-full">
        <Progress value={rounded} className={cn(sizeConfig.h, "overflow-hidden")} />
        <div
          className={cn(
            "absolute inset-0 flex items-center pointer-events-none",
            rounded < 30 ? "justify-start pl-2" : rounded > 70 ? "justify-end pr-2" : "justify-center"
          )}
        >
          <span
            className={cn(
              "text-[10px] font-bold whitespace-nowrap bg-background/80 backdrop-blur px-1.5 rounded",
              confidenceColor(rounded)
            )}
          >
            {rounded}%
          </span>
        </div>
      </div>
      <div className={cn("flex items-center justify-between", sizeConfig.gap)}>
        <span className={cn(sizeConfig.text, "text-muted-foreground")}>Low</span>
        <span className={cn(sizeConfig.text, "text-muted-foreground")}>High</span>
      </div>
    </div>
  );
}

interface ConfidenceBadgeProps {
  score: number;
  size?: "sm" | "md";
}

export function ConfidenceBadge({ score, size = "md" }: ConfidenceBadgeProps) {
  const rounded = Math.round(score);
  const color = confidenceColor(rounded);
  const icon = confidenceIcon(rounded);
  const text = rounded >= 80 ? "High" : rounded >= 60 ? "Medium" : "Low";

  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[10px] font-semibold",
        size === "sm" ? "text-[9px] px-2 py-0.5" : "",
        "border-current"
      )}
    >
      <span className={cn("size-3.5", color)}>{icon}</span>
      <span className={cn("font-medium", color)}>{text} ({rounded}%)</span>
    </span>
  );
}