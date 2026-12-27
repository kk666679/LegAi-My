"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import * as React from "react";
import {
  Bell,
  Building2,
  ChevronDown,
  ChevronRight,
  ChevronsUpDownIcon as ChevronsUpDown,
  HelpCircle,
  LifeBuoy,
  LogOut,
  PanelLeftClose,
  PanelLeftOpen,
  Plus,
  Settings,
  User as UserIcon,
  type LucideIcon,
} from "lucide-react";

import { cn } from "@/lib/utils";
import { BRAND } from "@/lib/brand";
import {
  NAVIGATION_GROUPS,
  flattenNavItems,
  hasActiveDescendant,
  isItemActive,
  pickBestMatchHref,
  type NavGroup,
  type NavLeaf,
} from "@/lib/navigation";
import { useTranslation } from "@/i18n/hooks/use-translation";
import { useAuth } from "@/components/auth-provider";

import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Collapsible,
  CollapsibleContent,
  CollapsibleTrigger,
} from "@/components/ui/collapsible";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Sheet, SheetContent, SheetTitle } from "@/components/ui/sheet";
import {
  Tooltip,
  TooltipContent,
  TooltipTrigger,
} from "@/components/ui/tooltip";
import { LawMateMark } from "@/components/navigation/Logo";

const STORAGE_KEY = "lawmate:sidebar:collapsed";
const GROUPS_STORAGE_KEY = "lawmate:sidebar:groups:v2";
const SIDEBAR_NAV_ID = "lawmate-sidebar-nav";

function readJSON<T>(key: string): T | null {
  if (typeof window === "undefined") return null;
  try {
    const raw = localStorage.getItem(key);
    if (!raw) return null;
    return JSON.parse(raw) as T;
  } catch {
    return null;
  }
}

function writeJSON(key: string, value: unknown) {
  try {
    localStorage.setItem(key, JSON.stringify(value));
  } catch {
    /* ignore */
  }
}

function initials(name?: string | null, email?: string | null) {
  if (name) {
    return name
      .split(" ")
      .filter(Boolean)
      .map((p) => p[0])
      .slice(0, 2)
      .join("")
      .toUpperCase();
  }
  if (email) return email.slice(0, 2).toUpperCase();
  return "LM";
}

export interface SidebarProps {
  collapsed?: boolean;
  onToggleCollapsed?: () => void;
  onNavigate?: () => void;
  variant?: "desktop" | "drawer";
  className?: string;
}

/**
 * Smart sidebar container. Composes header, navigation, and footer.
 * Used by both the desktop fixed sidebar and mobile drawer.
 */
export function SmartSidebar(props: SidebarProps) {
  return <Sidebar {...props} />;
}

