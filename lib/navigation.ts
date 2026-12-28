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
  Bookmark,
  CheckCircle2,
  Settings,
  Scale,
  Sparkles,
  Shield,
  Users,
  Swords,
  BarChart3,
  Gavel,
  CircleDollarSign,
  FileCheck,
  FolderOpen,
  Clock,
  Archive,
  CalendarClock,
  ShieldAlert,
  GitCompare,
  Plus,
  Library,
  Share2,
  ScrollText,
  Workflow,
  Inbox,
  ClipboardList,
  Activity,
  ShieldCheck,
  KeyRound,
  Plug,
  Palette,
  Building2,
  Database,
  LifeBuoy,
  User as UserIcon,
  type LucideIcon,
} from "lucide-react";

export interface NavLeaf {
  /** Route href. Omit for non-navigable parent rows that only toggle children. */
  href?: string;
  /** i18n key under sidebar.items.* */
  label: string;
  icon: LucideIcon;
  badge?: string;
  /** Path prefix used for active matching. Defaults to href. */
  matchPrefix?: string;
  /** When true, only an exact pathname match is active (no prefix matching). */
  exact?: boolean;
  /** Nested items (second level). */
  children?: NavLeaf[];
}

// Back-compat alias used by existing components.
export type NavChild = NavLeaf;

export interface NavGroup {
  /** i18n key under sidebar.groups.* */
  label: string;
  icon?: LucideIcon;
  items: NavLeaf[];
  defaultOpen?: boolean;
}

