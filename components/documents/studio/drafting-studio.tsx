// components/documents/studio/drafting-studio.tsx
"use client";

import * as React from "react";
import {
  ResizableHandle,
  ResizablePanel,
  ResizablePanelGroup,
} from "@/components/ui/resizable";
import { Sheet, SheetContent, SheetTrigger } from "@/components/ui/sheet";
import { Button } from "@/components/ui/button";
import { Sparkles } from "lucide-react";

export interface DraftingStudioProps {
  outline?: React.ReactNode;
  editor: React.ReactNode;
  aiPanel?: React.ReactNode;
  toolbar?: React.ReactNode;
  mobileAiOpen?: boolean;
  onMobileAiOpenChange?: (open: boolean) => void;
}

export function DraftingStudio({
  outline,
  editor,
  aiPanel,
  toolbar,
  mobileAiOpen,
  onMobileAiOpenChange,
}: DraftingStudioProps) {
  const [internalMobileAiOpen, setInternalMobileAiOpen] = React.useState(false);
  const isMobileAiOpen = mobileAiOpen ?? internalMobileAiOpen;
  const handleMobileAiOpenChange = (open: boolean) => {
    setInternalMobileAiOpen(open);
    onMobileAiOpenChange?.(open);
  };

  return (
    <div className="flex h-full min-h-0 min-w-0 flex-col">
      {toolbar ? (
        <div className="border-b border-border/60 p-2">{toolbar}</div>
      ) : null}

      <div className="hidden min-h-0 min-w-0 flex-1 xl:block">
        <ResizablePanelGroup orientation="horizontal" className="min-w-0">
          {outline ? (
            <>
              <ResizablePanel defaultSize={22} minSize={18} maxSize={28}>
                <div className="h-full min-w-0 overflow-y-auto border-r border-border/60 p-3">
                  {outline}
                </div>
              </ResizablePanel>
              <ResizableHandle withHandle />
            </>
          ) : null}
          <ResizablePanel defaultSize={aiPanel ? 50 : 78} minSize={42}>
            <div className="h-full min-w-0 overflow-y-auto p-3 sm:p-6">{editor}</div>
          </ResizablePanel>
          {aiPanel ? (
            <>
              <ResizableHandle withHandle />
              <ResizablePanel defaultSize={28} minSize={24} maxSize={36}>
                <div className="h-full min-w-0 overflow-hidden border-l border-border/60 p-3">
                  {aiPanel}
                </div>
              </ResizablePanel>
            </>
          ) : null}
        </ResizablePanelGroup>
      </div>

      <div className="relative min-h-0 min-w-0 flex-1 xl:hidden">
        <div className="h-full overflow-y-auto p-3 sm:p-4">
          {outline ? (
            <details className="mb-4 rounded-lg border border-border/60 bg-card/60 p-3">
              <summary className="cursor-pointer text-sm font-medium">
                Show document outline
              </summary>
              <div className="mt-3 max-h-48 overflow-y-auto border-t border-border/60 pt-3">
                {outline}
              </div>
            </details>
          ) : null}
          {editor}
        </div>
        {aiPanel ? (
          <Sheet open={isMobileAiOpen} onOpenChange={handleMobileAiOpenChange}>
            <SheetTrigger asChild>
              <Button
                size="sm"
                className="absolute bottom-4 right-4 z-10 h-11 gap-2 rounded-full px-4 shadow-lg"
                aria-label="Open drafting assistant"
              >
                <Sparkles className="size-4" />
                <span>Assistant</span>
              </Button>
            </SheetTrigger>
            <SheetContent
              side="bottom"
              className="data-[side=bottom]:h-[78dvh] data-[side=bottom]:max-h-[calc(100dvh-1rem)] overflow-hidden p-4 pb-6"
            >
              <div className="min-h-0 flex-1 pt-8">{aiPanel}</div>
            </SheetContent>
          </Sheet>
        ) : null}
      </div>
    </div>
  );
}