export function Sidebar({
  collapsed = false,
  onToggleCollapsed,
  onNavigate,
  variant = "desktop",
  className,
}: SidebarProps) {
  const pathname = usePathname();
  const { t } = useTranslation("sidebar");
  const { user, logout } = useAuth();
  const router = useRouter();

  const [groupOpen, setGroupOpen] = React.useState<Record<string, boolean>>({});
  const [groupsHydrated, setGroupsHydrated] = React.useState(false);

  React.useEffect(() => {
    const stored = readJSON<Record<string, boolean>>(GROUPS_STORAGE_KEY);
    if (stored && typeof stored === "object") setGroupOpen(stored);
    setGroupsHydrated(true);
  }, []);

  const bestMatchHref = React.useMemo(
    () => pickBestMatchHref(pathname, NAVIGATION_GROUPS),
    [pathname],
  );

  // Auto-expand groups that contain the active route (without clobbering manual state).
  React.useEffect(() => {
    if (!groupsHydrated) return;
    setGroupOpen((prev) => {
      let changed = false;
      const next = { ...prev };
      for (const group of NAVIGATION_GROUPS) {
        const active = group.items.some((item) => isItemActive(pathname, item));
        if (active && prev[group.label] === false) {
          next[group.label] = true;
          changed = true;
        }
        // Expand parents for nested active children.
        for (const item of group.items) {
          if (item.children?.length && hasActiveDescendant(pathname, item)) {
            const k = `sub:${item.label}`;
            if (prev[k] === false) {
              next[k] = true;
              changed = true;
            }
          }
        }
      }
      return changed ? next : prev;
    });
  }, [pathname, groupsHydrated]);

  const setGroup = React.useCallback((key: string, value: boolean) => {
    setGroupOpen((prev) => {
      const next = { ...prev, [key]: value };
      writeJSON(GROUPS_STORAGE_KEY, next);
      return next;
    });
  }, []);

  const isGroupOpen = React.useCallback(
    (group: NavGroup) => {
      const active = group.items.some((item) => isItemActive(pathname, item));
      if (!groupsHydrated) return (group.defaultOpen ?? false) || active;
      const stored = groupOpen[group.label];
      if (stored !== undefined) return stored;
      return (group.defaultOpen ?? false) || active;
    },
    [groupOpen, groupsHydrated, pathname],
  );

  const isSubOpen = React.useCallback(
    (item: NavLeaf) => {
      const key = `sub:${item.label}`;
      const active = hasActiveDescendant(pathname, item);
      if (!groupsHydrated) return active;
      const stored = groupOpen[key];
      if (stored !== undefined) return stored;
      return active;
    },
    [groupOpen, groupsHydrated, pathname],
  );

  const handleLogout = React.useCallback(async () => {
    try {
      await logout();
    } catch {
      router.push("/legai/login");
    }
  }, [logout, router]);

  const itemLabel = React.useCallback(
    (key: string) => t(`items.${key}`, undefined, key),
    [t],
  );
  const groupLabel = React.useCallback(
    (key: string) => t(`groups.${key}`, undefined, key),
    [t],
  );

  const workspaceName = user?.org?.name || "LawMate Workspace";

  return (
    <div
      className={cn(
        "flex h-full min-h-0 flex-col bg-[hsl(222_47%_11%)] text-slate-100",
        variant === "drawer" && "bg-[hsl(222_47%_11%)]",
        className,
      )}
    >
      <SidebarHeader
        collapsed={collapsed}
        onNavigate={onNavigate}
        workspaceName={workspaceName}
        brandName={t("brandName", undefined, BRAND.shortName)}
        tagline={t("brandTagline", undefined, "Legal AI OS")}
        onToggleCollapsed={onToggleCollapsed}
      />

      <ScrollArea className="min-h-0 flex-1">
        <SidebarNavigation
          collapsed={collapsed}
          pathname={pathname}
          bestMatchHref={bestMatchHref}
          isGroupOpen={isGroupOpen}
          setGroup={setGroup}
          isSubOpen={isSubOpen}
          itemLabel={itemLabel}
          groupLabel={groupLabel}
          onNavigate={onNavigate}
        />
      </ScrollArea>

      <SidebarFooter
        collapsed={collapsed}
        onToggleCollapsed={onToggleCollapsed}
        onNavigate={onNavigate}
        onLogout={handleLogout}
        user={user}
        itemLabel={itemLabel}
      />
    </div>
  );
}

/* -------------------------------------------------------------------------- */
/* Header                                                                     */
/* -------------------------------------------------------------------------- */

export interface SidebarHeaderProps {
  collapsed: boolean;
  onNavigate?: () => void;
  workspaceName: string;
  brandName: string;
  tagline: string;
  onToggleCollapsed?: () => void;
}

