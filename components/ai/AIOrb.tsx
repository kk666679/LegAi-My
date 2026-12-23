"use client";

import * as React from "react";
import { cn } from "@/lib/utils";
import { Bot, Brain, Sparkles, Scale, Zap, Mic, AlertTriangle } from "lucide-react";

export type AIOrbVariant = "default" | "pulse" | "drift" | "glow" | "compact";
export type AIOrbStatus = "idle" | "listening" | "thinking" | "speaking" | "error";

export interface AIOrbProps {
  variant?: AIOrbVariant;
  status?: AIOrbStatus;
  size?: "sm" | "md" | "lg" | "xl";
  label?: string;
  active?: boolean;
  streaming?: boolean;
  showLabel?: boolean;
  className?: string;
  children?: React.ReactNode;
}

const SIZE_CONFIG: Record<string, string> = {
  sm: "size-10",
  md: "size-16",
  lg: "size-24",
  xl: "size-32",
};

const ICON_CONFIG: Record<AIOrbVariant, React.ReactNode> = {
  default: <Scale className="size-5" />,
  pulse: <Sparkles className="size-5" />,
  drift: <Bot className="size-5" />,
  glow: <Brain className="size-5" />,
  compact: <Zap className="size-4" />,
};

const STATUS_ICON: Record<AIOrbStatus, React.ReactNode> = {
  idle: <Bot className="size-5" />,
  listening: <Mic className="size-5" />,
  thinking: <Brain className="size-5" />,
  speaking: <Zap className="size-5" />,
  error: <AlertTriangle className="size-5" />,
};

export function AIOrb({
  variant = "default",
  status,
  size = "md",
  label,
  active = false,
  streaming = false,
  showLabel = false,
  className,
  children,
}: AIOrbProps) {
  const [pulse, setPulse] = React.useState(false);
  const isActive = active || streaming || (status && status !== "idle" && status !== "error");

  React.useEffect(() => {
    if (!isActive) {
      setPulse(false);
      return;
    }
    const interval = setInterval(() => setPulse((p) => !p), 1000);
    return () => clearInterval(interval);
  }, [isActive]);

  const icon = status ? STATUS_ICON[status] : ICON_CONFIG[variant];
  const text = label ?? (status ? status.charAt(0).toUpperCase() + status.slice(1) : undefined);
  const showText = showLabel ? Boolean(text) : Boolean(label);

  return (
    <div className={cn("flex flex-col items-center gap-2", className)} aria-label={label}>
      <div
        className={cn(
          "relative flex items-center justify-center overflow-hidden rounded-full border bg-primary/10 transition-all duration-300",
          isActive ? "border-accent/50 bg-primary/20" : "border-border/60 bg-primary/5",
          SIZE_CONFIG[size],
        )}
      >
        {pulse && isActive ? (
          <div className="absolute inset-0 animate-ping rounded-full bg-primary/20 opacity-30" />
        ) : null}
        <div className="relative z-10 flex items-center justify-center">{children ?? icon}</div>
        {streaming ? (
          <div className="absolute -bottom-0.5 -right-0.5 size-3 animate-pulse rounded-full border-2 border-background bg-primary" />
        ) : null}
      </div>
      {showText && text ? (
        <span className="max-w-[120px] text-center text-xs font-medium">{text}</span>
      ) : null}
    </div>
  );
}

export function AIOrbPulse({ className }: { className?: string }) {
  return (
    <div
      className={cn(
        "absolute -inset-1 animate-pulse rounded-full bg-gradient-to-r from-primary via-accent to-secondary opacity-30 blur-xl",
        className,
      )}
    />
  );
}
