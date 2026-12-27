"use client";

import { useEffect, useState, useCallback, useRef, useMemo } from "react";
import { useRouter } from "next/navigation";
import {
  Search,
  Bot,
  Upload,
  Briefcase,
  Plus,
  BookOpen,
  FileSignature,
  LayoutDashboard,
  Settings,
  FileText,
  History,
  ArrowRight,
  Globe,
  Gavel,
  CheckSquare,
  Users,
  Shield,
  AlertTriangle,
  Bookmark,
  Bell,
  BarChart3,
  Eye,
  Sparkles,
  Loader2,
  Workflow,
  Command as CommandIcon,
  type LucideIcon,
} from "lucide-react";
import {
  CommandDialog,
  CommandEmpty,
  CommandGroup,
  CommandInput,
  CommandItem,
  CommandList,
  CommandSeparator,
  CommandShortcut,
} from "@/components/ui/command";
import { Kbd } from "@/components/ui/kbd";
import { Badge } from "@/components/ui/badge";
import { useTranslation } from "@/i18n/hooks/use-translation";
import {
  MOCK_DOCUMENTS,
  MOCK_MATTERS,
  MOCK_CONVERSATIONS,
  MOCK_DRAFTS,
  MOCK_TASKS,
  MOCK_NOTIFICATIONS,
  MALAYSIAN_SOURCES,
  MOCK_SAVED,
} from "@/lib/lawmate/data";

interface CommandPaletteProps {
  open: boolean;
  onOpenChange: (v: boolean) => void;
}

interface SearchHit {
  id: string;
  kind: string;
  title: string;
  description?: string;
  href: string;
  icon: LucideIcon;
  score: number;
}

const NAV = [
  { key: "goDashboard", label: "Go to Overview", href: "/legai", icon: LayoutDashboard, keywords: ["home", "overview", "dashboard"] },
  { key: "goMatters", label: "Go to Matters & Cases", href: "/legai/matters", icon: Briefcase, keywords: ["cases", "matters"] },
  { key: "goResearch", label: "Go to AI Legal Research", href: "/legai/research", icon: BookOpen, keywords: ["law", "cases", "statutes", "research"] },
  { key: "goDrafting", label: "Go to Drafting Studio", href: "/legai/documents/studio", icon: FileSignature, keywords: ["draft", "create", "write", "studio"] },
  { key: "goAnalysis", label: "Go to Document Intelligence", href: "/legai/analysis", icon: BarChart3, keywords: ["analysis", "document intelligence"] },
  { key: "goContracts", label: "Go to Contract Review", href: "/legai/contracts", icon: FileSignature, keywords: ["agreements", "contracts"] },
  { key: "goMonitor", label: "Go to Regulatory Intelligence", href: "/legai/monitor", icon: Globe, keywords: ["regulatory", "monitor", "legislation"] },
  { key: "goRisk", label: "Go to Compliance Monitoring", href: "/legai/risk", icon: AlertTriangle, keywords: ["risk", "compliance"] },
  { key: "goAgents", label: "Go to AI Agents", href: "/legai/agents", icon: Sparkles, keywords: ["agents", "orchestration"] },
  { key: "goHitl", label: "Go to Tasks & Approvals", href: "/legai/hitl", icon: Gavel, keywords: ["approvals", "hitl", "tasks"] },
  { key: "goLibrary", label: "Go to Knowledge Base", href: "/legai/documents/library", icon: Bookmark, keywords: ["knowledge", "library"] },
  { key: "goReports", label: "Go to Reports & Analytics", href: "/legai/analytics", icon: BarChart3, keywords: ["reports", "analytics", "metrics"] },
  { key: "goTeam", label: "Go to Team Management", href: "/legai/settings/users", icon: Users, keywords: ["team", "users"] },
  { key: "goSettings", label: "Go to Settings", href: "/legai/settings", icon: Settings, keywords: ["preferences", "config"] },
  { key: "goAssistant", label: "Go to AI Assistant", href: "/legai/assistant", icon: Bot, keywords: ["chat", "ai", "copilot"] },
  { key: "goSearch", label: "Go to Universal Search", href: "/legai/search", icon: Search, keywords: ["find", "query"] },
  { key: "goDocuments", label: "Go to Documents", href: "/legai/documents", icon: FileText, keywords: ["files", "library"] },
  { key: "goAutomations", label: "Go to Automations", href: "/legai/automations", icon: Workflow, keywords: ["workflows", "automation", "rules"] },
];