export function SidebarHeader({
  collapsed,
  onNavigate,
  workspaceName,
  brandName,
  tagline,
  onToggleCollapsed,
}: SidebarHeaderProps) {
  return (
    <div
      className={cn(
        "border-b border-white/10 px-3 py-3",
        collapsed && "px-2",
      )}
    >
      <div className={cn("flex items-center gap-2.5", collapsed && "justify-center")}>
        <Link
          href="/legai"
          onClick={onNavigate}
          aria-label={brandName}
          className="group flex min-w-0 flex-1 items-center gap-2.5 rounded-md outline-none ring-offset-background focus-visible:ring-2 focus-visible:ring-sky-400/60"
        >
          <span className="grid size-9 shrink-0 place-items-center rounded-lg bg-white/5 ring-1 ring-white/10">
            <LawMateMark size="sm" aria-hidden="true" />
          </span>
          {!collapsed && (
            <div className="min-w-0 leading-tight">
              <div className="truncate text-[15px] font-semibold tracking-tight text-white">
                {brandName}
              </div>
              <div className="truncate text-[10px] font-medium uppercase tracking-[0.14em] text-slate-400">
                {tagline}
              </div>
            </div>
          )}
        </Link>

        {!collapsed && onToggleCollapsed && (
          <button
            type="button"
            onClick={onToggleCollapsed}
            aria-label="Collapse sidebar"
            aria-expanded={true}
            aria-controls={SIDEBAR_NAV_ID}
            className="inline-flex size-8 shrink-0 items-center justify-center rounded-md text-slate-400 transition-colors hover:bg-white/[0.06] hover:text-slate-100 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-sky-400/60"
            title="Collapse sidebar"
          >
            <PanelLeftClose className="size-4" aria-hidden />
          </button>
        )}
      </div>

      {collapsed ? (
        onToggleCollapsed ? (
          <div className="mt-2 flex justify-center">
            <button
              type="button"
              onClick={onToggleCollapsed}
              aria-label="Expand sidebar"
              aria-expanded={false}
              aria-controls={SIDEBAR_NAV_ID}
              className="inline-flex size-8 items-center justify-center rounded-md text-slate-400 transition-colors hover:bg-white/[0.06] hover:text-slate-100 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-sky-400/60"
              title="Expand sidebar"
            >
              <PanelLeftOpen className="size-4" aria-hidden />
            </button>
          </div>
        ) : null
      ) : (
        <div className="mt-3 space-y-2">
          <button
            type="button"
            className="flex w-full items-center gap-2 rounded-md border border-white/10 bg-white/[0.04] px-2.5 py-2 text-left transition-colors hover:bg-white/[0.07] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-sky-400/60"
            title={workspaceName}
            aria-label={`Workspace: ${workspaceName}`}
          >
            <span className="grid size-6 shrink-0 place-items-center rounded bg-sky-500/15 text-sky-300 ring-1 ring-sky-400/20">
              <Building2 className="size-3.5" aria-hidden />
            </span>
            <div className="min-w-0 flex-1">
              <div className="truncate text-[11px] font-medium text-slate-200">
                {workspaceName}
              </div>
              <div className="truncate text-[10px] text-slate-400">Organisation workspace</div>
            </div>
            <span className="inline-flex items-center gap-1 rounded-full bg-emerald-500/15 px-1.5 py-0.5 text-[9px] font-medium text-emerald-300 ring-1 ring-emerald-400/20">
              <span className="size-1 rounded-full bg-emerald-400" aria-hidden />
              Live
            </span>
            <ChevronsUpDown className="size-3.5 shrink-0 text-slate-500" aria-hidden />
          </button>
          <Link
            href="/legai/assistant"
            onClick={onNavigate}
            className="flex w-full items-center gap-2 rounded-md bg-sky-500/15 px-2.5 py-2 text-[13px] font-medium text-sky-100 ring-1 ring-sky-400/20 transition-colors hover:bg-sky-500/20 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-sky-400/60"
          >
            <span className="grid size-6 shrink-0 place-items-center rounded bg-sky-400/15 text-sky-200">
              <Plus className="size-3.5" aria-hidden />
            </span>
            <span className="min-w-0 flex-1 truncate">Quick create</span>
            <span className="text-[10px] text-sky-300/80">AI</span>
          </Link>
        </div>
      )}
    </div>
  );
}

/* -------------------------------------------------------------------------- */
/* Navigation                                                                 */
/* -------------------------------------------------------------------------- */

interface SidebarNavigationProps {
  collapsed: boolean;
  pathname: string;
  bestMatchHref: string | null;
  isGroupOpen: (group: NavGroup) => boolean;
  setGroup: (key: string, value: boolean) => void;
  isSubOpen: (item: NavLeaf) => boolean;
  itemLabel: (key: string) => string;
  groupLabel: (key: string) => string;
  onNavigate?: () => void;
}

export function SidebarNavigation({
  collapsed,
  pathname,
  bestMatchHref,
  isGroupOpen,
  setGroup,
  isSubOpen,
  itemLabel,
  groupLabel,
  onNavigate,
}: SidebarNavigationProps) {
  return (
    <nav
      id={SIDEBAR_NAV_ID}
      aria-label="Primary navigation"
      className={cn("space-y-1 px-2 py-3", collapsed && "px-1.5")}
    >
      {NAVIGATION_GROUPS.map((group) => (
        <SidebarGroup
          key={group.label}
          group={group}
          collapsed={collapsed}
          pathname={pathname}
          bestMatchHref={bestMatchHref}
          open={isGroupOpen(group)}
          onOpenChange={(v) => setGroup(group.label, v)}
          isSubOpen={isSubOpen}
          setGroup={setGroup}
          itemLabel={itemLabel}
          groupLabel={groupLabel}
          onNavigate={onNavigate}
        />
      ))}
    </nav>
  );
}

