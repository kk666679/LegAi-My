import { CREDIT_CONFIG, PLANS as PLAN_CATALOG, type PlanSlug } from "./brand";

export const CREDIT_VALUE_PER_UNIT = CREDIT_CONFIG.valuePerCredit;

export const PlanId = {
  LAWYER: "lawyer",
  FIRM_SME: "firm_sme",
  BUSINESS: "business",
} as const;

export type PlanId = (typeof PlanId)[keyof typeof PlanId];

export interface PlanPricing {
  planId: PlanId;
  planName: string;
  monthlyPrice: number;
  monthlyCredits: number;
  aiUsageValue: number;
  maxUsers: number;
  displayOrder: number;
  positioning: string;
  microcopy: string;
  isPopular?: boolean;
  isBestValue?: boolean;
}

const PLAN_DISPLAY: Record<PlanId, Pick<PlanPricing, "maxUsers" | "displayOrder" | "positioning" | "microcopy">> = {
  [PlanId.LAWYER]: {
    maxUsers: 1,
    displayOrder: 1,
    positioning: "Personal Legal AI",
    microcopy: "Start working smarter with personal Legal AI.",
  },
  [PlanId.FIRM_SME]: {
    maxUsers: 5,
    displayOrder: 2,
    positioning: "Team Legal AI",
    microcopy: "Give your entire team a shared Legal AI workspace.",
  },
  [PlanId.BUSINESS]: {
    maxUsers: 15,
    displayOrder: 3,
    positioning: "Complete Legal AI Operations",
    microcopy: "Bring AI-powered legal operations across your organisation.",
  },
};

function toPlanPricing(planId: PlanId): PlanPricing {
  const plan = PLAN_CATALOG[planId as PlanSlug];
  const display = PLAN_DISPLAY[planId];
  return {
    planId,
    planName: plan.name,
    monthlyPrice: plan.monthlyPrice,
    monthlyCredits: plan.monthlyCredits,
    aiUsageValue: plan.aiUsageValue,
    maxUsers: display.maxUsers,
    displayOrder: display.displayOrder,
    positioning: display.positioning,
    microcopy: display.microcopy,
    isPopular: plan.popular,
    isBestValue: plan.bestValue,
  };
}

export const PLANS: PlanPricing[] = [PlanId.LAWYER, PlanId.FIRM_SME, PlanId.BUSINESS].map(toPlanPricing);

const PLAN_MARKETING_FEATURES: Record<PlanId, string[]> = {
  [PlanId.LAWYER]: [
    "AI Legal Agents",
    "Legal Research",
    "Contract Review",
    "Document Generation",
    "Document Intelligence",
    "Legal Summarisation",
    "Matter / Client Workspace",
    "Personal Knowledge Base",
    "AI-powered document analysis",
    "Basic workflow automation",
    "Secure document workspace",
  ],
  [PlanId.FIRM_SME]: [
    "Everything in Lawyer",
    "Up to 5 users",
    "Shared Firm Knowledge Base",
    "Team AI Workspace",
    "Client / Matter Collaboration",
    "Advanced Workflows",
    "Shared AI Agents",
    "Internal Knowledge Search",
    "Role-Based Permissions",
    "Activity & Audit Logs",
    "Team Analytics",
    "Centralised Templates",
    "Firm-wide AI Instructions",
    "Priority Support",
  ],
  [PlanId.BUSINESS]: [
    "Everything in Firm / SME",
    "Up to 15 users",
    "Advanced AI Agents",
    "Advanced Legal Workflows",
    "Organisation Knowledge Base",
    "Advanced Permissions",
    "Department / Team Workspaces",
    "Advanced Analytics",
    "AI Usage Monitoring",
    "Governance Controls",
    "Advanced Audit Trails",
    "API / Integrations",
    "Workflow Automation",
    "Organisation-wide Templates",
    "Centralised AI Policies",
    "Priority Support",
  ],
};

export function formatCredits(credits: number): string {
  return credits.toLocaleString("en-MY");
}

export function formatPrice(amount: number, currency = "MYR"): string {
  return new Intl.NumberFormat("en-MY", {
    style: "currency",
    currency,
    minimumFractionDigits: 0,
    maximumFractionDigits: 0,
  }).format(amount);
}

export function getPlan(planId: PlanId): PlanPricing | undefined {
  return PLANS.find((plan) => plan.planId === planId);
}

export function getAllPlans(): PlanPricing[] {
  return [...PLANS].sort((a, b) => a.displayOrder - b.displayOrder);
}

export function getPlanFeatures(planId: PlanId): string[] {
  return PLAN_MARKETING_FEATURES[planId] ?? [];
}

