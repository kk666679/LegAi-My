import type { EdgeTypes } from "@xyflow/react";
import type { ComponentType } from "react";
import { WorkflowEdge } from "./workflow-edge";

export const edgeTypes: EdgeTypes = {
  default: WorkflowEdge as ComponentType<any>,
  smoothstep: WorkflowEdge as ComponentType<any>,
  step: WorkflowEdge as ComponentType<any>,
  straight: WorkflowEdge as ComponentType<any>,
  workflow: WorkflowEdge as ComponentType<any>,
};

export { WorkflowEdge } from "./workflow-edge";