/* -------------------------------------------------------------------------- */
/* Group                                                                      */
/* -------------------------------------------------------------------------- */

interface SidebarGroupProps {
  group: NavGroup;
  collapsed: boolean;
  pathname: string;
  bestMatchHref: string | null;
  open: boolean;
  onOpenChange: (open: boolean) => void;
  isSubOpen: (item: NavLeaf) => boolean;
  setGroup: (key: string, value: boolean) => void;
  itemLabel: (key: string) => string;
  groupLabel: (key: string) => string;
  onNavigate?: () => void;
}

export function SidebarGroup({
  group,
  collapsed,
  pathname,
  bestMatchHref,
  open,
  onOpenChange,
  isSubOpen,
  setGroup,
  itemLabel,
  groupLabel,
  onNavigate,
}: SidebarGroupProps) {
  const active = group.items.some((item) => isItemActive(pathname, item));
  const label = groupLabel(group.label);
  const contentId = `${SIDEBAR_NAV_ID}-group-${slug(group.label)}`;

  // In collapsed mode, show a compact icon list (no group headers/accordions).
  if (collapsed) {
    return (
      <div className="mb-2 space-y-0.5 border-b border-white/5 pb-2 last:border-b-0 last:pb-0">
        {group.items.map((item) => (
          <SidebarMenuItem
            key={item.label}
            item={item}
            collapsed={collapsed}
            pathname={pathname}
            bestMatchHref={bestMatchHref}
            isSubOpen={isSubOpen}
            setGroup={setGroup}
            itemLabel={itemLabel}
            onNavigate={onNavigate}
            depth={0}
          />
        ))}
      </div>
    );
  }

  return (
    <Collapsible open={open} onOpenChange={onOpenChange} className="mb-1">
      <CollapsibleTrigger asChild>
        <button
          type="button"
          aria-controls={contentId}
          aria-expanded={open}
          className={cn(
            "group flex w-full items-center gap-2 rounded-md px-2.5 py-1.5 text-left",
            "text-[10px] font-semibold uppercase tracking-[0.14em] transition-colors",
            "outline-none focus-visible:ring-2 focus-visible:ring-sky-400/60",
            active ? "text-slate-100" : "text-slate-400 hover:text-slate-200",
          )}
        >
          <span className="min-w-0 flex-1 truncate">{label}</span>
          {active && !open && (
            <span className="size-1.5 shrink-0 rounded-full bg-sky-400" aria-hidden />
          )}
          <ChevronDown
            className={cn(
              "size-3.5 shrink-0 text-slate-500 transition-transform duration-200",
              !open && "-rotate-90",
            )}
            aria-hidden
          />
        </button>
      </CollapsibleTrigger>
      <CollapsibleContent
        id={contentId}
        className="overflow-hidden data-[state=closed]:animate-accordion-up data-[state=open]:animate-accordion-down"
      >
        <div className="mt-0.5 space-y-0.5 pb-1">
          {group.items.map((item) => (
            <SidebarMenuItem
              key={item.label}
              item={item}
              collapsed={collapsed}
              pathname={pathname}
              bestMatchHref={bestMatchHref}
              isSubOpen={isSubOpen}
              setGroup={setGroup}
              itemLabel={itemLabel}
              onNavigate={onNavigate}
              depth={0}
            />
          ))}
        </div>
      </CollapsibleContent>
    </Collapsible>
  );
}

/* -------------------------------------------------------------------------- */
/* Menu item / submenu                                                        */
/* -------------------------------------------------------------------------- */

interface SidebarMenuItemProps {
  item: NavLeaf;
  collapsed: boolean;
  pathname: string;
  bestMatchHref: string | null;
  isSubOpen: (item: NavLeaf) => boolean;
  setGroup: (key: string, value: boolean) => void;
  itemLabel: (key: string) => string;
  onNavigate?: () => void;
  depth: number;
}