export const NAVIGATION_GROUPS: NavGroup[] = [
  {
    label: "Workspace",
    defaultOpen: true,
    items: [
      { href: "/legai", label: "Overview", icon: LayoutDashboard, matchPrefix: "/legai", exact: true },
      {
        label: "Matters & Cases",
        icon: Briefcase,
        children: [
          { href: "/legai/matters", label: "All Matters", icon: FolderOpen, matchPrefix: "/legai/matters", exact: true },
          { href: "/legai/matters/open", label: "Active Matters", icon: Briefcase, matchPrefix: "/legai/matters/open" },
          { href: "/legai/matters/mine", label: "My Matters", icon: Users, matchPrefix: "/legai/matters/mine" },
          { href: "/legai/matters/deadlines", label: "Deadlines", icon: CalendarClock, matchPrefix: "/legai/matters/deadlines" },
          { href: "/legai/matters/closed", label: "Archived Matters", icon: Archive, matchPrefix: "/legai/matters/closed" },
          { href: "/legai/matters/conflicts", label: "Conflicts", icon: ShieldAlert, matchPrefix: "/legai/matters/conflicts" },
          { href: "/legai/matters/recent", label: "Recent", icon: Clock, matchPrefix: "/legai/matters/recent" },
          { href: "/legai/matters/favorites", label: "Favorites", icon: Bookmark, matchPrefix: "/legai/matters/favorites" },
          { href: "/legai/matters/on-hold", label: "On Hold", icon: Clock, matchPrefix: "/legai/matters/on-hold" },
          { href: "/legai/matters/analytics", label: "Analytics", icon: BarChart3, matchPrefix: "/legai/matters/analytics" },
        ],
      },
      { href: "/legai/search", label: "Universal Search", icon: Search, matchPrefix: "/legai/search" },
    ],
  },
  {
    label: "Legal Intelligence",
    defaultOpen: true,
    items: [
      {
        label: "AI Legal Research",
        icon: BookOpen,
        children: [
          { href: "/legai/research", label: "Research Workspace", icon: BookOpen, matchPrefix: "/legai/research", exact: true },
          { href: "/legai/research/new", label: "New Research", icon: Plus, matchPrefix: "/legai/research/new" },
          { href: "/legai/research/compare", label: "Compare", icon: GitCompare, matchPrefix: "/legai/research/compare" },
          { href: "/legai/research/analytics", label: "Research History", icon: History, matchPrefix: "/legai/research/analytics" },
        ],
      },
      { href: "/legai/documents/studio", label: "Drafting Studio", icon: Sparkles, matchPrefix: "/legai/documents/studio" },
      { href: "/legai/analysis", label: "Document Intelligence", icon: BarChart3, matchPrefix: "/legai/analysis" },
      {
        label: "Contract Review",
        icon: FileCheck,
        children: [
          { href: "/legai/contracts", label: "All Contracts", icon: FileCheck, matchPrefix: "/legai/contracts", exact: true },
          { href: "/legai/contracts/new", label: "New Review", icon: Plus, matchPrefix: "/legai/contracts/new" },
          { href: "/legai/contracts/analytics", label: "Analytics", icon: BarChart3, matchPrefix: "/legai/contracts/analytics" },
          { href: "/legai/contracts/clauses", label: "Clauses", icon: ScrollText, matchPrefix: "/legai/contracts/clauses" },
          { href: "/legai/contracts/counterparties", label: "Counterparties", icon: Users, matchPrefix: "/legai/contracts/counterparties" },
          { href: "/legai/contracts/renewals", label: "Renewals", icon: CalendarClock, matchPrefix: "/legai/contracts/renewals" },
          { href: "/legai/contracts/templates", label: "Templates Library", icon: ScrollText, matchPrefix: "/legai/contracts/templates" },
          { href: "/legai/contracts/approvals", label: "Approvals", icon: CheckCircle2, matchPrefix: "/legai/contracts/approvals" },
        ],
      },
      { href: "/legai/monitor", label: "Regulatory Intelligence", icon: Activity, matchPrefix: "/legai/monitor" },
      { href: "/legai/risk", label: "Compliance Monitoring", icon: ShieldCheck, matchPrefix: "/legai/risk" },
      { href: "/legai/saved", label: "Saved Research", icon: Bookmark, matchPrefix: "/legai/saved" },
    ],
  },
  {
    label: "Operations",
    defaultOpen: true,
    items: [
      { href: "/legai/assistant", label: "AI Assistant", icon: Bot, matchPrefix: "/legai/assistant" },
      {
        label: "AI Agents",
        icon: Scale,
        children: [
          { href: "/legai/agents", label: "Agent Overview", icon: Scale, matchPrefix: "/legai/agents", exact: true },
          { href: "/legai/agents/registry", label: "Agent Registry", icon: Users, matchPrefix: "/legai/agents/registry" },
          { href: "/legai/agents/live", label: "Live Runs", icon: Activity, matchPrefix: "/legai/agents/live" },
          { href: "/legai/agents/runs", label: "Agent History", icon: History, matchPrefix: "/legai/agents/runs" },
          { href: "/legai/agents/analytics", label: "Agent Analytics", icon: BarChart3, matchPrefix: "/legai/agents/analytics" },
          { href: "/legai/agents/audit", label: "Agent Audit", icon: ShieldCheck, matchPrefix: "/legai/agents/audit" },
          { href: "/legai/agents/budget", label: "Agent Budget", icon: CircleDollarSign, matchPrefix: "/legai/agents/budget" },
          { href: "/legai/agents/skills", label: "Agent Skills", icon: Sparkles, matchPrefix: "/legai/agents/skills" },
        ],
      },
      {
        label: "Tasks & Approvals",
        icon: Gavel,
        badge: "HITL",
        children: [
          { href: "/legai/hitl", label: "HITL Overview", icon: LayoutDashboard, matchPrefix: "/legai/hitl", exact: true },
          { href: "/legai/hitl/inbox", label: "Approvals Inbox", icon: Inbox, matchPrefix: "/legai/hitl/inbox" },
          { href: "/legai/hitl/history", label: "Approval History", icon: History, matchPrefix: "/legai/hitl/history" },
          { href: "/legai/hitl/analytics", label: "Analytics", icon: BarChart3, matchPrefix: "/legai/hitl/analytics" },
        ],
      },
      { href: "/legai/documents/library", label: "Knowledge Library", icon: Library, matchPrefix: "/legai/documents/library" },
      { href: "/legai/analytics", label: "Reports & Analytics", icon: BarChart3, matchPrefix: "/legai/analytics" },
      {
        label: "Automations",
        icon: Workflow,
        children: [
          { href: "/legai/automations", label: "Automations", icon: Workflow, matchPrefix: "/legai/automations", exact: true },
          { href: "/legai/automations/new", label: "New Automation", icon: Plus, matchPrefix: "/legai/automations/new" },
          { href: "/legai/automations/runs", label: "Runs", icon: Activity, matchPrefix: "/legai/automations/runs" },
          { href: "/legai/automations/integrations", label: "Integrations", icon: Plug, matchPrefix: "/legai/automations/integrations" },
          { href: "/legai/automations/templates", label: "Templates Library", icon: ScrollText, matchPrefix: "/legai/automations/templates" },
        ],
      },
      { href: "/legai/debate", label: "Debate Simulation", icon: Swords, matchPrefix: "/legai/debate" },
      { href: "/legai/train", label: "Dataset Training", icon: Database, matchPrefix: "/legai/train" },
    ],
  },
  {
    label: "Documents",
    defaultOpen: false,
    items: [
      {
        label: "Documents",
        icon: FileText,
        children: [
          { href: "/legai/documents", label: "All Documents", icon: FileText, matchPrefix: "/legai/documents", exact: true },
          { href: "/legai/documents/drafts", label: "Drafts", icon: FileSignature, matchPrefix: "/legai/documents/drafts" },
          { href: "/legai/documents/recent", label: "Recent", icon: Clock, matchPrefix: "/legai/documents/recent" },
          { href: "/legai/documents/shared", label: "Shared Documents", icon: Share2, matchPrefix: "/legai/documents/shared" },
          { href: "/legai/documents/templates", label: "Templates Library", icon: ScrollText, matchPrefix: "/legai/documents/templates" },
        ],
      },
    ],
  },
  {
    label: "Administration",
    defaultOpen: false,
    items: [
      { href: "/legai/settings/users", label: "Team Management", icon: Users, matchPrefix: "/legai/settings/users" },
      {
        label: "Settings",
        icon: Settings,
        children: [
          { href: "/legai/settings", label: "General Settings", icon: Settings, matchPrefix: "/legai/settings", exact: true },
          { href: "/legai/settings/profile", label: "Profile", icon: UserIcon, matchPrefix: "/legai/settings/profile" },
          { href: "/legai/settings/appearance", label: "Appearance", icon: Palette, matchPrefix: "/legai/settings/appearance" },
          { href: "/legai/settings/integrations", label: "Integrations", icon: Plug, matchPrefix: "/legai/settings/integrations" },
          { href: "/legai/settings/security", label: "Security", icon: KeyRound, matchPrefix: "/legai/settings/security" },
          { href: "/legai/settings/notifications", label: "Notifications", icon: Bell, matchPrefix: "/legai/settings/notifications" },
          { href: "/legai/settings/ai", label: "AI Governance", icon: Shield, matchPrefix: "/legai/settings/ai" },
          { href: "/legai/settings/byok", label: "BYOK", icon: KeyRound, matchPrefix: "/legai/settings/byok" },
        ],
      },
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

/** Flattened nav leaves (including nested children) for command/search surfaces. */
export function flattenNavItems(groups: NavGroup[] = NAVIGATION_GROUPS): NavLeaf[] {
  const out: NavLeaf[] = [];
  const walk = (items: NavLeaf[]) => {
    for (const item of items) {
      if (item.href) out.push(item);
      if (item.children?.length) walk(item.children);
    }
  };
  for (const g of groups) walk(g.items);
  return out;
}

export const COMMAND_ITEMS: CommandItem[] = [
  { id: "nav-dashboard", label: "Go to Overview", group: "Navigate", icon: LayoutDashboard, href: "/legai", keywords: ["home", "overview", "dashboard"] },
  { id: "nav-matters", label: "Go to Matters", group: "Navigate", icon: Briefcase, href: "/legai/matters", keywords: ["cases", "matters"] },
  { id: "nav-documents", label: "Go to Documents", group: "Navigate", icon: FileText, href: "/legai/documents", keywords: ["files", "library"] },
  { id: "nav-contracts", label: "Go to Contracts", group: "Navigate", icon: FileCheck, href: "/legai/contracts", keywords: ["agreements", "contract review"] },
  { id: "nav-assistant", label: "Go to AI Command Center", group: "Navigate", icon: Bot, href: "/legai/assistant", keywords: ["chat", "ai", "assistant"] },
  { id: "nav-research", label: "Go to Legal Research", group: "Navigate", icon: BookOpen, href: "/legai/research", keywords: ["research", "law", "cases"] },
  { id: "nav-agents", label: "Go to AI Agents", group: "Navigate", icon: Scale, href: "/legai/agents", keywords: ["agents", "swarm"] },
  { id: "nav-debate", label: "Go to Debate", group: "Navigate", icon: Swords, href: "/legai/debate", keywords: ["debate", "simulation"] },
  { id: "nav-automations", label: "Go to Automations", group: "Navigate", icon: Workflow, href: "/legai/automations", keywords: ["workflows", "automation"] },
  { id: "nav-risk", label: "Go to Risk Assessment", group: "Navigate", icon: AlertTriangle, href: "/legai/risk", keywords: ["risk", "alerts"] },
  { id: "nav-search", label: "Go to Search", group: "Navigate", icon: Search, href: "/legai/search", keywords: ["find", "query"] },
  { id: "nav-hitl", label: "Go to Agent Control", group: "Navigate", icon: Gavel, href: "/legai/hitl", keywords: ["approvals", "hitl"] },
  { id: "nav-saved", label: "Go to Saved Research", group: "Navigate", icon: Bookmark, href: "/legai/saved", keywords: ["bookmarks", "saved"] },
  { id: "nav-settings", label: "Go to Settings", group: "Navigate", icon: Settings, href: "/legai/settings", keywords: ["preferences", "config"] },
  { id: "action-ask", label: "Ask LawMate", group: "Actions", icon: Bot, action: "openAsk", shortcut: "A", keywords: ["question", "chat"] },
  { id: "action-create-matter", label: "Create New Matter", group: "Actions", icon: Briefcase, action: "openCreateMatter", shortcut: "M", keywords: ["new", "matter"] },
];

/**
 * Match a nav item against a pathname.
 * - Exact-only for the workspace root (/legai) or when item.exact is true.
 * - For prefix matches, prefer the most specific (longest) match; callers should
 *   use `isItemActive` for boolean checks and `pickBestMatchHref` to avoid
 *   highlighting multiple nested items.
 */
export function matchesPath(
  pathname: string,
  href: string,
  matchPrefix?: string,
  exact?: boolean,
): boolean {
  if (exact || href === "/legai") return pathname === href;
  const prefix = matchPrefix ?? href;
  return pathname === prefix || pathname.startsWith(prefix + "/");
}

export function isItemActive(pathname: string, item: NavLeaf): boolean {
  if (item.href && matchesPath(pathname, item.href, item.matchPrefix, item.exact)) return true;
  return item.children?.some((c) => isItemActive(pathname, c)) ?? false;
}

/** Return the href of the most-specific active leaf (longest matching prefix). */
export function pickBestMatchHref(pathname: string, groups: NavGroup[] = NAVIGATION_GROUPS): string | null {
  let best: string | null = null;
  let bestLen = -1;
  const walk = (items: NavLeaf[]) => {
    for (const item of items) {
      if (item.href) {
        const prefix = item.matchPrefix ?? item.href;
        const exact = item.exact || item.href === "/legai";
        const matched = exact
          ? pathname === item.href
          : pathname === prefix || pathname.startsWith(prefix + "/");
        const score = exact ? prefix.length + 1000 : prefix.length;
        if (matched && score > bestLen) {
          best = item.href;
          bestLen = score;
        }
      }
      if (item.children) walk(item.children);
    }
  };
  for (const g of groups) walk(g.items);
  return best;
}

export function hasActiveDescendant(pathname: string, item: NavLeaf): boolean {
  return item.children?.some((c) => isItemActive(pathname, c)) ?? false;
}
