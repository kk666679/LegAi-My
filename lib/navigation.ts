import {
  LayoutDashboard,
  Bot,
  Search,
  BookOpen,
  FileText,
  Briefcase,
  FileSignature,
  AlertTriangle,
  History,
  Bell,
  Settings,
  Scale,
  Sparkles,
  Shield,
  Users,
  Swords,
  BarChart3,
  Gavel,
  FileCheck,
  type LucideIcon,
} from "lucide-react";

export interface NavChild {
  href: string;
  label: string;
  icon: LucideIcon;
  badge?: string;
  matchPrefix?: string;
  description?: string;
}

export interface NavGroup {
  label: string;
  items: NavChild[];
  defaultOpen?: boolean;
}

export const NAVIGATION_GROUPS: NavGroup[] = [
  {
    label: "Workspace",
    defaultOpen: true,
    items: [
      { href: "/legai", label: "Dashboard", icon: LayoutDashboard, matchPrefix: "/legai", description: "Workspace overview" },
      { href: "/legai/matters", label: "Matters", icon: Briefcase, matchPrefix: "/legai/matters", description: "Manage legal matters" },
      { href: "/legai/documents", label: "Documents", icon: FileText, matchPrefix: "/legai/documents", description: "Document library" },
      { href: "/legai/contracts", label: "Contracts", icon: FileCheck, matchPrefix: "/legai/contracts", description: "Contract review & management" },
      { href: "/legai/automations", label: "Automations", icon: Sparkles, matchPrefix: "/legai/automations", description: "Workflow automations" },
    ],
  },
  {
    label: "AI & Research",
    defaultOpen: true,
    items: [
      { href: "/legai/assistant", label: "AI Assistant", icon: Bot, matchPrefix: "/legai/assistant", description: "Conversational legal AI" },
      { href: "/legai/research", label: "Legal Research", icon: BookOpen, matchPrefix: "/legai/research", description: "Evidence-grounded legal research" },
      { href: "/legai/agents", label: "AI Agents", icon: Scale, matchPrefix: "/legai/agents", description: "Agent swarm management" },
      { href: "/legai/debate", label: "Debate", icon: Swords, matchPrefix: "/legai/debate", description: "Multi-agent debate simulation" },
      { href: "/legai/analysis", label: "Analysis", icon: BarChart3, matchPrefix: "/legai/analysis", description: "Document analysis" },
      { href: "/legai/risk", label: "Risk", icon: AlertTriangle, matchPrefix: "/legai/risk", description: "Risk engine" },
      { href: "/legai/search", label: "Search", icon: Search, matchPrefix: "/legai/search", description: "Universal search" },
    ],
  },
  {
    label: "Governance",
    items: [
      { href: "/legai/hitl", label: "Agent Control (HITL)", icon: Gavel, matchPrefix: "/legai/hitl", badge: "HITL", description: "Human-in-the-loop approvals" },
      { href: "/legai/saved", label: "Saved", icon: Shield, matchPrefix: "/legai/saved", description: "Saved items" },
    ],
  },
  {
    label: "Settings",
    items: [
      { href: "/legai/settings", label: "Settings", icon: Settings, matchPrefix: "/legai/settings", description: "Workspace settings" },
    ],
  },
];

export interface CommandItem {
  id: string;
  label: string;
  group: string;
  icon: LucideIcon;
  href?: string;
  action?: string;
  shortcut?: string;
  description?: string;
  keywords?: string[];
}

export const COMMAND_ITEMS: CommandItem[] = [
  { id: "nav-dashboard", label: "Go to Dashboard", group: "Navigate", icon: LayoutDashboard, href: "/legai", keywords: ["home", "overview"] },
  { id: "nav-matters", label: "Go to Matters", group: "Navigate", icon: Briefcase, href: "/legai/matters", keywords: ["cases", "matters"] },
  { id: "nav-documents", label: "Go to Documents", group: "Navigate", icon: FileText, href: "/legai/documents", keywords: ["files", "library"] },
  { id: "nav-contracts", label: "Go to Contracts", group: "Navigate", icon: FileCheck, href: "/legai/contracts", keywords: ["agreements"] },
  { id: "nav-assistant", label: "Go to AI Assistant", group: "Navigate", icon: Bot, href: "/legai/assistant", keywords: ["chat", "ai"] },
  { id: "nav-research", label: "Go to Legal Research", group: "Navigate", icon: BookOpen, href: "/legai/research", keywords: ["research", "law", "cases"] },
  { id: "nav-agents", label: "Go to AI Agents", group: "Navigate", icon: Scale, href: "/legai/agents", keywords: ["agents", "swarm"] },
  { id: "nav-debate", label: "Go to Debate", group: "Navigate", icon: Swords, href: "/legai/debate", keywords: ["debate", "simulation"] },
  { id: "nav-automations", label: "Go to Automations", group: "Navigate", icon: Sparkles, href: "/legai/automations", keywords: ["workflows", "automation"] },
  { id: "nav-risk", label: "Go to Risk", group: "Navigate", icon: AlertTriangle, href: "/legai/risk", keywords: ["risk", "alerts"] },
  { id: "nav-search", label: "Go to Search", group: "Navigate", icon: Search, href: "/legai/search", keywords: ["find", "query"] },
  { id: "nav-hitl", label: "Go to Agent Control", group: "Navigate", icon: Gavel, href: "/legai/hitl", keywords: ["approvals", "hitl"] },
  { id: "nav-saved", label: "Go to Saved", group: "Navigate", icon: Shield, href: "/legai/saved", keywords: ["bookmarks", "saved"] },
  { id: "nav-settings", label: "Go to Settings", group: "Navigate", icon: Settings, href: "/legai/settings", keywords: ["preferences", "config"] },
  { id: "action-ask", label: "Ask LawMate", group: "Actions", icon: Bot, action: "openAsk", shortcut: "A", keywords: ["question", "chat"] },
  { id: "action-create-matter", label: "Create New Matter", group: "Actions", icon: Briefcase, action: "openCreateMatter", shortcut: "M", keywords: ["new", "matter"] },
];

export function isItemActive(pathname: string, item: NavChild): boolean {
  if (item.href === "/legai") return pathname === "/legai";
  if (item.matchPrefix) return pathname === item.matchPrefix || pathname.startsWith(item.matchPrefix + "/");
  return pathname === item.href;
}