export function SidebarMenuItem({
  item,
  collapsed,
  pathname,
  bestMatchHref,
  isSubOpen,
  setGroup,
  itemLabel,
  onNavigate,
  depth,
}: SidebarMenuItemProps) {
  const hasChildren = Boolean(item.children?.length);
  const active = isItemActive(pathname, item);
  const isExactActive = item.href ? bestMatchHref === item.href : false;
  const open = hasChildren ? isSubOpen(item) : false;
  const label = itemLabel(item.label);
  const Icon = item.icon as LucideIcon;
  const subId = `${SIDEBAR_NAV_ID}-sub-${slug(item.label)}`;

  // Nested parent (has children) — render as a toggle row + submenu.
  if (hasChildren) {
    if (collapsed) {
      // Collapsed: show parent icon; tooltip reveals label and flyout-like hint.
      // We keep it simple and reliable: clicking opens the first navigable child.
      const firstChild = flattenFirstHref(item);
      const trigger = (
        <Link
          href={firstChild ?? "/legai"}
          onClick={onNavigate}
          aria-label={label}
          aria-current={active ? "page" : undefined}
          className={cn(
            "group relative flex items-center justify-center rounded-md px-2 py-2 text-sm transition-colors",
            "outline-none focus-visible:ring-2 focus-visible:ring-sky-400/60",
            active
              ? "bg-white/10 text-white"
              : "text-slate-400 hover:bg-white/[0.06] hover:text-slate-100",
          )}
        >
          <ActiveRail active={active} />
          <Icon className={cn("size-[18px] shrink-0", active && "text-sky-300")} aria-hidden />
        </Link>
      );

      return (
        <Tooltip delayDuration={150}>
          <TooltipTrigger asChild>{trigger}</TooltipTrigger>
          <TooltipContent side="right" sideOffset={10} className="max-w-[220px]">
            <div className="font-medium">{label}</div>
            <div className="mt-1 space-y-0.5 text-[11px] text-muted-foreground">
              {item.children?.slice(0, 6).map((c) => (
                <div key={c.label} className={cn(isItemActive(pathname, c) && "text-foreground")}>
                  {itemLabel(c.label)}
                </div>
              ))}
            </div>
          </TooltipContent>
        </Tooltip>
      );
    }

    return (
      <Collapsible open={open} onOpenChange={(v) => setGroup(`sub:${item.label}`, v)}>
        <CollapsibleTrigger asChild>
          <button
            type="button"
            aria-controls={subId}
            aria-expanded={open}
            className={cn(
              "group relative flex w-full items-center gap-3 rounded-md px-3 py-2 text-sm transition-colors",
              "outline-none focus-visible:ring-2 focus-visible:ring-sky-400/60",
              active
                ? "bg-white/[0.06] text-slate-100"
                : "text-slate-300 hover:bg-white/[0.05] hover:text-white",
              depth > 0 && "pl-9",
            )}
          >
            <ActiveRail active={active} />
            <Icon className={cn("size-4 shrink-0", active ? "text-sky-300" : "text-slate-400 group-hover:text-slate-200")} aria-hidden />
            <span className="min-w-0 flex-1 truncate text-left">{label}</span>
            {item.badge && <SidebarBadge badge={item.badge} />}
            <ChevronRight
              className={cn(
                "size-3.5 shrink-0 text-slate-500 transition-transform duration-200",
                open && "rotate-90",
              )}
              aria-hidden
            />
          </button>
        </CollapsibleTrigger>
        <CollapsibleContent
          id={subId}
          className="overflow-hidden data-[state=closed]:animate-accordion-up data-[state=open]:animate-accordion-down"
        >
          <SidebarSubmenu
            items={item.children ?? []}
            pathname={pathname}
            bestMatchHref={bestMatchHref}
            isSubOpen={isSubOpen}
            setGroup={setGroup}
            itemLabel={itemLabel}
            onNavigate={onNavigate}
            depth={depth + 1}
          />
        </CollapsibleContent>
      </Collapsible>
    );
  }

  // Leaf link.
  const href = item.href ?? "/legai";
  const link = (
    <Link
      href={href}
      onClick={onNavigate}
      aria-current={isExactActive ? "page" : undefined}
      aria-label={collapsed ? label : undefined}
      className={cn(
        "group relative flex items-center gap-3 rounded-md px-3 py-2 text-sm transition-colors",
        "outline-none focus-visible:ring-2 focus-visible:ring-sky-400/60",
        isExactActive
          ? "bg-sky-500/15 font-medium text-white shadow-[inset_0_0_0_1px_rgba(56,189,248,0.12)]"
          : "text-slate-300 hover:bg-white/[0.05] hover:text-white",
        collapsed && "justify-center px-2",
        depth > 0 && !collapsed && "py-1.5 pl-10 text-[13px]",
      )}
    >
      <ActiveRail active={isExactActive} />
      <Icon
        className={cn(
          "shrink-0",
          depth > 0 ? "size-[15px]" : "size-4",
          isExactActive ? "text-sky-300" : "text-slate-400 group-hover:text-slate-200",
        )}
        aria-hidden
      />
      {!collapsed && (
        <>
          <span className="min-w-0 flex-1 truncate">{label}</span>
          {item.badge && <SidebarBadge badge={item.badge} />}
        </>
      )}
    </Link>
  );

  if (!collapsed) return link;

  return (
    <Tooltip delayDuration={150}>
      <TooltipTrigger asChild>{link}</TooltipTrigger>
      <TooltipContent side="right" sideOffset={10}>
        {label}
      </TooltipContent>
    </Tooltip>
  );
}