const ACTIONS = [
  { key: "actionAsk", label: "Ask LawMate", href: "/legai/assistant", icon: Bot, shortcut: "A", action: "ask" },
  { key: "actionUpload", label: "Upload document", href: "/legai/documents", icon: Upload, shortcut: "U", action: "upload" },
  { key: "actionMatter", label: "Create matter", href: "/legai/matters", icon: Briefcase, shortcut: "M", action: "matter" },
  { key: "actionTask", label: "Create task", href: "/legai/tasks", icon: Plus, shortcut: "T", action: "task" },
  { key: "actionDraft", label: "Start new draft", href: "/legai/draft", icon: FileSignature, shortcut: "D", action: "draft" },
  { key: "actionLegislation", label: "Search legislation", href: "/legai/research", icon: Globe, shortcut: "L", action: "research" },
  { key: "actionAnalyse", label: "Run legal analysis", href: "/legai/analysis", icon: Sparkles, shortcut: "N", action: "analyse" },
  { key: "actionReview", label: "AI review", href: "/legai/assistant", icon: Eye, shortcut: "R", action: "review" },
  { key: "actionRisk", label: "View risk dashboard", href: "/legai/risk", icon: AlertTriangle, shortcut: "K", action: "risk" },
];

function fuzzyMatch(haystack: string, needle: string): number {
  if (!needle) return 1;
  const h = haystack.toLowerCase();
  const n = needle.toLowerCase();
  if (h.includes(n)) return 2;
  let hi = 0;
  for (let i = 0; i < n.length; i++) {
    const ch = n[i]!;
    const idx = h.indexOf(ch, hi);
    if (idx === -1) return 0;
    hi = idx + 1;
  }
  return 1;
}

function buildSearchIndex(query: string): SearchHit[] {
  if (!query.trim()) return [];
  const hits: SearchHit[] = [];

  MOCK_DOCUMENTS.forEach((d) => {
    const score = fuzzyMatch(d.name, query);
    if (score > 0) {
      hits.push({
        id: `doc-${d.id}`,
        kind: "Documents",
        title: d.name,
        description: d.classification,
        href: "/legai/documents",
        icon: FileText,
        score: score * 10,
      });
    }
  });

  MOCK_MATTERS.forEach((m) => {
    const score = fuzzyMatch(m.name + " " + (m.client ?? "") + " " + (m.number ?? ""), query);
    if (score > 0) {
      hits.push({
        id: `matter-${m.id}`,
        kind: "Matters",
        title: m.name,
        description: `${m.client ?? "—"} · ${m.area}`,
        href: "/legai/matters",
        icon: Briefcase,
        score: score * 9,
      });
    }
  });

  MOCK_CONVERSATIONS.forEach((c) => {
    const score = fuzzyMatch(c.title + " " + (c.preview ?? ""), query);
    if (score > 0) {
      hits.push({
        id: `conv-${c.id}`,
        kind: "Conversations",
        title: c.title,
        description: c.preview,
        href: "/legai/assistant",
        icon: Bot,
        score: score * 8,
      });
    }
  });

  MOCK_DRAFTS.forEach((d) => {
    const score = fuzzyMatch(d.title, query);
    if (score > 0) {
      hits.push({
        id: `draft-${d.id}`,
        kind: "Drafts",
        title: d.title,
        description: d.status,
        href: "/legai/draft",
        icon: FileSignature,
        score: score * 8,
      });
    }
  });

  MOCK_TASKS.forEach((t) => {
    const score = fuzzyMatch(t.title + " " + (t.matterName ?? ""), query);
    if (score > 0) {
      hits.push({
        id: `task-${t.id}`,
        kind: "Tasks",
        title: t.title,
        description: t.matterName,
        href: "/legai/tasks",
        icon: CheckSquare,
        score: score * 7,
      });
    }
  });

  MALAYSIAN_SOURCES.forEach((s) => {
    const score = fuzzyMatch(s.title + " " + (s.section ?? "") + " " + s.area, query);
    if (score > 0) {
      hits.push({
        id: `src-${s.id}`,
        kind: "Legal Sources",
        title: s.title,
        description: `${s.type} · ${s.section ?? ""} · ${s.area}`,
        href: "/legai/research",
        icon: (s.type as string) === "case" ? Gavel : BookOpen,
        score: score * 6,
      });
    }
  });

  MOCK_SAVED.forEach((s) => {
    const score = fuzzyMatch(s.title, query);
    if (score > 0) {
      hits.push({
        id: `saved-${s.id}`,
        kind: "Saved",
        title: s.title,
        description: (s.tags ?? []).join(", "),
        href: "/legai/saved",
        icon: Bookmark,
        score: score * 5,
      });
    }
  });

  return hits.sort((a, b) => b.score - a.score).slice(0, 12);
}

