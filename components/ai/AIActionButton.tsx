"use client";

import * as React from "react";
import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import { AlertTriangle, ShieldCheck, Sparkles, Loader2, Lock } from "lucide-react";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";

export type HITLLevel = 0 | 1 | 2 | 3 | 4 | 5;

interface AIActionButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  label: string;
  hitlLevel?: HITLLevel;
  requiresApproval?: boolean;
  approved?: boolean;
  pending?: boolean;
  disabled?: boolean;
  variant?: "default" | "outline" | "ghost" | "destructive";
  size?: "sm" | "default" | "lg";
  icon?: React.ReactNode;
  onClick?: () => void;
  className?: string;
  "aria-label"?: string;
}

export function AIActionButton({
  label,
  hitlLevel = 0,
  requiresApproval = false,
  approved = false,
  pending = false,
  disabled = false,
  variant = "default",
  size = "default",
  icon,
  onClick,
  className,
  "aria-label": ariaLabel,
  ...props
}: AIActionButtonProps) {
  const needsApproval = requiresApproval && hitlLevel >= 2;
  const isBlocked = needsApproval && !approved;

  const baseClasses = cn(
    "group relative overflow-hidden",
    className
  );

  const handleClick = (e: React.MouseEvent<HTMLButtonElement>) => {
    if (isBlocked || disabled || pending) {
      e.preventDefault();
      return;
    }
    onClick?.();
  };

  return (
    <div className={baseClasses}>
      <Tooltip>
        <TooltipTrigger asChild>
          <Button
            onClick={handleClick}
            disabled={isBlocked || disabled || pending}
            variant={variant}
            size={size}
            className={cn(
              isBlocked && "opacity-60 pointer-events-none",
              variant === "default" &&
                "bg-gradient-to-r from-[hsl(var(--brand-blue))] to-[hsl(var(--brand-indigo))] hover:from-[hsl(var(--brand-blue-dark))] hover:to-[hsl(var(--brand-indigo))]"
            )}
            aria-label={ariaLabel}
            {...props}
          >
            {pending && (
              <Loader2 className="size-4 animate-spin mr-2" />
            )}
            {icon || (
              <Sparkles className="size-4 mr-2 opacity-80" />
            )}
            {label}
            {needsApproval && !approved && (
              <AlertTriangle className="ml-2 size-4 text-amber-500" />
            )}
          </Button>
        </TooltipTrigger>
        <TooltipContent side="top">
          {isBlocked
            ? `Requires human approval (HITL L${hitlLevel}). This action cannot proceed autonomously.`
            : pending
              ? "Action in progress..."
              : needsApproval
                ? "Awaiting human review before execution."
                : "AI-assisted action — human oversight recommended."}
        </TooltipContent>
      </Tooltip>

      {isBlocked && (
        <div className="absolute inset-0 flex items-center justify-center pointer-events-none">
          <div className="flex flex-col items-center gap-1">
            <div className="flex size-6 items-center justify-center rounded-full bg-amber-500/20 text-amber-500 border border-amber-500/30">
              <Lock className="size-3" />
            </div>
            <span className="text-[10px] font-medium text-amber-600 dark:text-amber-400 uppercase tracking-wider">
              Approval required
            </span>
          </div>
        </div>
      )}
    </div>
  );
}