export interface SidebarSubmenuProps {
  items: NavLeaf[];
  pathname: string;
  bestMatchHref: string | null;
  isSubOpen: (item: NavLeaf) => boolean;
  setGroup: (key: string, value: boolean) => void;
  itemLabel: (key: string) => string;
  onNavigate?: () => void;
  depth: number;
}

export function SidebarSubmenu({
  items,
  pathname,
  bestMatchHref,
  isSubOpen,
  setGroup,
  itemLabel,
  onNavigate,
  depth,
}: SidebarSubmenuProps) {
  return (
    <div className="relative mt-0.5 space-y-0.5 pb-1 pl-3">
      <span
        aria-hidden
        className="absolute bottom-1 left-[22px] top-1 w-px bg-white/10"
      />
      {items.map((child) => (
        <SidebarMenuItem
          key={child.label}
          item={child}
          collapsed={false}
          pathname={pathname}
          bestMatchHref={bestMatchHref}
          isSubOpen={isSubOpen}
          setGroup={setGroup}
          itemLabel={itemLabel}
          onNavigate={onNavigate}
          depth={depth}
        />
      ))}
    </div>
  );
}

/* -------------------------------------------------------------------------- */
/* Footer                                                                     */
/* -------------------------------------------------------------------------- */

export interface SidebarFooterProps {
  collapsed: boolean;
  onToggleCollapsed?: () => void;
  onNavigate?: () => void;
  onLogout: () => Promise<void>;
  user: { name?: string | null; email?: string | null; role?: string | null; org?: { name?: string | null } | null } | null;
  itemLabel: (key: string) => string;
}

export function SidebarFooter({
  collapsed,
  onToggleCollapsed,
  onNavigate,
  onLogout,
  user,
  itemLabel,
}: SidebarFooterProps) {
  const name = user?.name || user?.email || "User";
  const email = user?.email || "";
  const role = (user?.role || "member").replace(/_/g, " ");

  return (
    <div className={cn("border-t border-white/10 p-2", collapsed && "px-1.5")}>
      {!collapsed && (
        <div className="mb-2 space-y-0.5 px-1">
          <SidebarUtilityLink
            href="/resources/documentation"
            icon={HelpCircle}
            label="Help & Support"
            onNavigate={onNavigate}
          />
          <SidebarUtilityLink
            href="/legai/hitl"
            icon={Bell}
            label="Notifications"
            onNavigate={onNavigate}
          />
          <SidebarUtilityLink
            href="/legai/settings"
            icon={Settings}
            label="Settings"
            onNavigate={onNavigate}
          />
        </div>
      )}

      <SidebarUserMenu
        collapsed={collapsed}
        name={name}
        email={email}
        role={role}
        onNavigate={onNavigate}
        onLogout={onLogout}
      />

      {onToggleCollapsed && collapsed && (
        <SidebarToggle collapsed={collapsed} onToggleCollapsed={onToggleCollapsed} />
      )}
    </div>
  );
}