export function CommandPalette({ open, onOpenChange }: CommandPaletteProps) {
  const router = useRouter();
  const [query, setQuery] = useState("");
  const { t } = useTranslation("topbar");

  useEffect(() => {
    if (!open) setQuery("");
  }, [open]);

  const searchHits = useMemo(() => buildSearchIndex(query), [query]);

  const localizeLabel = (key: string, fallback: string) => t(`cmd.${key}`, undefined, fallback);

  const navItems = useMemo(() => NAV.map((n) => ({ ...n, label: localizeLabel(n.key, n.label) })), [t]);
  const actionItems = useMemo(() => ACTIONS.map((a) => ({ ...a, label: localizeLabel(a.key, a.label) })), [t]);

  const filteredNav = useMemo(() => {
    if (!query.trim()) return navItems;
    const q = query.toLowerCase();
    return navItems.filter(
      (n) =>
        n.label.toLowerCase().includes(q) ||
        (n.keywords ?? []).some((k) => k.includes(q)),
    );
  }, [query, navItems]);

  const filteredActions = useMemo(() => {
    if (!query.trim()) return actionItems;
    const q = query.toLowerCase();
    return actionItems.filter((a) => a.label.toLowerCase().includes(q));
  }, [query, actionItems]);

  const run = (href: string) => {
    onOpenChange(false);
    router.push(href);
  };

  const hasResults =
    searchHits.length > 0 || filteredNav.length > 0 || filteredActions.length > 0;

  return (
    <CommandDialog open={open} onOpenChange={onOpenChange}>
      <CommandInput
        value={query}
        onValueChange={setQuery}
        placeholder={t("commandPlaceholder", undefined, "Search LawMate, run a command, or jump to a page…")}
      />
      <CommandList>
        {!hasResults && query.trim() ? (
          <CommandEmpty>
            <div className="flex flex-col items-center gap-2 py-6 text-sm text-muted-foreground">
              <Search className="size-5 opacity-50" />
              <span>{t("noResultsFor", { query }, `No results for “${query}”`)}</span>
              <span className="text-[11px]">{t("tryDifferentSearch", undefined, "Try a different search term")}</span>
            </div>
          </CommandEmpty>
        ) : null}

        {!query.trim() && (
          <CommandGroup heading={t("quickActions", undefined, "Quick actions")}>
            {actionItems.slice(0, 6).map((a) => {
              const Icon = a.icon;
              return (
                <CommandItem key={a.label} onSelect={() => run(a.href)}>
                  <Icon className="size-4" />
                  <span>{a.label}</span>
                  {a.shortcut && <CommandShortcut>{a.shortcut}</CommandShortcut>}
                </CommandItem>
              );
            })}
          </CommandGroup>
        )}

        {searchHits.length > 0 && (
          <CommandGroup heading={t("results", undefined, "Results")}>
            {searchHits.map((hit) => {
              const Icon = hit.icon;
              return (
                <CommandItem key={hit.id} onSelect={() => run(hit.href)} value={hit.title}>
                  <Icon className="size-4" />
                  <div className="flex flex-col min-w-0">
                    <span className="truncate">{hit.title}</span>
                    {hit.description && (
                      <span className="text-[10px] text-muted-foreground truncate">
                        {hit.description}
                      </span>
                    )}
                  </div>
                  <Badge className="ml-auto text-[10px]" variant="secondary">
                    {hit.kind}
                  </Badge>
                </CommandItem>
              );
            })}
          </CommandGroup>
        )}

        {filteredActions.length > 0 && (
          <>
            <CommandSeparator />
            <CommandGroup heading={t("actionsGroup", undefined, "Actions")}>
              {filteredActions.map((a) => {
                const Icon = a.icon;
                return (
                  <CommandItem key={a.label} onSelect={() => run(a.href)}>
                    <Icon className="size-4" />
                    <span>{a.label}</span>
                    {a.shortcut && <CommandShortcut>{a.shortcut}</CommandShortcut>}
                  </CommandItem>
                );
              })}
            </CommandGroup>
          </>
        )}

        {filteredNav.length > 0 && (
          <>
            <CommandSeparator />
            <CommandGroup heading={t("navigateGroup", undefined, "Navigate")}>
              {filteredNav.map((n) => {
                const Icon = n.icon;
                return (
                  <CommandItem key={n.href} onSelect={() => run(n.href)}>
                    <Icon className="size-4" />
                    <span>{n.label}</span>
                    <ArrowRight className="ml-auto size-3 text-muted-foreground" />
                  </CommandItem>
                );
              })}
            </CommandGroup>
          </>
        )}
      </CommandList>
      <div className="flex items-center justify-between border-t px-3 py-2 text-[10px] text-muted-foreground">
        <div className="flex items-center gap-2">
          <Kbd>↑</Kbd>
          <Kbd>↓</Kbd>
          <span>{t("navigateHint", undefined, "navigate")}</span>
          <Kbd>↵</Kbd>
          <span>{t("selectHint", undefined, "select")}</span>
          <Kbd>esc</Kbd>
          <span>{t("closeHint", undefined, "close")}</span>
        </div>
        <div className="flex items-center gap-1">
          <CommandIcon className="size-3" />
          <span>LawMate</span>
        </div>
      </div>
    </CommandDialog>
  );
}
