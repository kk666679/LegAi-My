// components/automation/canvas/workflow-canvas.tsx
"use client";

import * as React from "react";
import {
  Background,
  BackgroundVariant,
  Controls,
  MiniMap,
  ReactFlow,
  ReactFlowProvider,
  useReactFlow,
  type NodeTypes,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import { cn } from "@/lib/utils";
import { useAutomation } from "../core/automation-context";
import { nodeTypes, NODE_TYPE } from "../nodes";
import { edgeTypes } from "../edges";
import type { NodeAccent } from "../types";

const MINIMAP_COLORS: Record<NodeAccent, string> = {
  violet: "#8b5cf6",
  blue: "#3b82f6",
  amber: "#f59e0b",
  green: "#10b981",
  cyan: "#06b6d4",
  pink: "#ec4899",
  red: "#ef4444",
  slate: "#64748b",
  orange: "#f97316",
  teal: "#14b8a6",
};

export interface WorkflowCanvasProps {
  dark?: boolean;
  showMiniMap?: boolean;
  showControls?: boolean;
  showBackground?: boolean;
  className?: string;
  children?: React.ReactNode;
}

function CanvasInner({
  dark = true,
  showMiniMap = true,
  showControls = true,
  showBackground = true,
  className,
  children,
}: WorkflowCanvasProps) {
  const {
    nodes,
    edges,
    selectedId,
    setSelectedId,
    addNode,
    duplicateNode,
    onNodesChange,
    onEdgesChange,
    onConnect,
    record,
  } = useAutomation();
  const { screenToFlowPosition, fitView } = useReactFlow();
  const containerRef = React.useRef<HTMLDivElement>(null);

  React.useEffect(() => {
    fitView({ padding: 0.2, duration: 300 });
  }, [fitView]);

  React.useEffect(() => {
    const container = containerRef.current;
    if (!container) return;
    const ro = new ResizeObserver((entries) => {
      for (const entry of entries) {
        if (entry.contentRect.width > 0 && entry.contentRect.height > 0) {
          fitView({ padding: 0.2, duration: 200 });
        }
      }
    });
    ro.observe(container);
    return () => ro.disconnect();
  }, [fitView]);

  return (
    <div ref={containerRef} className={cn("relative size-full min-h-[300px]", className)}>
      <ReactFlow
        nodes={nodes.map((n) => ({ ...n, selected: n.id === selectedId }))}
        edges={edges}
        onNodesChange={onNodesChange}
        onEdgesChange={onEdgesChange}
        onConnect={onConnect}
        onNodeClick={(_, node) => {
          setSelectedId(node.id);
          record(`Selected “${node.data.title}”`, "info", node.id);
        }}
        onPaneClick={() => setSelectedId(null)}
        onDragOver={(e) => { e.preventDefault(); e.dataTransfer.dropEffect = "move"; }}
        onDrop={(e) => {
          e.preventDefault();
          const raw = e.dataTransfer.getData("application/x-workflow-node");
          if (!raw) return;
          let item: any;
          try { item = JSON.parse(raw); } catch { return; }
          const position = screenToFlowPosition({ x: e.clientX, y: e.clientY });
          const id = `${item.kind}-${Date.now()}`;
          const node = {
            id,
            type: NODE_TYPE,
            position,
            data: {
              kind: item.kind,
              subtype: item.subtype,
              title: item.title,
              description: item.description,
              icon: item.icon,
              accent: item.accent,
              status: "idle" as const,
              fields: item.defaultFields ? item.defaultFields.map((f: any) => ({ ...f })) : [],
              inputs: item.defaultInputs ? item.defaultInputs.map((p: any) => ({ ...p })) : (item.kind === "trigger" ? [] : [{ id: "in", label: "Input" }]),
              outputs: item.defaultOutputs ? item.defaultOutputs.map((p: any) => ({ ...p })) : (item.kind === "output" ? [] : [{ id: "out", label: "Output" }]),
            },
          };
          addNode(node);
          record(`Added “${item.title}”`, "action", id);
        }}
        onKeyDown={(e) => {
          if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "d") {
            e.preventDefault();
            if (selectedId) duplicateNode(selectedId);
          }
        }}
        nodeTypes={nodeTypes as NodeTypes}
        edgeTypes={edgeTypes}
        defaultViewport={{ x: 30, y: 30, zoom: 0.65 }}
        proOptions={{ hideAttribution: true }}
        forceColorMode={dark ? 'dark' : 'light'}
        fitView
        minZoom={0.2}
        maxZoom={2}
      >
        {showBackground ? (
          <Background
            variant={BackgroundVariant.Dots}
            color={dark ? "#263149" : "#d8dee9"}
            gap={22}
            size={1}
          />
        ) : null}
        {showMiniMap ? (
          <MiniMap
            nodeColor={(node) => {
              const accent = (node.data as { accent?: NodeAccent }).accent ?? "slate";
              return MINIMAP_COLORS[accent] ?? MINIMAP_COLORS.slate;
            }}
            pannable
            zoomable
          />
        ) : null}
        {showControls ? <Controls showInteractive /> : null}
      </ReactFlow>
      {children}
    </div>
  );
}

export function WorkflowCanvas(props: WorkflowCanvasProps) {
  return (
    <ReactFlowProvider>
      <CanvasInner {...props} />
    </ReactFlowProvider>
  );
}

/** Fit all nodes into view. */
export function useFitView() {
  const { fitView } = useReactFlow();
  return React.useCallback(() => fitView({ padding: 0.2, duration: 300 }), [fitView]);
}