function SidebarUtilityLink({
  href,
  icon: Icon,
  label,
  onNavigate,
}: {
  href: string;
  icon: LucideIcon;
  label: string;
  onNavigate?: () => void;
}) {
  return (
    <Link
      href={href}
      onClick={onNavigate}
      className="flex items-center gap-2.5 rounded-md px-2 py-1.5 text-[13px] text-slate-400 transition-colors hover:bg-white/[0.05] hover:text-slate-100 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-sky-400/60"
    >
      <Icon className="size-4 shrink-0" aria-hidden />
      <span className="truncate">{label}</span>
    </Link>
  );
}

interface SidebarUserMenuProps {
  collapsed: boolean;
  name: string;
  email: string;
  role: string;
  onNavigate?: () => void;
  onLogout: () => Promise<void>;
}

function SidebarUserMenu({
  collapsed,
  name,
  email,
  role,
  onNavigate,
  onLogout,
}: SidebarUserMenuProps) {
  const avatar = (
    <Avatar className="size-8 rounded-lg ring-1 ring-white/15">
      <AvatarFallback className="rounded-lg bg-sky-500/15 text-[11px] font-semibold text-sky-200">
        {initials(name, email)}
      </AvatarFallback>
    </Avatar>
  );

  const trigger = (
    <button
      type="button"
      className={cn(
        "flex w-full items-center gap-2.5 rounded-md px-2 py-2 text-left transition-colors hover:bg-white/[0.05] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-sky-400/60",
        collapsed && "justify-center px-1",
      )}
      aria-label={collapsed ? `User menu for ${name}` : undefined}
    >
      {avatar}
      {!collapsed && (
        <>
          <div className="min-w-0 flex-1">
            <div className="truncate text-[13px] font-medium text-slate-100">{name}</div>
            <div className="truncate text-[10px] capitalize text-slate-400">{role}</div>
          </div>
          <ChevronsUpDown className="size-4 shrink-0 text-slate-500" aria-hidden />
        </>
      )}
    </button>
  );

  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>{trigger}</DropdownMenuTrigger>
      <DropdownMenuContent
        side={collapsed ? "right" : "top"}
        align={collapsed ? "start" : "center"}
        sideOffset={8}
        className="w-56"
      >
        <DropdownMenuLabel className="font-normal">
          <div className="flex items-center gap-2">
            {avatar}
            <div className="min-w-0">
              <div className="truncate text-sm font-medium">{name}</div>
              {email && <div className="truncate text-xs text-muted-foreground">{email}</div>}
              <div className="truncate text-xs capitalize text-muted-foreground">{role}</div>
            </div>
          </div>
        </DropdownMenuLabel>
        <DropdownMenuSeparator />
        <DropdownMenuItem asChild>
          <Link href="/legai/settings/profile" onClick={onNavigate} className="gap-2">
            <UserIcon className="size-4" aria-hidden />
            Profile
          </Link>
        </DropdownMenuItem>
        <DropdownMenuItem asChild>
          <Link href="/legai/settings" onClick={onNavigate} className="gap-2">
            <Settings className="size-4" aria-hidden />
            Settings
          </Link>
        </DropdownMenuItem>
        <DropdownMenuItem asChild>
          <Link href="/resources/documentation" onClick={onNavigate} className="gap-2">
            <LifeBuoy className="size-4" aria-hidden />
            Help & Support
          </Link>
        </DropdownMenuItem>
        <DropdownMenuSeparator />
        <DropdownMenuItem
          onSelect={(e) => {
            e.preventDefault();
            void onLogout();
          }}
          className="gap-2 text-red-500 focus:text-red-500"
        >
          <LogOut className="size-4" aria-hidden />
          Sign out
        </DropdownMenuItem>
      </DropdownMenuContent>
    </DropdownMenu>
  );
}

export interface SidebarToggleProps {
  collapsed: boolean;
  onToggleCollapsed: () => void;
}

