"use client";

import * as React from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { cn } from "@/lib/utils";
import { useAuth } from "@/components/auth-provider";
import { NAVIGATION_GROUPS, flattenNavItems, COMMAND_ITEMS, matchesPath, isItemActive, pickBestMatchHref, hasActiveDescendant } from "@/lib/navigation";
import { useLocalStorage } from "@/hooks/useLocalStorage";
import {
  LayoutDashboard, Search, Bell, Plus, Bot, Command, ChevronDown, ChevronRight,
  Menu, X, LogOut, User, Settings, HelpCircle, Sparkles,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import { Badge } from "@/components/ui/badge";
import {
  DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuLabel,
  DropdownMenuSeparator, DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import {
  Command as CommandPrimitive, CommandEmpty, CommandGroup, CommandInput,
  CommandItem, CommandList, CommandSeparator, CommandShortcut,
} from "@/components/ui/command";
import { Dialog, DialogContent } from "@/components/ui/dialog";
import { Sheet, SheetContent, SheetTrigger } from "@/components/ui/sheet";
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from "@/components/ui/tooltip";
import { ScrollArea } from "@/components/ui/scroll-area";

export function DashboardShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const { user, isLoading, isAuthenticated, logout } = useAuth();
  const [collapsed, setCollapsed] = useLocalStorage<boolean>("lm_sidebar_collapsed", false);
  const [width, setWidth] = useLocalStorage<number>("lm_sidebar_width", 264);
  const [mobileOpen, setMobileOpen] = React.useState(false);
  const [cmdOpen, setCmdOpen] = React.useState(false);
  const [assistantOpen, setAssistantOpen] = React.useState(false);

  React.useEffect(() => {
    if (!isLoading && !isAuthenticated) {
      router.replace("/legai/login");
    }
  }, [isLoading, isAuthenticated, router]);

  React.useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setCmdOpen(true);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  const bestHref = pickBestMatchHref(pathname);

  const SidebarContent = (
    <div className="flex h-full flex-col">
      <div className="flex items-center gap-2 px-4 py-4">
        <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary text-primary-foreground font-bold">
          L
        </div>
        {!collapsed && (
          <div className="min-w-0">
            <div className="text-sm font-semibold leading-tight">LegAI</div>
            <div className="text-[11px] text-muted-foreground leading-tight">Legal Operating System</div>
          </div>
        )}
      </div>

      <div className="px-3 pb-3">
        <button
          type="button"
          className="flex w-full items-center gap-2 rounded-md border border-border/60 bg-muted/40 px-2.5 py-2 text-left text-xs hover:bg-muted/70 transition"
        >
          <div className="flex h-6 w-6 items-center justify-center rounded bg-primary/10 text-primary text-[10px] font-bold">
            {(user?.org?.name ?? "W").charAt(0).toUpperCase()}
          </div>
          {!collapsed && (
            <>
              <div className="min-w-0 flex-1">
                <div className="truncate font-medium">{user?.org?.name ?? "Workspace"}</div>
                <div className="truncate text-[10px] text-muted-foreground">{user?.role ?? "viewer"}</div>
              </div>
              <ChevronDown className="size-3.5 text-muted-foreground" />
            </>
          )}
        </button>
      </div>

      <ScrollArea className="flex-1 px-2">
        <nav className="space-y-4 pb-4" aria-label="Primary">
          {NAVIGATION_GROUPS.map((group) => (
            <div key={group.label}>
              {!collapsed && (
                <div className="px-2 pb-1 text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
                  {group.label}
                </div>
              )}
              <ul className="space-y-0.5">
                {group.items.map((item) => (
                  <SidebarItem
                    key={item.label}
                    item={item}
                    collapsed={collapsed}
                    bestHref={bestHref}
                    pathname={pathname}
                  />
                ))}
              </ul>
            </div>
          ))}
        </nav>
      </ScrollArea>

      <div className="border-t border-border/60 p-3">
        <button
          onClick={() => setCollapsed((c) => !c)}
          className="flex w-full items-center justify-center gap-2 rounded-md px-2 py-1.5 text-xs text-muted-foreground hover:bg-muted/60 transition"
          aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
        >
          {collapsed ? <ChevronRight className="size-4" /> : <ChevronDown className="size-4 rotate-90" />}
          {!collapsed && <span>Collapse</span>}
        </button>
      </div>
    </div>
  );

  if (isLoading) {
    return (
      <div className="flex h-screen items-center justify-center bg-background">
        <div className="text-sm text-muted-foreground">Loading workspace…</div>
      </div>
    );
  }

  return (
    <TooltipProvider delayDuration={200}>
      <div className="flex h-screen w-full overflow-hidden bg-background text-foreground">
        {/* Desktop sidebar */}
        <aside
          className={cn(
            "relative hidden md:flex flex-col border-r border-border/60 bg-card/40 backdrop-blur transition-[width] duration-200",
            collapsed ? "w-16" : ""
          )}
          style={collapsed ? undefined : { width }}
        >
          {SidebarContent}
          {!collapsed && (
            <div
              className="absolute right-0 top-0 h-full w-1 cursor-col-resize hover:bg-primary/40"
              onMouseDown={(e) => {
                e.preventDefault();
                const startX = e.clientX;
                const startW = width;
                const onMove = (ev: MouseEvent) => setWidth(Math.min(420, Math.max(200, startW + (ev.clientX - startX))));
                const onUp = () => { window.removeEventListener("mousemove", onMove); window.removeEventListener("mouseup", onUp); };
                window.addEventListener("mousemove", onMove);
                window.addEventListener("mouseup", onUp);
              }}
            />
          )}
        </aside>

        {/* Mobile drawer */}
        <Sheet open={mobileOpen} onOpenChange={setMobileOpen}>
          <SheetContent side="left" className="w-72 p-0">
            {SidebarContent}
          </SheetContent>
        </Sheet>

        <div className="flex min-w-0 flex-1 flex-col">
          {/* Top bar */}
          <header className="flex h-14 shrink-0 items-center gap-2 border-b border-border/60 bg-background/80 px-3 backdrop-blur">
            <Button variant="ghost" size="icon" className="md:hidden" onClick={() => setMobileOpen(true)} aria-label="Open navigation">
              <Menu className="size-4" />
            </Button>

            <div className="relative hidden md:block w-72">
              <Search className="pointer-events-none absolute left-2.5 top-1/2 size-4 -translate-y-1/2 text-muted-foreground" />
              <Input
                placeholder="Search matters, docs, contracts… (Ctrl+K)"
                className="h-9 pl-9"
                onFocus={() => setCmdOpen(true)}
                readOnly
              />
            </div>

            <div className="ml-auto flex items-center gap-1.5">
              <Button variant="ghost" size="sm" className="hidden sm:inline-flex gap-1.5" onClick={() => router.push("/legai/matters/new")}>
                <Plus className="size-4" /> New
              </Button>
              <Button variant="ghost" size="icon" onClick={() => setCmdOpen(true)} aria-label="Command palette">
                <Command className="size-4" />
              </Button>
              <Button variant="ghost" size="icon" onClick={() => setAssistantOpen((v) => !v)} aria-label="AI assistant">
                <Bot className="size-4" />
              </Button>
              <Button variant="ghost" size="icon" aria-label="Notifications">
                <Bell className="size-4" />
                <span className="sr-only">Notifications</span>
              </Button>

              <DropdownMenu>
                <DropdownMenuTrigger asChild>
                  <Button variant="ghost" size="icon" className="rounded-full">
                    <Avatar className="size-7">
                      <AvatarFallback className="text-xs">
                        {(user?.name ?? user?.email ?? "U").charAt(0).toUpperCase()}
                      </AvatarFallback>
                    </Avatar>
                  </Button>
                </DropdownMenuTrigger>
                <DropdownMenuContent align="end" className="w-56">
                  <DropdownMenuLabel>
                    <div className="flex flex-col">
                      <span className="text-sm font-medium">{user?.name ?? "User"}</span>
                      <span className="text-xs text-muted-foreground">{user?.email}</span>
                    </div>
                  </DropdownMenuLabel>
                  <DropdownMenuSeparator />
                  <DropdownMenuItem onClick={() => router.push("/legai/settings/profile")}>
                    <User className="mr-2 size-4" /> Profile
                  </DropdownMenuItem>
                  <DropdownMenuItem onClick={() => router.push("/legai/settings")}>
                    <Settings className="mr-2 size-4" /> Settings
                  </DropdownMenuItem>
                  <DropdownMenuItem onClick={() => router.push("/legai/settings/help" as any)}>
                    <HelpCircle className="mr-2 size-4" /> Help
                  </DropdownMenuItem>
                  <DropdownMenuSeparator />
                  <DropdownMenuItem onClick={() => logout()}>
                    <LogOut className="mr-2 size-4" /> Sign out
                  </DropdownMenuItem>
                </DropdownMenuContent>
              </DropdownMenu>
            </div>
          </header>

          <div className="flex min-h-0 flex-1">
            <main className="min-w-0 flex-1 overflow-auto">
              <div className="mx-auto w-full max-w-[1600px] px-4 py-4 md:px-6 md:py-6">
                {children}
              </div>
            </main>

            {assistantOpen && (
              <aside className="hidden lg:flex w-96 shrink-0 flex-col border-l border-border/60 bg-card/30">
                <div className="flex items-center justify-between border-b border-border/60 px-4 py-3">
                  <div className="flex items-center gap-2 text-sm font-semibold">
                    <Sparkles className="size-4 text-primary" /> LawMate AI
                  </div>
                  <Button variant="ghost" size="icon" onClick={() => setAssistantOpen(false)}>
                    <X className="size-4" />
                  </Button>
                </div>
                <div className="flex-1 overflow-auto p-4 text-sm text-muted-foreground">
                  Context-aware assistant panel. Open a matter or document to scope the conversation.
                </div>
              </aside>
            )}
          </div>
        </div>

        {/* Command palette */}
        <Dialog open={cmdOpen} onOpenChange={setCmdOpen}>
          <DialogContent className="overflow-hidden p-0 sm:max-w-[640px]">
            <CommandPrimitive className="[&_[cmdk-group-heading]]:px-2 [&_[cmdk-group-heading]]:font-medium [&_[cmdk-group-heading]]:text-muted-foreground [&_[cmdk-group]]:px-2 [&_[cmdk-input-wrapper]_svg]:h-5 [&_[cmdk-input-wrapper]_svg]:w-5 [&_[cmdk-input]]:h-12 [&_[cmdk-item]]:px-2 [&_[cmdk-item]]:py-3">
              <CommandInput placeholder="Type a command or search…" />
              <CommandList>
                <CommandEmpty>No results found.</CommandEmpty>
                <CommandGroup heading="Navigate">
                  {COMMAND_ITEMS.filter((c) => c.href).map((item) => {
                    const Icon = item.icon;
                    return (
                      <CommandItem
                        key={item.id}
                        onSelect={() => {
                          if (item.href) router.push(item.href);
                          setCmdOpen(false);
                        }}
                      >
                        <Icon className="mr-2 size-4" />
                        {item.label}
                        {item.shortcut && <CommandShortcut>{item.shortcut}</CommandShortcut>}
                      </CommandItem>
                    );
                  })}
                </CommandGroup>
              </CommandList>
            </CommandPrimitive>
          </DialogContent>
        </Dialog>
      </div>
    </TooltipProvider>
  );
}

function SidebarItem({
  item,
  collapsed,
  bestHref,
  pathname,
}: {
  item: any;
  collapsed: boolean;
  bestHref: string | null;
  pathname: string;
}) {
  const [open, setOpen] = React.useState(() => hasActiveDescendant(pathname, item));
  const active = item.href ? bestHref === item.href : hasActiveDescendant(pathname, item);
  const hasChildren = !!item.children?.length;

  if (hasChildren) {
    return (
      <li>
        <button
          onClick={() => setOpen((v) => !v)}
          className={cn(
            "flex w-full items-center gap-2.5 rounded-md px-2.5 py-2 text-sm font-medium transition",
            hasActiveDescendant(pathname, item)
              ? "bg-primary/10 text-primary"
              : "text-muted-foreground hover:bg-muted/60 hover:text-foreground"
          )}
        >
          <item.icon className="size-4 shrink-0" />
          {!collapsed && (
            <>
              <span className="flex-1 truncate text-left">{item.label}</span>
              <ChevronRight className={cn("size-3.5 transition-transform", open && "rotate-90")} />
            </>
          )}
        </button>
        {!collapsed && open && (
          <ul className="ml-4 mt-0.5 space-y-0.5 border-l border-border/40 pl-2">
            {item.children.map((c: any) => (
              <SidebarItem key={c.label} item={c} collapsed={collapsed} bestHref={bestHref} pathname={pathname} />
            ))}
          </ul>
        )}
      </li>
    );
  }

  const content = (
    <Link
      href={item.href}
      className={cn(
        "flex items-center gap-2.5 rounded-md px-2.5 py-2 text-sm font-medium transition",
        active
          ? "bg-primary/10 text-primary"
          : "text-muted-foreground hover:bg-muted/60 hover:text-foreground"
      )}
    >
      <item.icon className="size-4 shrink-0" />
      {!collapsed && <span className="truncate">{item.label}</span>}
      {!collapsed && item.badge && (
        <Badge variant="secondary" className="ml-auto h-5 px-1.5 text-[10px]">
          {item.badge}
        </Badge>
      )}
    </Link>
  );

  if (collapsed) {
    return (
      <li>
        <Tooltip>
          <TooltipTrigger asChild>{content}</TooltipTrigger>
          <TooltipContent side="right">{item.label}</TooltipContent>
        </Tooltip>
      </li>
    );
  }
  return <li>{content}</li>;
}