export function SidebarToggle({ collapsed, onToggleCollapsed }: SidebarToggleProps) {
  const label = collapsed ? "Expand sidebar" : "Collapse sidebar";
  return (
    <Tooltip delayDuration={150}>
      <TooltipTrigger asChild>
        <Button
          type="button"
          variant="ghost"
          size="sm"
          onClick={onToggleCollapsed}
          aria-label={label}
          aria-expanded={!collapsed}
          aria-controls={SIDEBAR_NAV_ID}
          className={cn(
            "mt-2 w-full justify-center gap-2 text-slate-400 hover:bg-white/[0.06] hover:text-slate-100",
            !collapsed && "justify-start px-2.5",
          )}
        >
          {collapsed ? (
            <PanelLeftOpen className="size-4" aria-hidden />
          ) : (
            <PanelLeftClose className="size-4" aria-hidden />
          )}
          {!collapsed && <span className="text-[13px]">Collapse sidebar</span>}
        </Button>
      </TooltipTrigger>
      {collapsed && <TooltipContent side="right" sideOffset={10}>{label}</TooltipContent>}
    </Tooltip>
  );
}

/* -------------------------------------------------------------------------- */
/* Mobile drawer                                                              */
/* -------------------------------------------------------------------------- */

export interface MobileSidebarDrawerProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
}

export function MobileSidebarDrawer({ open, onOpenChange }: MobileSidebarDrawerProps) {
  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent
        side="left"
        showCloseButton={false}
        className="w-[300px] max-w-[86vw] border-white/10 bg-[hsl(222_47%_11%)] p-0 text-slate-100"
        onOpenAutoFocus={(e) => e.preventDefault()}
      >
        <SheetTitle className="sr-only">Navigation</SheetTitle>
        <Sidebar variant="drawer" collapsed={false} onNavigate={() => onOpenChange(false)} />
      </SheetContent>
    </Sheet>
  );
}

/* -------------------------------------------------------------------------- */
/* Desktop wrapper (persistent, collapsible)                                  */
/* -------------------------------------------------------------------------- */

export interface SidebarWithCollapseProps {
  className?: string;
}

export function SidebarWithCollapse({ className }: SidebarWithCollapseProps = {}) {
  const [collapsed, setCollapsed] = React.useState(false);
  const [hydrated, setHydrated] = React.useState(false);

  React.useEffect(() => {
    const stored = readJSON<boolean | string>(STORAGE_KEY);
    if (stored === true || stored === "true") setCollapsed(true);
    setHydrated(true);
  }, []);

  const toggle = React.useCallback(() => {
    setCollapsed((current) => {
      const next = !current;
      writeJSON(STORAGE_KEY, next);
      return next;
    });
  }, []);

  const isCollapsed = hydrated && collapsed;

  return (
    <aside
      aria-label="Primary sidebar"
      data-collapsed={isCollapsed ? "true" : "false"}
      className={cn(
        "sticky top-0 z-20 hidden h-dvh shrink-0 border-r border-white/10 md:flex",
        "transition-[width] duration-200 ease-out motion-reduce:transition-none",
        isCollapsed ? "w-[76px]" : "w-[272px]",
        className,
      )}
    >
      <div className="flex min-h-0 w-full flex-col">
        <Sidebar collapsed={isCollapsed} onToggleCollapsed={toggle} />
      </div>
    </aside>
  );
}

/* -------------------------------------------------------------------------- */
/* Small shared pieces                                                        */
/* -------------------------------------------------------------------------- */

function ActiveRail({ active }: { active: boolean }) {
  return (
    <span
      aria-hidden
      className={cn(
        "absolute left-0 top-1/2 h-5 w-[3px] -translate-y-1/2 rounded-r-full bg-sky-400 transition-opacity",
        active ? "opacity-100" : "opacity-0",
      )}
    />
  );
}

function SidebarBadge({ badge }: { badge: string }) {
  return (
    <Badge
      variant="secondary"
      className="h-4 shrink-0 border-0 bg-sky-500/15 px-1.5 text-[9px] font-semibold tracking-wide text-sky-200"
    >
      {badge}
    </Badge>
  );
}

function slug(value: string) {
  return value.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/(^-|-$)/g, "");
}

function flattenFirstHref(item: NavLeaf): string | null {
  if (item.href) return item.href;
  for (const c of item.children ?? []) {
    const found = flattenFirstHref(c);
    if (found) return found;
  }
  return null;
}

// Back-compat alias (imported by older code in this repo).
export { Sidebar as DashboardSidebar };
